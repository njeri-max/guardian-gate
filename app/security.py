"""Passwords, login sessions and roles: who you are, and what you may do."""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import select

from app.config import settings
from app.db import Db
from app.models import Child, ChildParent, Invitation, LoginSession, Membership, Role, School, User

COOKIE = "guardian_session"
hasher = PasswordHasher()
# Checked when an email is unknown, so both answers take about the same time.
NOBODY = hasher.hash(secrets.token_urlsafe())


def fingerprint(secret: str) -> str:
    return hashlib.sha256(secret.encode()).hexdigest()


def password_matches(user: User | None, password: str) -> bool:
    stored = user.password_hash if user and user.password_hash else NOBODY
    try:
        return hasher.verify(stored, password) and stored is not NOBODY
    except (VerificationError, InvalidHashError):
        return False


def start_session(db: Db, user: User, school_id: int) -> str:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(UTC) + timedelta(hours=settings.session_hours)
    db.add(
        LoginSession(
            token_hash=fingerprint(token), user_id=user.id, school_id=school_id, expires_at=expires
        )
    )
    return token


def invite(db: Db, user: User) -> str:
    token = secrets.token_urlsafe(24)
    expires = datetime.now(UTC) + timedelta(days=settings.invitation_days)
    db.add(Invitation(token_hash=fingerprint(token), user_id=user.id, expires_at=expires))
    return token


@dataclass
class Caller:
    """The logged-in person, the school they are working in, and their roles there."""

    user: User
    school: School
    roles: set[Role]


def logged_in(db: Db, token: Annotated[str | None, Cookie(alias=COOKIE)] = None) -> Caller:
    session = db.get(LoginSession, fingerprint(token)) if token else None
    if session is None or session.expires_at <= datetime.now(UTC):
        raise HTTPException(401, "Please log in.")
    # Roles are read every time, so removing someone takes effect immediately.
    roles = db.scalars(
        select(Membership.role).where(
            Membership.user_id == session.user_id, Membership.school_id == session.school_id
        )
    ).all()
    if not roles:
        raise HTTPException(401, "Please log in.")
    return Caller(
        user=db.get_one(User, session.user_id),
        school=db.get_one(School, session.school_id),
        roles={Role(role) for role in roles},
    )


LoggedIn = Annotated[Caller, Depends(logged_in)]


def needs(*allowed: Role):
    def check(caller: LoggedIn) -> Caller:
        if caller.roles.isdisjoint(allowed):
            raise HTTPException(403, "Your account cannot do this.")
        return caller

    return Depends(check)


AdminOnly = Annotated[Caller, needs(Role.admin)]
Family = Annotated[Caller, needs(Role.parent, Role.admin)]


def visible_children(caller: Caller):
    """Admins and gate staff see the school's children. Parents see only their own."""
    query = select(Child).where(Child.school_id == caller.school.id)
    if caller.roles.isdisjoint({Role.admin, Role.staff}):
        query = query.join(ChildParent).where(ChildParent.parent_id == caller.user.id)
    return query


def managed_child(db: Db, caller: Caller, child_id: int) -> Child:
    """A child whose permissions this person may change: their own, or any for an admin."""
    query = select(Child).where(Child.id == child_id, Child.school_id == caller.school.id)
    if Role.admin not in caller.roles:
        query = query.join(ChildParent).where(ChildParent.parent_id == caller.user.id)
    child = db.scalar(query)
    if child is None:
        raise HTTPException(404, "Child not found.")
    return child


def today_at(school: School) -> date:
    """Today where the school is, wherever the server happens to be."""
    return datetime.now(ZoneInfo(school.timezone)).date()
