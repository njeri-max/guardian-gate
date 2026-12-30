from typing import Annotated

from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app.db import Db
from app.models import Child, Classroom, Role
from app.schemas import ChildCreate, ChildOut, ClassroomCreate, ClassroomOut, Id
from app.security import AdminOnly, Caller, LoggedIn, needs, visible_children

router = APIRouter()


@router.post("/classrooms", status_code=201, response_model=ClassroomOut, tags=["classrooms"])
def add_classroom(details: ClassroomCreate, db: Db, caller: AdminOnly):
    classroom = Classroom(school_id=caller.school.id, name=details.name)
    db.add(classroom)
    try:
        db.commit()
    except IntegrityError as error:
        raise HTTPException(409, "There is already a classroom with that name.") from error
    return classroom


@router.get("/classrooms", response_model=list[ClassroomOut], tags=["classrooms"])
def list_classrooms(db: Db, caller: Annotated[Caller, needs(Role.admin, Role.staff)]):
    return db.scalars(
        select(Classroom).where(Classroom.school_id == caller.school.id).order_by(Classroom.name)
    ).all()


@router.post("/children", status_code=201, response_model=ChildOut, tags=["children"])
def add_child(details: ChildCreate, db: Db, caller: AdminOnly):
    classroom = db.get(Classroom, details.classroom_id)
    if classroom is None or classroom.school_id != caller.school.id:
        raise HTTPException(404, "Classroom not found.")
    child = Child(school_id=caller.school.id, **details.model_dump())
    db.add(child)
    try:
        db.commit()
    except IntegrityError as error:
        # The database decides, so two requests at the same instant cannot both win.
        raise HTTPException(
            409, "Another child in this classroom already has that buddy."
        ) from error
    return child


@router.get("/children", response_model=list[ChildOut], tags=["children"])
def list_children(db: Db, caller: LoggedIn):
    return db.scalars(visible_children(caller).order_by(Child.name, Child.id)).all()


@router.get("/children/{child_id}", response_model=ChildOut, tags=["children"])
def get_child(child_id: Id, db: Db, caller: LoggedIn):
    child = db.scalar(visible_children(caller).where(Child.id == child_id))
    if child is None:
        raise HTTPException(404, "Child not found.")
    return child
