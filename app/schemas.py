from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, SecretStr, StringConstraints

from app.models import Animal, AuthorisationStatus, PickupStatus, Role, Scarf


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


class PersonOut(Outgoing):
    id: int
    name: str


class GuardianCreate(Incoming):
    name: Annotated[str, words(80)]
    relationship: Annotated[str, words(40)] = Field(examples=["Aunt"])


class GuardianOut(PersonOut):
    relationship: str


class PersonCreate(Incoming):
    name: Annotated[str, words(80)]
    role: Role
    child_ids: list[Id] = Field(default=[], max_length=20, description="Only for parents")


class Invited(BaseModel):
    """The code is shown once. Whoever holds it can set this person's password."""

    person: PersonOut
    invitation: str


Email = Annotated[
    str,
    StringConstraints(
        strip_whitespace=True,
        to_lower=True,
        max_length=254,
        pattern=r"^[^@\s\x00]+@[^@\s\x00]+\.[^@\s\x00]+$",
    ),
]


class Login(Incoming):
    email: Email
    password: SecretStr = Field(max_length=128)


class AcceptInvitation(Incoming):
    invitation: Annotated[str, words(100)]
    email: Email
    password: SecretStr = Field(min_length=12, max_length=128)


class Me(BaseModel):
    id: int
    name: str
    school: str
    today: date
    roles: list[Role]


class AuthorisationCreate(Incoming):
    child_id: Id
    guardian_id: Id
    pickup_date: date


class AuthorisationOut(Outgoing):
    id: int
    child: ChildOut
    guardian: PersonOut
    pickup_date: date
    status: AuthorisationStatus


class PassCreate(Incoming):
    child_id: Id


class PassOut(BaseModel):
    code: str
    expires_at: datetime


class Scan(Incoming):
    code: Annotated[str, words(100)]


class WithoutPass(Incoming):
    child_id: Id
    adult_id: Id
    reason: Annotated[str, words(300)] = Field(examples=["Phone is dead. ID checked."])


class LateNotice(BaseModel):
    parents_told: int


class PickupOut(Outgoing):
    id: int
    child: ChildOut
    adult: PersonOut
    status: PickupStatus
    without_pass_reason: str | None
    updated_at: datetime


class ExpectedAdult(PersonOut):
    relationship: str


class GateChild(BaseModel):
    child: ChildOut
    status: PickupStatus | None = Field(description="Empty while the child is still waiting")
    pickup_id: int | None
    expected: list[ExpectedAdult]


class BlockCreate(Incoming):
    child_id: Id
    name: Annotated[str, words(80)]
    reason: Annotated[str, words(300)]


class BlockOut(Outgoing):
    id: int
    child_id: int
    name: str
    reason: str
    lifted_at: datetime | None


class HistoryOut(Outgoing):
    number: int
    at: datetime
    actor_id: int
    action: str
    details: dict[str, int | str]


class HistoryCheck(BaseModel):
    intact: bool
    events: int
    first_problem: int | None
    latest_seal: str | None = Field(description="Keep a copy elsewhere to notice missing events")


class NotificationOut(Outgoing):
    id: int
    child: ChildOut
    kind: str
    at: datetime
    read_at: datetime | None
