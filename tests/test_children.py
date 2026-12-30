from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from app.models import Classroom, School


def test_adds_and_finds_a_child(admin, amina):
    response = admin.post("/api/children", json=amina)
    assert response.status_code == 201
    child = response.json()
    assert child == {"id": child["id"], **amina}
    assert admin.get(f"/api/children/{child['id']}").json() == child
    assert admin.get("/api/children").json() == [child]


@pytest.mark.parametrize(
    "change",
    [
        {"name": ""},
        {"name": "   "},
        {"name": "a" * 81},
        {"name": "a\x00b"},
        {"animal": "dragon"},
        {"scarf": "invisible"},
        {"classroom_id": 0},
        {"classroom_id": 2**31},
        {"id": 99},
        {"school_id": 2},
    ],
)
def test_rejects_bad_details(admin, amina, change):
    assert admin.post("/api/children", json=amina | change).status_code == 422
    assert admin.get("/api/children").json() == []


@pytest.mark.parametrize("field", ["name", "classroom_id", "animal", "scarf"])
def test_every_field_is_required(admin, amina, field):
    del amina[field]
    assert admin.post("/api/children", json=amina).status_code == 422


def test_buddy_is_unique_within_a_classroom(admin, amina):
    admin.post("/api/children", json=amina)
    assert admin.post("/api/children", json=amina | {"name": "Leo"}).status_code == 409
    assert admin.post("/api/children", json=amina | {"scarf": "spots"}).status_code == 201
    weavers = admin.post("/api/classrooms", json={"name": "Weavers"}).json()
    assert (
        admin.post("/api/children", json=amina | {"classroom_id": weavers["id"]}).status_code == 201
    )


def test_only_one_child_wins_a_buddy_race(admin, amina):
    together = Barrier(8)

    def add(number):
        together.wait(timeout=10)
        return admin.post("/api/children", json=amina | {"name": f"Child {number}"}).status_code

    with ThreadPoolExecutor(8) as pool:
        results = list(pool.map(add, range(8)))
    assert sorted(results) == [201] + [409] * 7


def test_classroom_names_ignore_capitals(admin, classroom):
    assert admin.post("/api/classrooms", json={"name": "SUNBIRDS"}).status_code == 409
    assert admin.get("/api/classrooms").json() == [classroom]


def test_other_schools_stay_hidden(admin, amina, db):
    other = School(name="Other School")
    db.add(other)
    db.flush()
    room = Classroom(school_id=other.id, name="Secret")
    db.add(room)
    db.commit()
    assert admin.post("/api/children", json=amina | {"classroom_id": room.id}).status_code == 404
    assert "Secret" not in admin.get("/api/classrooms").text


def test_unknown_child_is_not_found(admin):
    assert admin.get("/api/children/999").status_code == 404
