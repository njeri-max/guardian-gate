from datetime import UTC, date, datetime, timedelta

import pytest

import app.security
from app.models import School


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
        "pickup_date": app.security.today_at(school).isoformat(),
    }


def test_parent_allows_a_pickup(parent, pickup):
    response = parent.post("/api/authorisations", json=pickup)
    assert response.status_code == 201
    saved = response.json()
    assert (saved["child"]["name"], saved["guardian"]["name"]) == ("Amina", "Mary Otieno")
    assert saved["status"] == "active"
    assert parent.get("/api/authorisations").json() == [saved]
    trusted = parent.get(f"/api/children/{pickup['child_id']}/guardians").json()
    assert [adult["relationship"] for adult in trusted] == ["Aunt"]


def test_refuses_a_day_that_has_passed(parent, pickup):
    yesterday = date.fromisoformat(pickup["pickup_date"]) - timedelta(days=1)
    response = parent.post("/api/authorisations", json=pickup | {"pickup_date": str(yesterday)})
    assert response.status_code == 422


def test_refuses_a_duplicate_until_it_is_cancelled(parent, pickup):
    first = parent.post("/api/authorisations", json=pickup).json()
    assert parent.post("/api/authorisations", json=pickup).status_code == 409
    for _ in range(2):  # pressing cancel twice does no harm
        cancelled = parent.post(f"/api/authorisations/{first['id']}/cancel")
        assert cancelled.json()["status"] == "cancelled"
    assert parent.post("/api/authorisations", json=pickup).status_code == 201
    assert len(parent.get("/api/authorisations").json()) == 2


@pytest.mark.parametrize("field", ["child_id", "guardian_id"])
def test_people_must_exist(parent, pickup, field):
    assert parent.post("/api/authorisations", json=pickup | {field: 999}).status_code == 404


def test_guardian_must_be_trusted_for_that_child(admin, amina, pickup):
    leo = admin.post("/api/children", json=amina | {"name": "Leo", "animal": "lion"}).json()
    response = admin.post("/api/authorisations", json=pickup | {"child_id": leo["id"]})
    assert response.status_code == 404


def test_another_parent_cannot_see_or_change_anything(log_in, school, admin, amina, parent, pickup):
    saved = parent.post("/api/authorisations", json=pickup).json()
    leo = admin.post("/api/children", json=amina | {"name": "Leo", "animal": "lion"}).json()
    other = log_in("parent", school, child_ids=[leo["id"]])
    child = pickup["child_id"]
    assert [seen["name"] for seen in other.get("/api/children").json()] == ["Leo"]
    assert other.get(f"/api/children/{child}").status_code == 404
    assert other.get(f"/api/children/{child}/guardians").status_code == 404
    assert other.get("/api/authorisations").json() == []
    assert other.post("/api/authorisations", json=pickup).status_code == 404
    assert other.post(f"/api/authorisations/{saved['id']}/cancel").status_code == 404
    aunt = {"name": "Not family", "relationship": "Aunt"}
    assert other.post(f"/api/children/{child}/guardians", json=aunt).status_code == 404


def test_another_school_cannot_see_or_change_anything(log_in, db, parent, pickup):
    saved = parent.post("/api/authorisations", json=pickup).json()
    elsewhere = School(name="Other School")
    db.add(elsewhere)
    db.commit()
    other = log_in("admin", elsewhere)
    for path in ("children", "classrooms", "authorisations"):
        assert other.get(f"/api/{path}").json() == []
    assert other.get(f"/api/children/{pickup['child_id']}").status_code == 404
    assert other.post("/api/authorisations", json=pickup).status_code == 404
    assert other.post(f"/api/authorisations/{saved['id']}/cancel").status_code == 404
    parent_of_amina = {"name": "X", "role": "parent", "child_ids": [pickup["child_id"]]}
    assert other.post("/api/people", json=parent_of_amina).status_code == 404


def test_today_follows_the_school_clock(monkeypatch):
    class LateEvening(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 1, 13, 22, 30, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(app.security, "datetime", LateEvening)
    # 22:30 in London is already 01:30 the next day in Nairobi.
    assert app.security.today_at(School(timezone="Africa/Nairobi")) == date(2027, 1, 14)
