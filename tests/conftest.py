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
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from sqlalchemy.orm import Session  # noqa: E402

from app.db import Base, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import School  # noqa: E402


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


@pytest.fixture
def school(db):
    school = School(name="Test School")
    db.add(school)
    db.commit()
    return school


@pytest.fixture
def client(school):
    return TestClient(app)


@pytest.fixture
def classroom(client):
    return client.post("/classrooms", json={"name": "Sunbirds"}).json()


@pytest.fixture
def amina(classroom):
    return {
        "name": "Amina",
        "classroom_id": classroom["id"],
        "animal": "elephant",
        "scarf": "stripes",
    }
