import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

from app.demo import PASSWORD, add_demo_data
from app.main import app


@pytest.mark.parametrize("path", ["/api/", "/health", "/about", "/version"])
def test_first_endpoints_still_work(path):
    assert TestClient(app).get(path).status_code == 200


def test_demo_people_can_log_in(db):
    assert add_demo_data(db) is True
    assert add_demo_data(db) is False
    children = {"admin": 3, "gate": 3, "parent": 2, "guardian": 0}
    for name, expected in children.items():
        browser = TestClient(app)
        login = {"email": f"{name}@example.com", "password": PASSWORD}
        assert browser.post("/api/login", json=login).status_code == 204
        assert len(browser.get("/api/children").json()) == expected


def test_migrations_match_the_models():
    command.check(Config("alembic.ini"))
