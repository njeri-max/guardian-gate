from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta
from threading import Barrier

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete, select, update

from app.main import app
from app.models import FailedLogin, Invitation, LoginSession, Membership, User
from app.security import COOKIE

PASSWORD = "a-long-test-password"  # noqa: S105


@pytest.fixture
def visitor():
    return TestClient(app)


def test_knows_who_is_logged_in(admin):
    me = admin.get("/api/me").json()
    assert (me["school"], me["roles"]) == ("Test School", ["admin"])


def test_logging_out_ends_the_session_on_the_server(admin):
    cookie = admin.cookies[COOKIE]
    assert admin.post("/api/logout").status_code == 204
    copied = TestClient(app, cookies={COOKIE: cookie})
    assert copied.get("/api/me").status_code == 401


def test_cookie_is_hidden_from_scripts_and_not_stored(admin, visitor, db):
    email = db.scalar(select(User.email).where(User.id == admin.person_id))
    response = visitor.post("/api/login", json={"email": email.upper(), "password": PASSWORD})
    header = response.headers["set-cookie"]
    assert "HttpOnly" in header and "SameSite=lax" in header
    assert visitor.cookies[COOKIE] not in db.scalars(select(LoginSession.token_hash)).all()


def test_sessions_expire(admin, db):
    db.execute(update(LoginSession).values(expires_at=datetime.now(UTC) - timedelta(seconds=1)))
    db.commit()
    assert admin.get("/api/me").status_code == 401


def test_removing_a_role_takes_effect_at_once(admin, db):
    db.execute(delete(Membership).where(Membership.user_id == admin.person_id))
    db.commit()
    assert admin.get("/api/me").status_code == 401


def test_wrong_password_and_unknown_email_look_the_same(admin, visitor, db):
    email = db.scalar(select(User.email).where(User.id == admin.person_id))
    answers = [
        visitor.post("/api/login", json={"email": tried, "password": "wrong"})
        for tried in (email, "nobody@example.com")
    ]
    assert [answer.status_code for answer in answers] == [401, 401]
    assert answers[0].json() == answers[1].json()


def test_too_many_wrong_passwords_locks_the_email_for_a_while(admin, visitor, db):
    email = db.scalar(select(User.email).where(User.id == admin.person_id))
    for _ in range(5):
        visitor.post("/api/login", json={"email": email, "password": "wrong"})
    right = {"email": email, "password": PASSWORD}
    assert visitor.post("/api/login", json=right).status_code == 429
    db.execute(update(FailedLogin).values(at=datetime.now(UTC) - timedelta(minutes=16)))
    db.commit()
    assert visitor.post("/api/login", json=right).status_code == 204


def test_other_websites_cannot_send_changes(admin):
    evil = {"origin": "https://evil.example"}
    assert admin.post("/api/classrooms", json={"name": "X"}, headers=evil).status_code == 403
    own = {"origin": "http://testserver"}
    assert admin.post("/api/classrooms", json={"name": "X"}, headers=own).status_code == 201


# The whole permission table in one place: who may use each endpoint.
RULES = [
    ("GET", "/api/me", {"admin", "staff", "parent", "guardian"}),
    ("GET", "/api/children", {"admin", "staff", "parent", "guardian"}),
    ("GET", "/api/children/999", {"admin", "staff", "parent", "guardian"}),
    ("GET", "/api/authorisations", {"admin", "staff", "parent", "guardian"}),
    ("GET", "/api/classrooms", {"admin", "staff"}),
    ("POST", "/api/classrooms", {"admin"}),
    ("POST", "/api/classrooms/999/screen", {"admin"}),
    ("POST", "/api/children", {"admin"}),
    ("POST", "/api/people", {"admin"}),
    ("GET", "/api/children/999/guardians", {"admin", "parent"}),
    ("POST", "/api/children/999/guardians", {"admin", "parent"}),
    ("POST", "/api/authorisations", {"admin", "parent"}),
    ("POST", "/api/authorisations/999/cancel", {"admin", "parent"}),
    ("POST", "/api/passes", {"parent", "guardian"}),
    ("POST", "/api/owl", {"parent"}),
    ("POST", "/api/gate/children/999/late", {"admin", "staff"}),
    ("GET", "/api/gate/children", {"admin", "staff"}),
    ("POST", "/api/gate/scan", {"admin", "staff"}),
    ("POST", "/api/gate/without-pass", {"admin", "staff"}),
    ("GET", "/api/pickups", {"admin", "staff"}),
    ("POST", "/api/pickups/999/confirm", {"admin", "staff"}),
    ("POST", "/api/pickups/999/reject", {"admin", "staff"}),
    ("POST", "/api/pickups/999/release", {"admin", "staff"}),
    ("POST", "/api/pickups/999/cancel", {"admin", "staff"}),
    ("GET", "/api/blocks", {"admin"}),
    ("POST", "/api/blocks", {"admin"}),
    ("POST", "/api/blocks/999/lift", {"admin"}),
    ("GET", "/api/history", {"admin"}),
    ("GET", "/api/history/check", {"admin"}),
    ("GET", "/api/notifications", {"admin", "staff", "parent", "guardian"}),
    ("POST", "/api/notifications/read", {"admin", "staff", "parent", "guardian"}),
]
OPEN = {
    ("GET", "/api/"),
    ("POST", "/api/login"),
    ("POST", "/api/logout"),
    ("POST", "/api/invitations/accept"),
    ("POST", "/api/screen/open"),
    ("GET", "/api/screen/live"),
    ("GET", "/api/demo"),
    ("POST", "/api/demo"),
    ("POST", "/api/demo/enter"),
}


