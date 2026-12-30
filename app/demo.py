"""Adds made-up people for trying the app. Safe to run again.

The demo password is public, so never run this where real families are stored.
"""

import secrets
import sys
from datetime import UTC, datetime, timedelta

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import (
    Authorisation,
    Block,
    Child,
    ChildGuardian,
    ChildParent,
    Classroom,
    ClassroomScreen,
    HistoryEvent,
    Invitation,
    LoginSession,
    Membership,
    Notification,
    Pickup,
    PickupPass,
    Role,
    School,
    User,
)
from app.security import fingerprint, hasher, today_at

SCHOOL = "Acacia Demo School"
PASSWORD = "sleepy-elephant-demo"  # noqa: S105


def add_demo_data(db: Session) -> bool:
    if db.scalar(select(School.id).limit(1)):
        return False
    school = School(name=SCHOOL, timezone="Africa/Nairobi")
    db.add(school)
    fill_school(db, school, hasher.hash(PASSWORD))
    db.commit()
    return True


def fill_school(db: Session, school: School, password_hash: str | None = None) -> Classroom:
    """Adds the same made-up families to any school. Without a password, nobody can log in."""
    db.flush()
    people = {}
    for name, email, role in [
        ("Grace Njoroge", "admin", Role.admin),
        ("Daniel Ali", "gate", Role.staff),
        ("Wambui Kariuki", "parent", Role.parent),
        ("Mary Otieno", "guardian", Role.guardian),
        ("Joseph Kamau", "grandpa", Role.guardian),
    ]:
        person = User(name=name, password_hash=password_hash)
        if password_hash:
            person.email = f"{email}@example.com"
        db.add(person)
        db.flush()
        db.add(Membership(user_id=person.id, school_id=school.id, role=role))
        people[email] = person.id
    sunbirds = Classroom(school_id=school.id, name="Sunbirds")
    db.add(sunbirds)
    db.flush()
    children = [
        Child(school_id=school.id, classroom_id=sunbirds.id, name=name, animal=animal, scarf=scarf)
        for name, animal, scarf in [
            ("Amina", "elephant", "stripes"),
            ("Leo", "lion", "spots"),
            ("Zuri", "tortoise", "zigzag"),
        ]
    ]
    db.add_all(children)
    db.flush()
    amina, leo, _ = (child.id for child in children)
    db.add_all(
        [
            ChildParent(child_id=amina, parent_id=people["parent"]),
            ChildParent(child_id=leo, parent_id=people["parent"]),
            ChildGuardian(child_id=amina, guardian_id=people["guardian"], relationship="Aunt"),
            ChildGuardian(child_id=leo, guardian_id=people["grandpa"], relationship="Grandfather"),
            Authorisation(
                school_id=school.id,
                child_id=amina,
                guardian_id=people["guardian"],
                pickup_date=today_at(school),
            ),
        ]
    )
    return sunbirds


def open_pretend_school(db: Session) -> str:
    """A private school for one visitor. The key opens it, so it is stored only as a fingerprint."""
    key = secrets.token_urlsafe(24)
    name = f"Acacia School {secrets.token_hex(4)}"
    school = School(name=name, demo_key_hash=fingerprint(key))
    db.add(school)
    classroom = fill_school(db, school)
    db.add(ClassroomScreen(token_hash=fingerprint(key), classroom_id=classroom.id))
    db.commit()
    return key


def delete_old_pretend_schools(db: Session) -> int:
    """Removes everything in pretend schools older than a day. Real schools are never chosen."""
    schools = db.scalars(
        select(School.id)
        .where(
            School.demo_key_hash.is_not(None),
            School.created_at < datetime.now(UTC) - timedelta(days=1),
        )
        .with_for_update(skip_locked=True)
    ).all()
    if schools:
        people = db.scalars(
            select(Membership.user_id).where(Membership.school_id.in_(schools))
        ).all()
        children = select(Child.id).where(Child.school_id.in_(schools))
        classrooms = select(Classroom.id).where(Classroom.school_id.in_(schools))
        for table in (Notification, HistoryEvent, Pickup, Authorisation, Block, LoginSession):
            db.execute(delete(table).where(table.school_id.in_(schools)))
        for table in (PickupPass, ChildParent, ChildGuardian):
            db.execute(delete(table).where(table.child_id.in_(children)))
        db.execute(delete(ClassroomScreen).where(ClassroomScreen.classroom_id.in_(classrooms)))
        for table in (Child, Classroom, Membership):
            db.execute(delete(table).where(table.school_id.in_(schools)))
        db.execute(delete(Invitation).where(Invitation.user_id.in_(people)))
        db.execute(delete(User).where(User.id.in_(people)))
        db.execute(delete(School).where(School.id.in_(schools)))
    db.commit()
    return len(schools)


if __name__ == "__main__":
    with Session(engine) as session:
        if "--tidy" in sys.argv:
            print(f"Pretend schools deleted: {delete_old_pretend_schools(session)}")
        else:
            print("Demo data added." if add_demo_data(session) else "Data already there.")
