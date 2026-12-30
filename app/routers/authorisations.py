from typing import Annotated

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.db import Db
from app.models import (
    Authorisation,
    AuthorisationStatus,
    ChildGuardian,
    ChildParent,
    Membership,
    Role,
    User,
)
from app.schemas import (
    AuthorisationCreate,
    AuthorisationOut,
    GuardianCreate,
    GuardianOut,
    Id,
    Invited,
)
from app.security import Caller, Family, invite, managed_child, needs, today_at
from app.services.history import lock_school, record

router = APIRouter()


@router.post("/children/{child_id}/guardians", status_code=201, tags=["guardians"])
def add_guardian(child_id: Id, details: GuardianCreate, db: Db, caller: Family) -> Invited:
    child = managed_child(db, caller, child_id)
    guardian = User(name=details.name)
    db.add(guardian)
    db.flush()  # gives the guardian an id, without saving permanently yet
    db.add(Membership(user_id=guardian.id, school_id=caller.school.id, role=Role.guardian))
    db.add(
        ChildGuardian(child_id=child.id, guardian_id=guardian.id, relationship=details.relationship)
    )
    code = invite(db, guardian)
    db.commit()
    return Invited(person=guardian, invitation=code)


@router.get("/children/{child_id}/guardians", tags=["guardians"])
def list_guardians(child_id: Id, db: Db, caller: Family) -> list[GuardianOut]:
    child = managed_child(db, caller, child_id)
    rows = db.execute(
        select(User, ChildGuardian.relationship)
        .join(ChildGuardian, ChildGuardian.guardian_id == User.id)
        .where(ChildGuardian.child_id == child.id)
        .order_by(User.name, User.id)
    )
    return [GuardianOut(id=user.id, name=user.name, relationship=how) for user, how in rows]


@router.post(
    "/authorisations", status_code=201, response_model=AuthorisationOut, tags=["authorisations"]
)
def allow_pickup(details: AuthorisationCreate, db: Db, caller: Family):
    child = managed_child(db, caller, details.child_id)
    if db.get(ChildGuardian, (child.id, details.guardian_id)) is None:
        raise HTTPException(404, "Guardian not found.")
    if details.pickup_date < today_at(caller.school):
        raise HTTPException(422, "The pickup day has already passed.")

    lock_school(db, caller.school.id)
    authorisation = Authorisation(school_id=caller.school.id, **details.model_dump())
    db.add(authorisation)
    try:
        db.flush()
        record(db, caller.school.id, caller.user.id, "allowed", authorisation_id=authorisation.id)
        db.commit()
    except IntegrityError as error:
        raise HTTPException(409, "This guardian is already allowed on that day.") from error
    return authorisation


Anyone = Annotated[Caller, needs(*Role)]


@router.get("/authorisations", response_model=list[AuthorisationOut], tags=["authorisations"])
def list_authorisations(db: Db, caller: Anyone):
    query = select(Authorisation).where(Authorisation.school_id == caller.school.id)
    if caller.roles.isdisjoint({Role.admin, Role.staff}):
        # Parents see permissions for their children; guardians see their own.
        my_children = select(ChildParent.child_id).where(ChildParent.parent_id == caller.user.id)
        query = query.where(
            Authorisation.child_id.in_(my_children) | (Authorisation.guardian_id == caller.user.id)
        )
    return db.scalars(
        query.options(joinedload(Authorisation.child), joinedload(Authorisation.guardian)).order_by(
            Authorisation.pickup_date.desc(), Authorisation.id
        )
    ).all()


@router.post(
    "/authorisations/{authorisation_id}/cancel",
    response_model=AuthorisationOut,
    tags=["authorisations"],
)
def cancel_authorisation(authorisation_id: Id, db: Db, caller: Family):
    lock_school(db, caller.school.id)
    authorisation = db.get(Authorisation, authorisation_id)
    if authorisation is None:
        raise HTTPException(404, "Permission not found.")
    managed_child(db, caller, authorisation.child_id)
    if authorisation.status == AuthorisationStatus.active:
        authorisation.status = AuthorisationStatus.cancelled  # kept, not deleted
        record(
            db,
            caller.school.id,
            caller.user.id,
            "permission_cancelled",
            authorisation_id=authorisation.id,
        )
        db.commit()
    return authorisation