@pytest.mark.parametrize("role", ["admin", "staff", "parent", "guardian"])
def test_each_role_can_only_do_its_job(log_in, school, role):
    browser = log_in(role, school)
    for method, path, allowed in RULES:
        refused = browser.request(method, path, json={}).status_code == 403
        assert refused == (role not in allowed), (role, method, path)


def test_strangers_are_refused_everywhere(visitor, school):
    for method, path, _ in RULES:
        assert visitor.request(method, path, json={}).status_code == 401, (method, path)


def test_no_endpoint_is_missing_from_the_permission_table():
    documented = {
        (method.upper(), path)
        for path, methods in app.openapi()["paths"].items()
        if path.startswith("/api/")
        for method in methods
    }
    ids = {
        "classrooms": "classroom",
        "authorisations": "authorisation",
        "pickups": "pickup",
        "blocks": "block",
    }

    def template(path):
        for word, name in ids.items():
            path = path.replace(f"{word}/999", f"{word}/{{{name}_id}}")
        return path.replace("999", "{child_id}")

    named = {(method, template(path)) for method, path, _ in RULES}
    assert documented == named | OPEN


def test_invitation_sets_a_password_once(admin, visitor):
    code = admin.post("/api/people", json={"name": "Mr Ali", "role": "staff"}).json()["invitation"]
    details = {"invitation": code, "email": "ali@example.com", "password": PASSWORD}
    short = visitor.post("/api/invitations/accept", json=details | {"password": "short"})
    assert short.status_code == 422
    assert visitor.post("/api/invitations/accept", json=details).status_code == 204
    assert visitor.post("/api/invitations/accept", json=details).status_code == 404
    login = {"email": "ali@example.com", "password": PASSWORD}
    assert visitor.post("/api/login", json=login).status_code == 204
    assert visitor.get("/api/me").json()["roles"] == ["staff"]


def test_invitation_race_has_one_winner(admin):
    code = admin.post("/api/people", json={"name": "Mr Ali", "role": "staff"}).json()["invitation"]
    together = Barrier(4)

    def accept(number):
        together.wait(timeout=10)
        details = {"invitation": code, "email": f"{number}@example.com", "password": PASSWORD}
        return TestClient(app).post("/api/invitations/accept", json=details).status_code

    with ThreadPoolExecutor(4) as pool:
        assert sorted(pool.map(accept, range(4))) == [204, 404, 404, 404]


def test_expired_invitation_and_taken_email(admin, visitor, db):
    first, second = (
        admin.post("/api/people", json={"name": name, "role": "staff"}).json()["invitation"]
        for name in ("One", "Two")
    )
    details = {"email": "same@example.com", "password": PASSWORD}
    accept = "/api/invitations/accept"
    assert visitor.post(accept, json=details | {"invitation": first}).status_code == 204
    assert visitor.post(accept, json=details | {"invitation": second}).status_code == 409
    db.execute(update(Invitation).values(expires_at=datetime.now(UTC)))
    db.commit()
    again = details | {"invitation": second, "email": "two@example.com"}
    assert visitor.post(accept, json=again).status_code == 404


@pytest.mark.parametrize(
    "person",
    [{"role": "guardian"}, {"role": "parent"}, {"role": "staff", "child_ids": [1]}],
)
def test_people_need_sensible_roles(admin, person):
    assert admin.post("/api/people", json={"name": "X"} | person).status_code == 422
