import json

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.routers import screens


@pytest.fixture
def screen(admin, classroom, monkeypatch):
    monkeypatch.setattr(screens, "STREAM_SECONDS", 0)
    code = admin.post(f"/api/classrooms/{classroom['id']}/screen").json()["code"]
    browser = TestClient(app)
    assert browser.post("/api/screen/open", json={"code": code}).status_code == 204
    return browser


def look(screen):
    return json.loads(screen.get("/api/screen/live").text.removeprefix("data: "))


def test_buddy_wakes_only_after_the_human_check(screen, staff, aunt, child):
    asleep = [{"animal": "elephant", "scarf": "stripes", "awake": False}]
    assert look(screen) == asleep
    code = aunt.post("/api/passes", json={"child_id": child["id"]}).json()["code"]
    pickup = staff.post("/api/gate/scan", json={"code": code}).json()
    assert look(screen) == asleep
    staff.post(f"/api/pickups/{pickup['id']}/confirm")
    assert look(screen) == [asleep[0] | {"awake": True}]
    staff.post(f"/api/pickups/{pickup['id']}/release")
    assert look(screen) == []


def test_refused_adults_never_show_in_the_classroom(screen, staff, child):
    before = screen.get("/api/screen/live").text
    staff.post("/api/gate/scan", json={"code": "invented"})
    assert screen.get("/api/screen/live").text == before
    assert "Amina" not in before and "id" not in before


def test_a_screen_can_see_nothing_else(screen):
    for path in ("/api/me", "/api/children", "/api/gate/children"):
        assert screen.get(path).status_code == 401


def test_screens_must_be_connected(admin):
    assert TestClient(app).get("/api/screen/live").status_code == 401
    assert TestClient(app).post("/api/screen/open", json={"code": "no"}).status_code == 404
    assert admin.post("/api/classrooms/999/screen").status_code == 404
