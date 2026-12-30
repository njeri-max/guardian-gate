import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.demo import add_demo_data
from app.main import app


@pytest.mark.parametrize("path", ["/", "/health", "/about", "/version"])
def test_first_endpoints_still_work(path):
    assert TestClient(app).get(path).status_code == 200


def test_explains_when_there_is_no_school():
    assert TestClient(app).get("/children").status_code == 503


def test_demo_data_is_added_only_once(db):
    assert add_demo_data(db) is True
    assert add_demo_data(db) is False
    assert len(TestClient(app).get("/children").json()) == 3


def test_migrations_match_the_models():
    command.check(Config("alembic.ini"))
