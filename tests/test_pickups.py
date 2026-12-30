from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest
from sqlalchemy import text, update
from sqlalchemy.exc import DBAPIError

from app.models import Membership, Pickup, PickupPass, School


@pytest.fixture
def code(aunt, child):
    response = aunt.post("/api/passes", json={"child_id": child["id"]})
    assert response.status_code == 201
    return response.json()["code"]


def scan(browser, code):
    return browser.post("/api/gate/scan", json={"code": code})


def step(browser, pickup, name):
    return browser.post(f"/api/pickups/{pickup['id']}/{name}")


def kinds(browser):
    return [note["kind"] for note in browser.get("/api/notifications").json()]


def test_a_whole_safe_pickup(staff, parent, admin, code):
    scanned = scan(staff, code)
    assert scanned.status_code == 201
    pickup = scanned.json()
    assert (pickup["child"]["name"], pickup["adult"]["name"]) == ("Amina", "Mary Otieno")
    assert pickup["status"] == "awaiting_check"
    assert step(staff, pickup, "confirm").json()["status"] == "confirmed"
    assert kinds(parent) == []
    assert step(staff, pickup, "release").json()["status"] == "released"
    assert kinds(parent) == ["released"]
    assert staff.get("/api/gate/children").json()[0]["status"] == "released"
    assert admin.get("/api/history/check").json()["intact"] is True
    parent.post("/api/notifications/read")
    assert parent.get("/api/notifications").json()[0]["read_at"]


def test_parent_can_collect_their_own_child(parent, staff, child):
    code = parent.post("/api/passes", json={"child_id": child["id"]}).json()["code"]
    assert scan(staff, code).status_code == 201


def test_two_gates_scan_one_pass_together(staff, code):
    together = Barrier(6)

    def scan_now(_):
        together.wait(timeout=10)
        return scan(staff, code).status_code

    with ThreadPoolExecutor(6) as pool:
        assert sorted(pool.map(scan_now, range(6))) == [201] + [409] * 5


def test_two_adults_cannot_collect_one_child(parent, staff, child, code):
    other = parent.post("/api/passes", json={"child_id": child["id"]}).json()["code"]
    together = Barrier(2)

    def scan_now(each):
        together.wait(timeout=10)
        return scan(staff, each).status_code

    with ThreadPoolExecutor(2) as pool:
        assert sorted(pool.map(scan_now, [code, other])) == [201, 409]


