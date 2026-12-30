from fastapi import APIRouter, HTTPException
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app.db import Db
from app.models import Authorisation, AuthorisationStatus, Child, Membership, Role, User
from app.schemas import AuthorisationCreate, AuthorisationOut, GuardianCreate, GuardianOut, Id
from app.school import CurrentSchool, today_at

router = APIRouter()


@router.post("/guardians", status_code=201, response_model=GuardianOut, tags=["guardians"])
def add_guardian(details: GuardianCreate, db: Db, school: CurrentSchool):
    guardian = User(name=details.name)
    db.add(guardian)
    db.flush()  # gives the guardian an id, without saving permanently yet
    db.add(Membership(user_id=guardian.id, school_id=school.id, role=Role.guardian))
    db.commit()
    return guardian


@router.get("/guardians", response_model=list[GuardianOut], tags=["guardians"])
def list_guardians(db: Db, school: CurrentSchool):
    return db.scalars(
        select(User)
        .join(Membership, Membership.user_id == User.id)
        .where(Membership.school_id == school.id, Membership.role == Role.guardian)
        .order_by(User.name, User.id)
    ).all()


@router.post(
    "/authorisations", status_code=201, response_model=AuthorisationOut, tags=["authorisations"]
)
def allow_pickup(details: AuthorisationCreate, db: Db, school: CurrentSchool):
    child = db.get(Child, details.child_id)
    if child is None or child.school_id != school.id:
        raise HTTPException(404, "Child not found.")
    if db.get(Membership, (details.guardian_id, school.id, Role.guardian)) is None:
        raise HTTPException(404, "Guardian not found.")
    if details.pickup_date < today_at(school):
        raise HTTPException(422, "The pickup day has already passed.")

    authorisation = Authorisation(school_id=school.id, **details.model_dump())
    db.add(authorisation)
    try:
        db.commit()
    except IntegrityError as error:
        raise HTTPException(409, "This guardian is already allowed on that day.") from error
    return authorisation


@router.get("/authorisations", response_model=list[AuthorisationOut], tags=["authorisations"])
def list_authorisations(db: Db, school: CurrentSchool):
    return db.scalars(
        select(Authorisation)
        .options(joinedload(Authorisation.child), joinedload(Authorisation.guardian))
        .where(Authorisation.school_id == school.id)
        .order_by(Authorisation.pickup_date.desc(), Authorisation.id)
    ).all()


@router.post(
    "/authorisations/{authorisation_id}/cancel",
    response_model=AuthorisationOut,
    tags=["authorisations"],
)
def cancel_authorisation(authorisation_id: Id, db: Db, school: CurrentSchool):
    authorisation = db.get(Authorisation, authorisation_id)
    if authorisation is None or authorisation.school_id != school.id:
        raise HTTPException(404, "Permission not found.")
    authorisation.status = AuthorisationStatus.cancelled  # kept, not deleted, for the history
    db.commit()
    return authorisation
