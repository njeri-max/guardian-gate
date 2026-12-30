from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Request, Response
from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError

from app.config import settings
from app.db import Db
from app.models import (
    Child,
    ChildParent,
    FailedLogin,
    Invitation,
    LoginSession,
    Membership,
    Role,
    User,
)
from app.schemas import AcceptInvitation, Invited, Login, Me, PersonCreate
from app.security import (
    COOKIE,
    AdminOnly,
    LoggedIn,
    fingerprint,
    hasher,
    invite,
    password_matches,
    start_session,
    today_at,
)

router = APIRouter(tags=["accounts"])
LOCK_MINUTES = 15
TRIES_PER_EMAIL = 5
TRIES_PER_ADDRESS = 30


def set_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        COOKIE,
        token,
        max_age=settings.session_hours * 3600,
        httponly=True,  # page scripts cannot read it
        secure=settings.secure_cookies,
        samesite="lax",
    )


@router.post("/login", status_code=204)
def log_in(details: Login, request: Request, response: Response, db: Db):
    address = request.client.host if request.client else "unknown"
    keys = {
        fingerprint(f"email:{details.email}"): TRIES_PER_EMAIL,
        fingerprint(f"address:{address}"): TRIES_PER_ADDRESS,
    }
    since = datetime.now(UTC) - timedelta(minutes=LOCK_MINUTES)
    for key, limit in keys.items():
        failures = db.scalar(
            select(func.count())
            .select_from(FailedLogin)
            .where(FailedLogin.key_hash == key, FailedLogin.at > since)
        )
        if failures >= limit:
            raise HTTPException(429, f"Too many tries. Wait {LOCK_MINUTES} minutes.")

    user = db.scalar(select(User).where(User.email == details.email))
    if not password_matches(user, details.password.get_secret_value()):
        db.execute(delete(FailedLogin).where(FailedLogin.at <= since))
        db.add_all(FailedLogin(key_hash=key) for key in keys)
        db.commit()
        raise HTTPException(401, "That email and password do not match.")

    school_id = db.scalar(
        select(func.min(Membership.school_id)).where(Membership.user_id == user.id)
    )
    if school_id is None:
        raise HTTPException(403, "This account is not part of a school.")
    db.execute(delete(FailedLogin).where(FailedLogin.key_hash == next(iter(keys))))
    db.execute(delete(LoginSession).where(LoginSession.expires_at <= datetime.now(UTC)))
    token = start_session(db, user, school_id)
    db.commit()
    set_cookie(response, token)


@router.post("/logout", status_code=204)
def log_out(request: Request, response: Response, db: Db):
    if token := request.cookies.get(COOKIE):
        db.execute(delete(LoginSession).where(LoginSession.token_hash == fingerprint(token)))
        db.commit()
    response.delete_cookie(COOKIE)


@router.get("/me")
def who_am_i(caller: LoggedIn) -> Me:
    return Me(
        id=caller.user.id,
        name=caller.user.name,
        school=caller.school.name,
        today=today_at(caller.school),
        roles=sorted(caller.roles),
    )


@router.post("/people", status_code=201)
def add_person(details: PersonCreate, caller: AdminOnly, db: Db) -> Invited:
    if details.role == Role.guardian:
        raise HTTPException(422, "Add guardians to a child instead.")
    child_ids = set(details.child_ids)
    if bool(child_ids) != (details.role == Role.parent):
        raise HTTPException(422, "Parents need at least one child; other roles have none.")
    found = db.scalar(
        select(func.count())
        .select_from(Child)
        .where(Child.id.in_(child_ids), Child.school_id == caller.school.id)
    )
    if found != len(child_ids):
        raise HTTPException(404, "Child not found.")

    person = User(name=details.name)
    db.add(person)
    db.flush()
    db.add(Membership(user_id=person.id, school_id=caller.school.id, role=details.role))
    db.add_all(ChildParent(child_id=child_id, parent_id=person.id) for child_id in child_ids)
    code = invite(db, person)
    db.commit()
    return Invited(person=person, invitation=code)


@router.post("/invitations/accept", status_code=204)
def accept_invitation(details: AcceptInvitation, db: Db):
    now = datetime.now(UTC)
    # One conditional update, so a code can never be used twice.
    user_id = db.scalar(
        update(Invitation)
        .where(
            Invitation.token_hash == fingerprint(details.invitation),
            Invitation.used_at.is_(None),
            Invitation.expires_at > now,
        )
        .values(used_at=now)
        .returning(Invitation.user_id)
    )
    if user_id is None:
        raise HTTPException(404, "This invitation is not valid any more.")
    user = db.get_one(User, user_id)
    user.email = details.email
    user.password_hash = hasher.hash(details.password.get_secret_value())
    try:
        db.commit()
    except IntegrityError as error:
        raise HTTPException(409, "Please use a different email.") from error
