from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError
from sqlalchemy import func, select, text, update
from sqlalchemy.exc import DBAPIError

from app.config import Settings, settings
from app.db import Base
from app.main import app
from app.models import HistoryEvent, School, User
from app.routers import demo


@pytest.fixture
def demo_on(monkeypatch):
    monkeypatch.setattr(settings, "demo", True)


@pytest.fixture
def key(demo_on):
    return TestClient(app).post("/api/demo").json()["key"]


def enter(key, role):
    browser = TestClient(app)
    answer = browser.post("/api/demo/enter", json={"key": key, "role": role})
    assert answer.status_code == 204
    return browser


def collect_amina(key):
    aunt, gate = enter(key, "guardian"), enter(key, "staff")
    [permission] = aunt.get("/api/authorisations").json()
    code = aunt.post("/api/passes", json={"child_id": permission["child"]["id"]}).json()["code"]
    pickup = gate.post("/api/gate/scan", json={"code": code}).json()
    for step in ("confirm", "release"):
        assert gate.post(f"/api/pickups/{pickup['id']}/{step}").status_code == 200


def test_demo_is_off_unless_turned_on(school):
    visitor = TestClient(app)
    assert visitor.get("/api/demo").json() == {"open": False}
    assert visitor.post("/api/demo").status_code == 404
    entering = {"key": "x", "role": "admin"}
    assert visitor.post("/api/demo/enter", json=entering).status_code == 404


def test_visitor_can_play_a_whole_pickup(key):
    collect_amina(key)
    news = enter(key, "parent").get("/api/notifications").json()
    assert [note["kind"] for note in news] == ["released"]
    assert enter(key, "admin").get("/api/history/check").json()["intact"] is True


def test_visitors_never_meet(key):
    other = TestClient(app).post("/api/demo").json()["key"]
    collect_amina(key)
    assert enter(other, "admin").get("/api/pickups").json() == []
    ours, theirs = (
        {child["id"] for child in enter(each, "admin").get("/api/children").json()}
        for each in (key, other)
    )
    assert ours and theirs and not ours & theirs


def test_no_key_opens_a_real_school(demo_on, admin, school):
    visitor = TestClient(app)
    for guess in ("", "None", "null", str(school.id), school.name):
        answer = visitor.post("/api/demo/enter", json={"key": guess, "role": "admin"})
        assert answer.status_code == 404


def test_old_pretend_schools_are_deleted_and_nothing_else(admin, amina, key, db):
    admin.post("/api/children", json=amina)
    child_id = admin.get("/api/children").json()[0]["id"]
    block = {"child_id": child_id, "name": "Someone", "reason": "Court order"}
    assert admin.post("/api/blocks", json=block).status_code == 201
    collect_amina(key)
    parent = enter(key, "parent")
    leo = parent.get("/api/children").json()[1]["id"]
    invited = {"name": "Achieng", "relationship": "Aunt"}
    assert parent.post(f"/api/children/{leo}/guardians", json=invited).status_code == 201
    # Everything is old, but only the pretend school may go.
    db.execute(update(School).values(created_at=datetime.now(UTC) - timedelta(days=2)))
    db.commit()
    fresh = TestClient(app).post("/api/demo").json()["key"]

    gone = TestClient(app).post("/api/demo/enter", json={"key": key, "role": "admin"})
    assert gone.status_code == 404
    assert enter(fresh, "admin").get("/api/me").status_code == 200
    assert admin.get("/api/history/check").json()["events"] == 1
    assert len(admin.get("/api/children").json()) == 1
    assert db.scalar(select(func.count()).select_from(User)) == 1 + 5
    for table in Base.metadata.sorted_tables:
        if "school_id" in table.c:
            schools = set(db.scalars(select(table.c.school_id)))
            assert schools <= set(db.scalars(select(School.id))), table.name


def test_real_history_still_cannot_be_deleted(admin, key, db):
    child = admin.post("/api/classrooms", json={"name": "Weavers"}).json()
    details = {"name": "Zuri", "classroom_id": child["id"], "animal": "lion", "scarf": "spots"}
    child_id = admin.post("/api/children", json=details).json()["id"]
    admin.post("/api/blocks", json={"child_id": child_id, "name": "X", "reason": "Y"})
    assert db.scalar(select(func.count()).select_from(HistoryEvent)) == 1
    with pytest.raises(DBAPIError, match="cannot be changed"):
        db.execute(text("DELETE FROM history_events"))


def test_number_of_new_schools_is_limited(demo_on, monkeypatch):
    monkeypatch.setattr(demo, "SCHOOLS_PER_HOUR", 2)
    visitor = TestClient(app)
    assert [visitor.post("/api/demo").status_code for _ in range(3)] == [201, 201, 429]


def test_hosted_site_refuses_to_start_with_the_public_key():
    with pytest.raises(ValidationError, match="HISTORY_KEY"):
        Settings(secure_cookies=True)
    hosted = Settings(secure_cookies=True, history_key="private", database_url="postgres://a@b/c")
    assert hosted.database_url == "postgresql+psycopg://a@b/c"
