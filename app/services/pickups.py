"""The safety rules. Software checks permission; a person releases the child."""

import secrets
import unicodedata
from datetime import UTC, date, datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.config import settings
from app.models import (
    Authorisation,
    AuthorisationStatus,
    Block,
    Child,
    ChildParent,
    Membership,
    Notification,
    Pickup,
    PickupPass,
    PickupStatus,
    Role,
    User,
)
from app.security import Caller, fingerprint, today_at
from app.services.history import lock_school, record

MESSAGES = {
    "unknown_pass": "This pass is not recognised.",
    "expired_pass": "This pass has expired. Ask them to open a new one.",
    "used_pass": "This pass was already used. Check carefully.",
    "blocked": "Do not release. Speak to the school office privately.",
    "no_permission": "There is no permission for this adult today.",
    "already_open": "This child is already being collected, or has gone home.",
}


LATE_AGAIN_MINUTES = 10


class Refused(Exception):
    def __init__(self, reason: str):
        self.reason = reason
        self.message = MESSAGES[reason]


def plain(name: str) -> str:
    """Compares names without being fooled by capitals, accents or extra spaces."""
    letters = unicodedata.normalize("NFKD", name)
    letters = "".join(letter for letter in letters if not unicodedata.combining(letter))
    return " ".join(letters.casefold().split())


def problem(db: Session, school_id: int, child_id: int, adult_id: int, day: date) -> str | None:
    """Why this adult may not collect this child today, or None if they may."""
    adult = db.get_one(User, adult_id)
    blocked = db.scalars(
        select(Block.name).where(Block.child_id == child_id, Block.lifted_at.is_(None))
    )
    if plain(adult.name) in {plain(name) for name in blocked}:
        return "blocked"

    roles = set(
        db.scalars(
            select(Membership.role).where(
                Membership.user_id == adult_id, Membership.school_id == school_id
            )
        )
    )
    if Role.parent in roles and db.get(ChildParent, (child_id, adult_id)):
        return None
    allowed = Role.guardian in roles and db.scalar(
        select(Authorisation.id).where(
            Authorisation.child_id == child_id,
            Authorisation.guardian_id == adult_id,
            Authorisation.pickup_date == day,
            Authorisation.status == AuthorisationStatus.active,
        )
    )
    return None if allowed else "no_permission"


def tell_admins(db: Session, school_id: int, child_id: int, kind: str) -> None:
    admins = db.scalars(
        select(Membership.user_id).where(
            Membership.school_id == school_id, Membership.role == Role.admin
        )
    )
    db.add_all(
        Notification(user_id=admin, school_id=school_id, child_id=child_id, kind=kind)
        for admin in admins.all()
    )


def tell_parents(db: Session, school_id: int, child_id: int, kind: str) -> int:
    parents = db.scalars(
        select(ChildParent.parent_id).where(ChildParent.child_id == child_id)
    ).all()
    db.add_all(
        Notification(user_id=parent, school_id=school_id, child_id=child_id, kind=kind)
        for parent in parents
    )
    return len(parents)


def tell_parents_late(db: Session, caller: Caller, child_id: int) -> int:
    """Tells the parents their child is still waiting, and keeps a record of the late pickup."""
    lock_school(db, caller.school.id)
    gone = db.scalar(
        select(Pickup.id).where(
            Pickup.child_id == child_id,
            Pickup.pickup_date == today_at(caller.school),
            Pickup.status == PickupStatus.released,
        )
    )
    if gone:
        raise HTTPException(409, "This child has already gone home.")
    recently = datetime.now(UTC) - timedelta(minutes=LATE_AGAIN_MINUTES)
    told = db.scalar(
        select(Notification.id)
        .where(
            Notification.child_id == child_id,
            Notification.kind == "late",
            Notification.at > recently,
        )
        .limit(1)
    )
    if told:
        raise HTTPException(409, "The parents were told a few minutes ago. Please phone them.")
    parents = tell_parents(db, caller.school.id, child_id, "late")
    record(db, caller.school.id, caller.user.id, "late", child_id=child_id, parents_told=parents)
    db.commit()
    return parents


def refuse(db: Session, caller: Caller, reason: str, child_id: int = 0, adult_id: int = 0):
    """Records the refusal first, so it is kept even though the request fails."""
    record(
        db,
        caller.school.id,
        caller.user.id,
        "refused",
        reason=reason,
        child_id=child_id,
        adult_id=adult_id,
    )
    if child_id and reason in {"blocked", "used_pass"}:
        tell_admins(db, caller.school.id, child_id, reason)
    db.commit()
    raise Refused(reason)


