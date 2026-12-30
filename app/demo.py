"""Adds made-up people for trying the app. Safe to run again."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db import engine
from app.models import Authorisation, Child, Classroom, Membership, Role, School, User
from app.school import today_at


def add_demo_data(db: Session) -> bool:
    if db.scalar(select(School.id).limit(1)):
        return False
    school = School(name="Acacia Demo School", timezone="Africa/Nairobi")
    mary, joseph = User(name="Mary Otieno"), User(name="Joseph Kamau")
    db.add_all([school, mary, joseph])
    db.flush()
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
    for person in (mary, joseph):
        db.add(Membership(user_id=person.id, school_id=school.id, role=Role.guardian))
    db.flush()
    db.add(
        Authorisation(
            school_id=school.id,
            child_id=children[0].id,
            guardian_id=mary.id,
            pickup_date=today_at(school),
        )
    )
    db.commit()
    return True


if __name__ == "__main__":
    with Session(engine) as session:
        print("Demo data added." if add_demo_data(session) else "Data already there.")
