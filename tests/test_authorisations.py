from datetime import UTC, date, datetime, timedelta

import pytest

import app.school
from app.models import Child, Classroom, Membership, Role, School, User


@pytest.fixture
def pickup(client, amina, school):
    child = client.post("/children", json=amina).json()
    guardian = client.post("/guardians", json={"name": "Mary Otieno"}).json()
    return {
        "child_id": child["id"],
        "guardian_id": guardian["id"],
        "pickup_date": app.school.today_at(school).isoformat(),
    }


def test_allows_a_pickup(client, pickup):
    response = client.post("/authorisations", json=pickup)
    assert response.status_code == 201
    saved = response.json()
    assert saved["child"]["name"] == "Amina"
    assert saved["guardian"]["name"] == "Mary Otieno"
    assert saved["status"] == "active"
    assert client.get("/authorisations").json() == [saved]


def test_refuses_a_day_that_has_passed(client, pickup):
    yesterday = date.fromisoformat(pickup["pickup_date"]) - timedelta(days=1)
    response = client.post("/authorisations", json=pickup | {"pickup_date": str(yesterday)})
    assert response.status_code == 422


def test_refuses_a_duplicate_until_it_is_cancelled(client, pickup):
    first = client.post("/authorisations", json=pickup).json()
    assert client.post("/authorisations", json=pickup).status_code == 409
    for _ in range(2):  # pressing cancel twice does no harm
        cancelled = client.post(f"/authorisations/{first['id']}/cancel")
        assert cancelled.json()["status"] == "cancelled"
    assert client.post("/authorisations", json=pickup).status_code == 201
    assert len(client.get("/authorisations").json()) == 2


@pytest.mark.parametrize("field", ["child_id", "guardian_id"])
def test_people_must_exist(client, pickup, field):
    assert client.post("/authorisations", json=pickup | {field: 999}).status_code == 404


def test_cannot_mix_schools(client, pickup, db):
    other = School(name="Other School")
    stranger = User(name="Stranger")
    db.add_all([other, stranger])
    db.flush()
    db.add(Membership(user_id=stranger.id, school_id=other.id, role=Role.guardian))
    room = Classroom(school_id=other.id, name="Secret")
    db.add(room)
    db.flush()
    child = Child(
        school_id=other.id, classroom_id=room.id, name="Hidden", animal="lion", scarf="spots"
    )
    db.add(child)
    db.commit()
    for change in ({"guardian_id": stranger.id}, {"child_id": child.id}):
        assert client.post("/authorisations", json=pickup | change).status_code == 404
    assert "Stranger" not in client.get("/guardians").text


def test_staff_are_not_automatically_guardians(client, pickup, school, db):
    teacher = User(name="Mr Ali")
    db.add(teacher)
    db.flush()
    db.add(Membership(user_id=teacher.id, school_id=school.id, role=Role.staff))
    db.commit()
    response = client.post("/authorisations", json=pickup | {"guardian_id": teacher.id})
    assert response.status_code == 404


def test_today_follows_the_school_clock(monkeypatch):
    class LateEvening(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2027, 1, 13, 22, 30, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(app.school, "datetime", LateEvening)
    # 22:30 in London is already 01:30 the next day in Nairobi.
    assert app.school.today_at(School(timezone="Africa/Nairobi")) == date(2027, 1, 14)