def make_pass(db: Session, caller: Caller, child_id: int) -> tuple[str, datetime]:
    """The caller must already have been checked with problem()."""
    db.execute(
        delete(PickupPass).where(
            PickupPass.adult_id == caller.user.id,
            PickupPass.child_id == child_id,
            PickupPass.used_at.is_(None),
        )
    )
    code = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(seconds=settings.pass_seconds)
    db.add(
        PickupPass(
            token_hash=fingerprint(code),
            child_id=child_id,
            adult_id=caller.user.id,
            expires_at=expires,
        )
    )
    db.commit()
    return code, expires


def open_pickup(
    db: Session, caller: Caller, child_id: int, adult_id: int, reason: str | None = None
) -> Pickup:
    day = today_at(caller.school)
    if why := problem(db, caller.school.id, child_id, adult_id, day):
        refuse(db, caller, why, child_id, adult_id)
    already = db.scalar(
        select(Pickup.id).where(
            Pickup.child_id == child_id,
            Pickup.pickup_date == day,
            Pickup.status.in_(
                [PickupStatus.awaiting_check, PickupStatus.confirmed, PickupStatus.released]
            ),
        )
    )
    if already:
        refuse(db, caller, "already_open", child_id, adult_id)
    pickup = Pickup(
        school_id=caller.school.id,
        child_id=child_id,
        adult_id=adult_id,
        pickup_date=day,
        without_pass_reason=reason,
    )
    db.add(pickup)
    db.flush()
    action = "started_without_pass" if reason else "pass_scanned"
    record(db, caller.school.id, caller.user.id, action, pickup_id=pickup.id)
    db.commit()
    return pickup


def scan(db: Session, caller: Caller, code: str) -> Pickup:
    lock_school(db, caller.school.id)
    now = datetime.now(UTC)
    token = fingerprint(code)
    found = db.get(PickupPass, token)
    if found is None or db.get_one(Child, found.child_id).school_id != caller.school.id:
        refuse(db, caller, "unknown_pass")
    # One conditional update: when two gates scan together, only one can use the pass.
    used = db.scalar(
        update(PickupPass)
        .where(
            PickupPass.token_hash == token,
            PickupPass.used_at.is_(None),
            PickupPass.expires_at > now,
        )
        .values(used_at=now)
        .returning(PickupPass.token_hash)
    )
    if used is None:
        db.refresh(found)
        why = "used_pass" if found.used_at else "expired_pass"
        refuse(db, caller, why, found.child_id, found.adult_id)
    return open_pickup(db, caller, found.child_id, found.adult_id)


NEXT = {
    # new status: the status it must have now
    PickupStatus.confirmed: PickupStatus.awaiting_check,
    PickupStatus.rejected: PickupStatus.awaiting_check,
    PickupStatus.released: PickupStatus.confirmed,
    PickupStatus.cancelled: PickupStatus.confirmed,
}


def move(db: Session, caller: Caller, pickup_id: int, new: PickupStatus) -> Pickup | None:
    """Moves a pickup one allowed step. Returns None if that step is not allowed."""
    lock_school(db, caller.school.id)
    pickup = db.scalar(
        select(Pickup)
        .where(Pickup.id == pickup_id, Pickup.school_id == caller.school.id)
        .execution_options(populate_existing=True)
    )
    if pickup is None or pickup.status != NEXT[new]:
        return None

    # Permission may have changed since the scan, so check again before each step forward.
    if new in {PickupStatus.confirmed, PickupStatus.released}:
        why = problem(
            db, caller.school.id, pickup.child_id, pickup.adult_id, today_at(caller.school)
        )
        if pickup.pickup_date != today_at(caller.school):
            why = why or "no_permission"
        if why:
            stopped = PickupStatus.rejected
            if pickup.status == PickupStatus.confirmed:
                stopped = PickupStatus.cancelled
            pickup.status, pickup.checked_by = stopped, caller.user.id
            refuse(db, caller, why, pickup.child_id, pickup.adult_id)

    pickup.status, pickup.checked_by = new, caller.user.id
    record(db, caller.school.id, caller.user.id, new.value, pickup_id=pickup.id)
    if new == PickupStatus.released:
        tell_parents(db, pickup.school_id, pickup.child_id, "released")
    elif new == PickupStatus.rejected:
        tell_admins(db, pickup.school_id, pickup.child_id, "rejected")
    db.commit()
    return pickup
