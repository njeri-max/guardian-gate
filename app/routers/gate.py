from typing import Annotated

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.db import Db
from app.models import (
    Authorisation,
    AuthorisationStatus,
    Child,
    ChildGuardian,
    ChildParent,
    Pickup,
    PickupStatus,
    Role,
    User,
)
from app.schemas import (
    ExpectedAdult,
    GateChild,
    Id,
    LateNotice,
    PassCreate,
    PassOut,
    PickupOut,
    Scan,
    WithoutPass,
)
from app.security import Caller, needs, today_at
from app.services import pickups
from app.services.history import lock_school

router = APIRouter()
Collector = Annotated[Caller, needs(Role.parent, Role.guardian)]
Gate = Annotated[Caller, needs(Role.staff, Role.admin)]


@router.post("/passes", status_code=201, tags=["passes"])
def open_pass(details: PassCreate, db: Db, caller: Collector) -> PassOut:
    child = db.get(Child, details.child_id)
    if (
        child is None
        or child.school_id != caller.school.id
        or pickups.problem(db, caller.school.id, child.id, caller.user.id, today_at(caller.school))
    ):
        # The same words for every reason, so a blocked person is not warned.
        raise HTTPException(403, "No pass is available. Please speak to the school.")
    code, expires = pickups.make_pass(db, caller, child.id)
    return PassOut(code=code, expires_at=expires)


@router.get("/gate/children", tags=["gate"])
def todays_children(db: Db, caller: Gate) -> list[GateChild]:
    """Everyone, with those still waiting first, so no child is forgotten."""
    school, day = caller.school.id, today_at(caller.school)
    children = db.scalars(
        select(Child).where(Child.school_id == school).order_by(Child.name, Child.id)
    ).all()
    open_or_done = db.scalars(
        select(Pickup).where(
            Pickup.school_id == school,
            Pickup.pickup_date == day,
            Pickup.status.not_in([PickupStatus.rejected, PickupStatus.cancelled]),
        )
    )
    pickup_for = {pickup.child_id: pickup for pickup in open_or_done}
    expected: dict[int, dict[int, ExpectedAdult]] = {child.id: {} for child in children}
    parents = db.execute(
        select(ChildParent.child_id, User).join(User).where(ChildParent.child_id.in_(expected))
    )
    for child_id, adult in parents:
        expected[child_id][adult.id] = ExpectedAdult(
            id=adult.id, name=adult.name, relationship="Parent"
        )
    guardians = db.execute(
        select(Authorisation.child_id, User, ChildGuardian.relationship)
        .join(User, User.id == Authorisation.guardian_id)
        .join(
            ChildGuardian,
            (ChildGuardian.child_id == Authorisation.child_id)
            & (ChildGuardian.guardian_id == Authorisation.guardian_id),
        )
        .where(
            Authorisation.school_id == school,
            Authorisation.pickup_date == day,
            Authorisation.status == AuthorisationStatus.active,
        )
    )
    for child_id, adult, how in guardians:
        expected[child_id].setdefault(
            adult.id, ExpectedAdult(id=adult.id, name=adult.name, relationship=how)
        )
    rows = []
    for child in children:
        pickup = pickup_for.get(child.id)
        rows.append(
            GateChild(
                child=child,
                status=pickup.status if pickup else None,
                pickup_id=pickup.id if pickup else None,
                expected=sorted(expected[child.id].values(), key=lambda adult: adult.name),
            )
        )
    return sorted(rows, key=lambda row: row.status == PickupStatus.released)


@router.post("/gate/scan", status_code=201, response_model=PickupOut, tags=["gate"])
def scan_pass(details: Scan, db: Db, caller: Gate):
    return pickups.scan(db, caller, details.code)


@router.post("/gate/without-pass", status_code=201, response_model=PickupOut, tags=["gate"])
def start_without_pass(details: WithoutPass, db: Db, caller: Gate):
    """For a dead phone. It replaces the pass, never the permission."""
    child = db.get(Child, details.child_id)
    if child is None or child.school_id != caller.school.id or not db.get(User, details.adult_id):
        raise HTTPException(404, "Child or adult not found.")
    lock_school(db, caller.school.id)
    return pickups.open_pickup(db, caller, child.id, details.adult_id, details.reason)


@router.post("/gate/children/{child_id}/late", tags=["gate"])
def tell_parents_child_is_waiting(child_id: Id, db: Db, caller: Gate) -> LateNotice:
    child = db.get(Child, child_id)
    if child is None or child.school_id != caller.school.id:
        raise HTTPException(404, "Child not found.")
    return LateNotice(parents_told=pickups.tell_parents_late(db, caller, child.id))


@router.get("/pickups", response_model=list[PickupOut], tags=["gate"])
def list_pickups(db: Db, caller: Gate):
    return db.scalars(
        select(Pickup)
        .options(joinedload(Pickup.child), joinedload(Pickup.adult))
        .where(Pickup.school_id == caller.school.id, Pickup.pickup_date == today_at(caller.school))
        .order_by(Pickup.id.desc())
    ).all()


def step(name: str, new: PickupStatus, summary: str):
    def endpoint(pickup_id: Id, db: Db, caller: Gate):
        pickup = pickups.move(db, caller, pickup_id, new)
        if pickup is None:
            raise HTTPException(409, "That step is not possible now. Refresh and check again.")
        return pickup

    router.add_api_route(
        f"/pickups/{{pickup_id}}/{name}",
        endpoint,
        methods=["POST"],
        response_model=PickupOut,
        summary=summary,
        operation_id=f"{name}_pickup",
        tags=["gate"],
    )


step("confirm", PickupStatus.confirmed, "The face matches")
step("reject", PickupStatus.rejected, "Not the same person")
step("release", PickupStatus.released, "The child has been handed over")
step("cancel", PickupStatus.cancelled, "Stop a confirmed pickup")
