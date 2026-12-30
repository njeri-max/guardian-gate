import asyncio
import json
import secrets
import time
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.db import Db, engine
from app.models import Child, Classroom, ClassroomScreen, Pickup, PickupStatus, School
from app.schemas import Id, Scan
from app.security import AdminOnly, fingerprint, today_at

router = APIRouter(tags=["classroom screen"])
COOKIE = "guardian_screen"
ScreenCookie = Annotated[str | None, Cookie(alias=COOKIE)]
STREAM_SECONDS = 300  # then the browser reconnects by itself


class ScreenCode(BaseModel):
    code: str


@router.post("/classrooms/{classroom_id}/screen", status_code=201)
def connect_screen(classroom_id: Id, db: Db, caller: AdminOnly) -> ScreenCode:
    classroom = db.get(Classroom, classroom_id)
    if classroom is None or classroom.school_id != caller.school.id:
        raise HTTPException(404, "Classroom not found.")
    code = secrets.token_urlsafe(24)
    db.add(ClassroomScreen(token_hash=fingerprint(code), classroom_id=classroom.id))
    db.commit()
    return ScreenCode(code=code)


@router.post("/screen/open", status_code=204)
def open_screen(details: Scan, response: Response, db: Db):
    if db.get(ClassroomScreen, fingerprint(details.code)) is None:
        raise HTTPException(404, "This screen link is not valid.")
    set_screen_cookie(response, details.code)


def set_screen_cookie(response: Response, code: str) -> None:
    response.set_cookie(
        COOKIE,
        code,
        max_age=180 * 24 * 3600,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/api/screen",
    )


def buddies(token: str | None) -> list[dict[str, str | bool]] | None:
    """Only animals, scarves and whether they are awake. Never names, ids or alerts."""
    with Session(engine) as db:
        screen = db.get(ClassroomScreen, fingerprint(token)) if token else None
        if screen is None:
            return None
        classroom = db.get_one(Classroom, screen.classroom_id)
        day = today_at(db.get_one(School, classroom.school_id))
        going_home = {
            child_id: status
            for child_id, status in db.execute(
                select(Pickup.child_id, Pickup.status).where(
                    Pickup.school_id == classroom.school_id,
                    Pickup.pickup_date == day,
                    Pickup.status.in_([PickupStatus.confirmed, PickupStatus.released]),
                )
            )
        }
        # Sorted by animal, because sorting by name would give a clue to who is who.
        children = db.scalars(
            select(Child)
            .where(Child.classroom_id == classroom.id)
            .order_by(Child.animal, Child.scarf)
        )
        return [
            {"animal": child.animal, "scarf": child.scarf, "awake": child.id in going_home}
            for child in children
            if going_home.get(child.id) != PickupStatus.released
        ]


@router.get("/screen/live", response_class=StreamingResponse)
async def live_buddies(guardian_screen: ScreenCookie = None):
    first = await run_in_threadpool(buddies, guardian_screen)
    if first is None:
        raise HTTPException(401, "This screen is not connected.")

    async def events():
        latest, last_sent, stop = first, time.monotonic(), time.monotonic() + STREAM_SECONDS
        yield f"data: {json.dumps(latest)}\n\n"
        while time.monotonic() < stop:
            await asyncio.sleep(1)
            now = await run_in_threadpool(buddies, guardian_screen)
            if now is None:
                return
            if now != latest:
                latest, last_sent = now, time.monotonic()
                yield f"data: {json.dumps(latest)}\n\n"
            elif time.monotonic() - last_sent > 15:
                last_sent = time.monotonic()
                yield ": still here\n\n"

    return StreamingResponse(
        events(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
    )
