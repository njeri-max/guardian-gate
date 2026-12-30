from datetime import date
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.models import Animal, AuthorisationStatus, Scarf


def words(longest: int):
    """Text with spaces trimmed. PostgreSQL cannot store the hidden NUL character."""
    return StringConstraints(
        strip_whitespace=True, min_length=1, max_length=longest, pattern=r"^[^\x00]*$"
    )


Id = Annotated[int, Field(ge=1, le=2_147_483_647)]


class Incoming(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Outgoing(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ClassroomCreate(Incoming):
    name: Annotated[str, words(40)]


class ClassroomOut(Outgoing):
    id: int
    name: str


class ChildCreate(Incoming):
    name: Annotated[str, words(80)]
    classroom_id: Id
    animal: Animal
    scarf: Scarf


class ChildOut(Outgoing):
    id: int
    name: str
    classroom_id: int
    animal: Animal
    scarf: Scarf


class GuardianCreate(Incoming):
    name: Annotated[str, words(80)]


class GuardianOut(Outgoing):
    id: int
    name: str


class AuthorisationCreate(Incoming):
    child_id: Id
    guardian_id: Id
    pickup_date: date


class AuthorisationOut(Outgoing):
    id: int
    child: ChildOut
    guardian: GuardianOut
    pickup_date: date
    status: AuthorisationStatus
