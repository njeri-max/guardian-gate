from datetime import date
from typing import Annotated

from fastapi import APIRouter
from pydantic import BaseModel
from sqlalchemy import select

from app.db import Db
from app.models import Child, ChildGuardian, ChildParent, Role, User
from app.schemas import ChildOut, GuardianOut, Id, Incoming, words
from app.security import Caller, needs, today_at
from app.services.owl import Adult, Kid, Say, understand

router = APIRouter(tags=["owl"])


class OwlAsk(Incoming):
    message: Annotated[str, words(300)]
    # What the parent has already tapped, if Owl asked.
    child_id: Id | None = None
    guardian_id: Id | None = None
    pickup_date: date | None = None


class OwlAnswer(BaseModel):
    say: Say
    child: ChildOut | None
    guardian: GuardianOut | None
    pickup_date: date | None
    children: list[ChildOut]
    guardians: list[GuardianOut]
    days: list[date]


@router.post("/owl")
def ask_owl(ask: OwlAsk, db: Db, caller: Annotated[Caller, needs(Role.parent)]) -> OwlAnswer:
    """Prepares a permission for the parent to check. It saves nothing and allows nothing."""
    children = {
        child.id: child
        for child in db.scalars(
            select(Child)
            .join(ChildParent)
            .where(ChildParent.parent_id == caller.user.id, Child.school_id == caller.school.id)
            .order_by(Child.name, Child.id)
        )
    }
    adults: dict[int, list[Adult]] = {child_id: [] for child_id in children}
    for child_id, person, how in db.execute(
        select(ChildGuardian.child_id, User, ChildGuardian.relationship)
        .join(User, User.id == ChildGuardian.guardian_id)
        .where(ChildGuardian.child_id.in_(children))
        .order_by(User.name, User.id)
    ):
        adults[child_id].append(Adult(person.id, person.name, how))
    kids = tuple(Kid(child.id, child.name, tuple(adults[child.id])) for child in children.values())
    answer = understand(
        ask.message,
        kids,
        today_at(caller.school),
        ask.child_id,
        ask.guardian_id,
        ask.pickup_date,
    )

    def show(adult: Adult) -> GuardianOut:
        return GuardianOut(id=adult.id, name=adult.name, relationship=adult.relationship)

    return OwlAnswer(
        say=answer.say,
        child=children[answer.child.id] if answer.child else None,
        guardian=show(answer.adult) if answer.adult else None,
        pickup_date=answer.day,
        children=[children[kid.id] for kid in answer.children],
        guardians=[show(adult) for adult in answer.adults],
        days=list(answer.days),
    )
