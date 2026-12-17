from app.models import User

from .conftest import login, make_user


def register(client, username="alice", email="alice@example.com", password="password123", confirm=None):
    return client.post("/register", data={"username": username, "name": "Alice Smith", "city": "Hamburg", "email": email,
                                          "password": password, "confirm": confirm or password}, follow_redirects=True)


def test_register_hashes_password_and_logs_in(client):
    resp = register(client)
    assert b"Welcome to SkillLoop, Alice Smith" in resp.data
    user = User.query.filter_by(username="alice").one()
    assert user.password_hash != "password123" and user.check_password("password123")
    assert client.get("/dashboard").status_code == 200


def test_register_rejects_duplicates_and_bad_input(client):
    make_user("alice")
    assert b"already exists" in register(client, username="alice2", email="ALICE@example.com").data
    assert b"That username is taken" in register(client, username="Alice", email="new@example.com").data
    assert b"Passwords must match" in register(client, username="bob", email="bob@example.com", confirm="different1").data
    assert User.query.count() == 1


def test_login_and_logout(client):
    make_user("alice")
    assert b"Invalid email or password" in client.post(
        "/login", data={"email": "alice@example.com", "password": "wrong-pass"}, follow_redirects=True).data
    assert b"Logged in" in login(client, "alice").data
    assert b"Logged out" in client.post("/logout", follow_redirects=True).data
    assert client.get("/dashboard").status_code == 302


def test_dashboard_requires_login(client):
    resp = client.get("/dashboard")
    assert resp.status_code == 302 and "/login" in resp.headers["Location"]


def test_login_ignores_external_next(client):
    make_user("alice")
    resp = client.post("/login?next=//evil.example.com",
                       data={"email": "alice@example.com", "password": "password123"})
    assert resp.headers["Location"].endswith("/dashboard")
