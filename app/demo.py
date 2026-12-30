"""Adds made-up people for trying the app. Safe to run again.

The demo password is public, so never run this where real families are stored.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import (
    Authorisation,
    Child,
    ChildGuardian,
    ChildParent,
    Classroom,
    Membership,
    Role,
    School,
    User,
)
from app.security import hasher, today_at

SCHOOL = "Acacia Demo School"
PASSWORD = "sleepy-elephant-demo"  # noqa: S105


def add_demo_data(db: Session) -> bool:
    if db.scalar(select(School.id).limit(1)):
        return False
    school = School(name=SCHOOL, timezone="Africa/Nairobi")
    db.add(school)
    db.flush()
    hashed = hasher.hash(PASSWORD)
    people = {}
    for name, email, role in [
        ("Grace Njoroge", "admin", Role.admin),
        ("Daniel Ali", "gate", Role.staff),
        ("Wambui Kariuki", "parent", Role.parent),
        ("Mary Otieno", "guardian", Role.guardian),
        ("Joseph Kamau", "grandpa", Role.guardian),
    ]:
        person = User(name=name, email=f"{email}@example.com", password_hash=hashed)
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
    db.commit()
    return True


if __name__ == "__main__":
    with Session(engine) as session:
        print("Demo data added." if add_demo_data(session) else "Data already there.")
