from datetime import date, datetime
from typing import Annotated
from zoneinfo import ZoneInfo

from fastapi import Depends, HTTPException
from sqlalchemy import select

from app.db import Db
from app.models import School


def current_school(db: Db) -> School:
    """Until login exists (milestone 2), everyone works in the first school."""
    school = db.scalar(select(School).order_by(School.id).limit(1))
    if school is None:
        raise HTTPException(503, "No school yet. Run: make demo")
    return school


CurrentSchool = Annotated[School, Depends(current_school)]


def today_at(school: School) -> date:
    """Today where the school is, wherever the server happens to be."""
    return datetime.now(ZoneInfo(school.timezone)).date()
