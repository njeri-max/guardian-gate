"""Lets a visitor try every role in a private pretend school, without an account."""

from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import func, select

from app.config import settings
from app.db import Db
from app.demo import delete_old_pretend_schools, open_pretend_school
from app.models import Membership, Role, School, User
from app.routers.accounts import set_cookie
from app.routers.screens import set_screen_cookie
from app.security import fingerprint, start_session

router = APIRouter(prefix="/demo", tags=["demo"])
SCHOOLS_PER_HOUR = 60


class DemoOpen(BaseModel):
    open: bool


class DemoKey(BaseModel):
    key: str = Field(max_length=100)


class DemoEnter(DemoKey):
    role: Role


def must_be_on() -> None:
    if not settings.demo:
        raise HTTPException(404, "The demo is not available here.")


@router.get("")
def is_demo_open() -> DemoOpen:
    return DemoOpen(open=settings.demo)


@router.post("", status_code=201)
def start_demo(db: Db) -> DemoKey:
    must_be_on()
    delete_old_pretend_schools(db)
    recent = db.scalar(
        select(func.count())
        .select_from(School)
        .where(
            School.demo_key_hash.is_not(None),
            School.created_at > datetime.now(UTC) - timedelta(hours=1),
        )
    )
    if recent >= SCHOOLS_PER_HOUR:
        raise HTTPException(429, "Many people are trying the demo. Please come back in an hour.")
    return DemoKey(key=open_pretend_school(db))


@router.post("/enter", status_code=204)
def enter_demo(details: DemoEnter, response: Response, db: Db):
    """Becomes one of the made-up people. Only a pretend school has a key, so only it can open."""
    must_be_on()
    school_id = db.scalar(select(School.id).where(School.demo_key_hash == fingerprint(details.key)))
    if school_id is None:
        raise HTTPException(404, "This demo has ended. Please start a new one.")
    person = db.scalars(
        select(User)
        .join(Membership)
        .where(Membership.school_id == school_id, Membership.role == details.role)
        .order_by(User.id)
        .limit(1)
    ).one()
    token = start_session(db, person, school_id)
    db.commit()
    set_cookie(response, token)
    set_screen_cookie(response, details.key)
