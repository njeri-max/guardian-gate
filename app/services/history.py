"""A history that shows if someone changes it."""

import hashlib
import hmac
import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.models import HistoryEvent, School

START = "0" * 64


def lock_school(db: Session, school_id: int) -> None:
    """Lets one safety decision happen at a time in each school, until the next commit."""
    db.execute(select(School.id).where(School.id == school_id).with_for_update(key_share=True))


def seal(event: HistoryEvent, previous: str) -> str:
    contents = json.dumps(
        [
            previous,
            event.school_id,
            event.number,
            event.at.astimezone(UTC).isoformat(),
            event.actor_id,
            event.action,
            event.details,
        ],
        sort_keys=True,
    )
    key = settings.history_key.get_secret_value().encode()
    return hmac.new(key, contents.encode(), hashlib.sha256).hexdigest()


def record(db: Session, school_id: int, actor_id: int, action: str, **details: int | str) -> None:
    lock_school(db, school_id)
    last = db.scalar(
        select(HistoryEvent)
        .where(HistoryEvent.school_id == school_id)
        .order_by(HistoryEvent.number.desc())
        .limit(1)
    )
    event = HistoryEvent(
        school_id=school_id,
        number=last.number + 1 if last else 1,
        at=datetime.now(UTC),
        actor_id=actor_id,
        action=action,
        details=details,
    )
    event.seal = seal(event, last.seal if last else START)
    db.add(event)
    db.flush()


def check(db: Session, school_id: int) -> tuple[int, int | None, str | None]:
    """Returns how many events are sound, the first damaged number, and the latest seal."""
    previous, count = START, 0
    events = db.scalars(
        select(HistoryEvent)
        .where(HistoryEvent.school_id == school_id)
        .order_by(HistoryEvent.number)
        .execution_options(yield_per=500)
    )
    for event in events:
        expected = seal(event, previous)
        if event.number != count + 1 or not hmac.compare_digest(event.seal, expected):
            return count, count + 1, None
        previous, count = event.seal, event.number
    return count, None, previous if count else None
