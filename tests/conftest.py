import os

TEST_DATABASE_URL = os.environ.get(
    "TEST_DATABASE_URL", "postgresql+psycopg://guardian@127.0.0.1:54329/guardian_test"
)
# Tests empty the database, so refuse to touch anything that is not a test one.
if not TEST_DATABASE_URL.split("?")[0].endswith("_test"):
    raise RuntimeError("The test database name must end in _test")
os.environ["DATABASE_URL"] = TEST_DATABASE_URL

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from argon2 import PasswordHasher  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import ChildParent, Membership, School, User  # noqa: E402
from app.security import today_at  # noqa: E402


@pytest.fixture(scope="session", autouse=True)
def tables():
    command.upgrade(Config("alembic.ini"), "head")


@pytest.fixture(autouse=True)
def empty_database(tables):
    names = ", ".join(table.name for table in Base.metadata.sorted_tables)
    with engine.begin() as connection:
        connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


@pytest.fixture
def db():
    with Session(engine) as session:
        yield session


PASSWORD = "a-long-test-password"  # noqa: S105
HASHED = PasswordHasher(time_cost=1, memory_cost=8, parallelism=1).hash(PASSWORD)


@pytest.fixture
def school(db):
    school = School(name="Test School")
    db.add(school)
    db.commit()
    return school


@pytest.fixture
def log_in(db):
    """Creates a person with this role and returns their logged-in browser."""

    def make(role, school, name="Someone", child_ids=()):
        person = User(name=name, password_hash=HASHED)
        db.add(person)
        db.flush()
        person.email = f"{role}{person.id}@example.com"
        db.add(Membership(user_id=person.id, school_id=school.id, role=role))
        db.add_all(ChildParent(child_id=child, parent_id=person.id) for child in child_ids)
        db.commit()
        browser = TestClient(app)
        login = {"email": person.email, "password": PASSWORD}
        assert browser.post("/api/login", json=login).status_code == 204
        browser.person_id = person.id
        return browser

    return make


@pytest.fixture
def admin(log_in, school):
    return log_in("admin", school)


@pytest.fixture
def classroom(admin):
    return admin.post("/api/classrooms", json={"name": "Sunbirds"}).json()


@pytest.fixture
def amina(classroom):
    return {
        "name": "Amina",
        "classroom_id": classroom["id"],
        "animal": "elephant",
        "scarf": "stripes",
    }


@pytest.fixture
def child(admin, amina):
    return admin.post("/api/children", json=amina).json()


@pytest.fixture
def parent(log_in, school, child):
    return log_in("parent", school, child_ids=[child["id"]])


@pytest.fixture
def pickup(parent, child, school):
    aunt = {"name": "Mary Otieno", "relationship": "Aunt"}
    guardian = parent.post(f"/api/children/{child['id']}/guardians", json=aunt).json()["person"]
    return {
        "child_id": child["id"],
        "guardian_id": guardian["id"],
        "pickup_date": today_at(school).isoformat(),
    }


@pytest.fixture
def staff(log_in, school):
    return log_in("staff", school)


@pytest.fixture
def aunt(parent, pickup):
    """Aunt Mary, logged in through her invitation and allowed to collect Amina today."""
    details = {"name": "Mary Otieno", "relationship": "Aunt"}
    invited = parent.post(f"/api/children/{pickup['child_id']}/guardians", json=details).json()
    account = {"email": "mary@example.com", "password": PASSWORD}
    browser = TestClient(app)
    browser.post("/api/invitations/accept", json=account | {"invitation": invited["invitation"]})
    assert browser.post("/api/login", json=account).status_code == 204
    browser.person_id = invited["person"]["id"]
    allowed = parent.post("/api/authorisations", json=pickup | {"guardian_id": browser.person_id})
    browser.authorisation_id = allowed.json()["id"]
    return browser
