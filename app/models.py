from datetime import date, datetime
from enum import StrEnum

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Index,
    String,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Animal(StrEnum):
    elephant = "elephant"
    lion = "lion"
    tortoise = "tortoise"
    giraffe = "giraffe"
    zebra = "zebra"
    hippo = "hippo"
    rhino = "rhino"
    monkey = "monkey"
    flamingo = "flamingo"
    cheetah = "cheetah"
    warthog = "warthog"
    ostrich = "ostrich"


class Scarf(StrEnum):
    stripes = "stripes"
    spots = "spots"
    zigzag = "zigzag"
    checks = "checks"


class Role(StrEnum):
    parent = "parent"
    guardian = "guardian"
    staff = "staff"
    admin = "admin"


class AuthorisationStatus(StrEnum):
    active = "active"
    cancelled = "cancelled"


def one_of(column: str, options: type[StrEnum]) -> CheckConstraint:
    allowed = ", ".join(f"'{option}'" for option in options)
    return CheckConstraint(f"{column} IN ({allowed})", name=column)


class School(Base):
    __tablename__ = "schools"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(120), unique=True)
    timezone: Mapped[str] = mapped_column(String(64), server_default="Africa/Nairobi")


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(80))
    # Empty until the person accepts an invitation and can log in.
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    password_hash: Mapped[str | None] = mapped_column(String(200))


class Membership(Base):
    """What a person does at a school. One person can hold several roles."""

    __tablename__ = "memberships"
    __table_args__ = (one_of("role", Role),)

    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), primary_key=True, index=True)
    role: Mapped[str] = mapped_column(String(20), primary_key=True)


class Classroom(Base):
    __tablename__ = "classrooms"
    __table_args__ = (
        UniqueConstraint("id", "school_id"),
        Index("uq_classrooms_school_name", "school_id", text("lower(name)"), unique=True),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    name: Mapped[str] = mapped_column(String(40))


class Child(Base):
    __tablename__ = "children"
    __table_args__ = (
        UniqueConstraint("id", "school_id"),
        UniqueConstraint("classroom_id", "animal", "scarf", name="uq_children_buddy"),
        # Both columns together: a child cannot be put in another school's classroom.
        ForeignKeyConstraint(
            ["classroom_id", "school_id"], ["classrooms.id", "classrooms.school_id"]
        ),
        one_of("animal", Animal),
        one_of("scarf", Scarf),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), index=True)
    classroom_id: Mapped[int]
    name: Mapped[str] = mapped_column(String(80))
    animal: Mapped[str] = mapped_column(String(20))
    scarf: Mapped[str] = mapped_column(String(20))


class ChildParent(Base):
    __tablename__ = "child_parents"

    child_id: Mapped[int] = mapped_column(ForeignKey("children.id"), primary_key=True)
    parent_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True, index=True)


class ChildGuardian(Base):
    """An adult the family trusts. They still need permission for a particular day."""

    __tablename__ = "child_guardians"

    child_id: Mapped[int] = mapped_column(ForeignKey("children.id"), primary_key=True)
    guardian_id: Mapped[int] = mapped_column(ForeignKey("users.id"), primary_key=True, index=True)
    relationship: Mapped[str] = mapped_column(String(40))


class LoginSession(Base):
    __tablename__ = "login_sessions"

    # Only a fingerprint of the cookie, so a leaked database cannot be used to log in.
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"))
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class Invitation(Base):
    __tablename__ = "invitations"

    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class FailedLogin(Base):
    __tablename__ = "failed_logins"
    __table_args__ = (Index("ix_failed_logins_lookup", "key_hash", "at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    key_hash: Mapped[str] = mapped_column(String(64))
    at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class Authorisation(Base):
    """Permission for one guardian to collect one child on one day."""

    __tablename__ = "authorisations"
    __table_args__ = (
        ForeignKeyConstraint(["child_id", "school_id"], ["children.id", "children.school_id"]),
        one_of("status", AuthorisationStatus),
        Index(
            "uq_authorisations_active",
            "child_id",
            "guardian_id",
            "pickup_date",
            unique=True,
            postgresql_where=text("status = 'active'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    school_id: Mapped[int] = mapped_column(ForeignKey("schools.id"), index=True)
    child_id: Mapped[int]
    guardian_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    pickup_date: Mapped[date]
    status: Mapped[str] = mapped_column(String(20), server_default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    child: Mapped[Child] = relationship(viewonly=True)
    guardian: Mapped[User] = relationship()