def test_copied_expired_and_invented_passes_fail(staff, admin, aunt, child, code, db):
    assert scan(staff, code).status_code == 201
    assert scan(staff, code).json()["reason"] == "used_pass"
    assert kinds(admin) == ["used_pass"]
    fresh = aunt.post("/api/passes", json={"child_id": child["id"]}).json()["code"]
    db.execute(update(PickupPass).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    assert scan(staff, fresh).json()["reason"] == "expired_pass"
    assert scan(staff, "invented").json()["reason"] == "unknown_pass"


def test_a_new_pass_replaces_the_old_one(aunt, staff, child, code):
    newer = aunt.post("/api/passes", json={"child_id": child["id"]}).json()["code"]
    assert scan(staff, code).json()["reason"] == "unknown_pass"
    assert scan(staff, newer).status_code == 201


def test_pass_from_another_school_is_unknown(log_in, db, code):
    elsewhere = School(name="Other School")
    db.add(elsewhere)
    db.commit()
    answer = scan(log_in("staff", elsewhere), code).json()
    assert answer["reason"] == "unknown_pass" and "Amina" not in str(answer)


def test_no_permission_no_pass(aunt, parent, staff, child, code):
    parent.post(f"/api/authorisations/{aunt.authorisation_id}/cancel")
    assert aunt.post("/api/passes", json={"child_id": child["id"]}).status_code == 403
    assert scan(staff, code).json()["reason"] == "no_permission"


def test_permission_cancelled_after_the_scan_stops_the_pickup(aunt, parent, staff, code):
    pickup = scan(staff, code).json()
    parent.post(f"/api/authorisations/{aunt.authorisation_id}/cancel")
    assert step(staff, pickup, "confirm").json()["reason"] == "no_permission"
    assert staff.get("/api/pickups").json()[0]["status"] == "rejected"


@pytest.mark.parametrize("when", ["before scan", "before confirm", "before release"])
def test_a_block_always_wins(admin, staff, aunt, child, code, when):
    block = {"child_id": child["id"], "name": "  MARY  otiéno ", "reason": "Court order"}
    pickup = None
    if when != "before scan":
        pickup = scan(staff, code).json()
    if when == "before release":
        step(staff, pickup, "confirm")
    assert admin.post("/api/blocks", json=block).status_code == 201
    name = "confirm" if when == "before confirm" else "release"
    answer = step(staff, pickup, name) if pickup else scan(staff, code)
    assert answer.json()["reason"] == "blocked"
    assert "Court order" not in answer.text
    assert "blocked" in kinds(admin)
    refused = aunt.post("/api/passes", json={"child_id": child["id"]})
    assert refused.status_code == 403 and "block" not in refused.text.lower()


def test_blocks_stop_parents_too_until_lifted(admin, parent, child):
    block = {"child_id": child["id"], "name": "Someone", "reason": "Court order"}
    saved = admin.post("/api/blocks", json=block).json()
    assert parent.post("/api/passes", json={"child_id": child["id"]}).status_code == 403
    assert admin.post(f"/api/blocks/{saved['id']}/lift").json()["lifted_at"]
    assert parent.post("/api/passes", json={"child_id": child["id"]}).status_code == 201


def test_steps_cannot_be_skipped_or_repeated(staff, admin, aunt, child, code):
    pickup = scan(staff, code).json()
    assert step(staff, pickup, "release").status_code == 409
    assert step(staff, pickup, "reject").json()["status"] == "rejected"
    assert kinds(admin) == ["rejected"]
    for name in ("confirm", "release", "cancel", "reject"):
        assert step(staff, pickup, name).status_code == 409
    again = aunt.post("/api/passes", json={"child_id": child["id"]}).json()["code"]
    second = scan(staff, again).json()
    step(staff, second, "confirm")
    assert step(staff, second, "cancel").json()["status"] == "cancelled"


def test_dead_phone_replaces_the_pass_but_not_the_permission(staff, aunt, parent, child):
    details = {"child_id": child["id"], "adult_id": aunt.person_id}
    assert staff.post("/api/gate/without-pass", json=details).status_code == 422
    details["reason"] = "Phone is dead. ID checked."
    parent.post(f"/api/authorisations/{aunt.authorisation_id}/cancel")
    refused = staff.post("/api/gate/without-pass", json=details)
    assert refused.json()["reason"] == "no_permission"
    details["adult_id"] = parent.person_id
    started = staff.post("/api/gate/without-pass", json=details).json()
    assert started["without_pass_reason"] == "Phone is dead. ID checked."


def test_yesterdays_pickup_cannot_be_released_today(staff, code, db):
    pickup = scan(staff, code).json()
    step(staff, pickup, "confirm")
    db.execute(update(Pickup).values(pickup_date=Pickup.pickup_date - 1))
    db.commit()
    assert step(staff, pickup, "release").json()["reason"] == "no_permission"


def test_losing_the_guardian_role_stops_the_pickup(staff, aunt, code, db):
    db.execute(update(Membership).where(Membership.user_id == aunt.person_id).values(role="staff"))
    db.commit()
    assert scan(staff, code).json()["reason"] == "no_permission"


def test_history_cannot_be_edited_and_shows_forgery(admin, staff, code, db):
    scan(staff, code)
    with pytest.raises(DBAPIError, match="cannot be changed"):
        db.execute(text("UPDATE history_events SET action = 'released'"))
    db.rollback()
    healthy = admin.get("/api/history/check").json()
    assert healthy["intact"] and healthy["events"] == 2
    # Someone with full control of the database switches the protection off.
    db.execute(text("ALTER TABLE history_events DISABLE TRIGGER keep_history"))
    db.execute(text("UPDATE history_events SET actor_id = actor_id + 1 WHERE number = 1"))
    db.execute(text("ALTER TABLE history_events ENABLE TRIGGER keep_history"))
    db.commit()
    damaged = admin.get("/api/history/check").json()
    assert damaged["intact"] is False and damaged["first_problem"] == 1


def test_history_never_contains_names(admin, staff, code):
    scan(staff, code)
    history = admin.get("/api/history").text
    assert "Amina" not in history and "Mary" not in history


def test_parents_are_told_when_a_child_is_still_waiting(parent, staff, admin, child, code):
    late = f"/api/gate/children/{child['id']}/late"
    assert staff.post(late).json() == {"parents_told": 1}
    assert kinds(parent) == ["late"]
    assert staff.post(late).status_code == 409  # one message, not many
    assert admin.get("/api/history").json()[0]["action"] == "late"
    pickup = scan(staff, code).json()
    step(staff, pickup, "confirm")
    step(staff, pickup, "release")
    assert "gone home" in staff.post(late).json()["detail"]


def test_another_school_cannot_send_a_late_notice(log_in, child, db):
    other = School(name="Another School")
    db.add(other)
    db.commit()
    stranger = log_in("staff", other)
    assert stranger.post(f"/api/gate/children/{child['id']}/late").status_code == 404
