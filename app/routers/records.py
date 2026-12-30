from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import select, update
from sqlalchemy.orm import joinedload

from app.db import Db
from app.models import Block, Child, HistoryEvent, Notification
from app.schemas import BlockCreate, BlockOut, HistoryCheck, HistoryOut, Id, NotificationOut
from app.security import AdminOnly, LoggedIn
from app.services.history import check, lock_school, record

router = APIRouter()


@router.post("/blocks", status_code=201, response_model=BlockOut, tags=["blocks"])
def block_adult(details: BlockCreate, db: Db, caller: AdminOnly):
    child = db.get(Child, details.child_id)
    if child is None or child.school_id != caller.school.id:
        raise HTTPException(404, "Child not found.")
    lock_school(db, caller.school.id)
    block = Block(school_id=caller.school.id, **details.model_dump())
    db.add(block)
    db.flush()
    record(db, caller.school.id, caller.user.id, "block_added", block_id=block.id)
    db.commit()
    return block


@router.get("/blocks", response_model=list[BlockOut], tags=["blocks"])
def list_blocks(db: Db, caller: AdminOnly):
    return db.scalars(
        select(Block).where(Block.school_id == caller.school.id).order_by(Block.id.desc())
    ).all()


@router.post("/blocks/{block_id}/lift", response_model=BlockOut, tags=["blocks"])
def lift_block(block_id: Id, db: Db, caller: AdminOnly):
    lock_school(db, caller.school.id)
    block = db.get(Block, block_id)
    if block is None or block.school_id != caller.school.id:
        raise HTTPException(404, "Block not found.")
    if block.lifted_at is None:
        block.lifted_at = datetime.now(UTC)
        record(db, caller.school.id, caller.user.id, "block_lifted", block_id=block.id)
        db.commit()
    return block


@router.get("/history", response_model=list[HistoryOut], tags=["history"])
def read_history(
    db: Db, caller: AdminOnly, before: Id | None = None, limit: int = Query(50, ge=1, le=200)
):
    query = select(HistoryEvent).where(HistoryEvent.school_id == caller.school.id)
    if before:
        query = query.where(HistoryEvent.number < before)
    return db.scalars(query.order_by(HistoryEvent.number.desc()).limit(limit)).all()


@router.get("/history/check", tags=["history"])
def check_history(db: Db, caller: AdminOnly) -> HistoryCheck:
    events, first_problem, latest = check(db, caller.school.id)
    return HistoryCheck(
        intact=first_problem is None,
        events=events,
        first_problem=first_problem,
        latest_seal=latest,
    )


@router.get("/notifications", response_model=list[NotificationOut], tags=["notifications"])
def list_notifications(db: Db, caller: LoggedIn):
    return db.scalars(
        select(Notification)
        .options(joinedload(Notification.child))
        .where(Notification.user_id == caller.user.id, Notification.school_id == caller.school.id)
        .order_by(Notification.id.desc())
        .limit(50)
    ).all()


@router.post("/notifications/read", status_code=204, tags=["notifications"])
def mark_notifications_read(db: Db, caller: LoggedIn):
    db.execute(
        update(Notification)
        .where(
            Notification.user_id == caller.user.id,
            Notification.school_id == caller.school.id,
            Notification.read_at.is_(None),
        )
        .values(read_at=datetime.now(UTC))
    )
    db.commit()
