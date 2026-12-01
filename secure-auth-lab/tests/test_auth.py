import pytest
from fastapi.testclient import TestClient

from app.main import create_app

CREDS = {"username": "alice_01", "password": "CorrectHorse-9"}


@pytest.fixture
def clock():
    return [1_000_000.0]


@pytest.fixture
def client(clock):
    app = create_app(db_path=":memory:", session_ttl=60, bcrypt_rounds=4,
                     max_attempts=5, window=60)
    app.state.clock = lambda: clock[0]
    with TestClient(app) as c:
        yield c


def register_and_login(client):
    assert client.post("/register", json=CREDS).status_code == 201
    return client.post("/login", json=CREDS)


def test_register_login_protected_route(client):
    r = register_and_login(client)
    assert r.status_code == 200
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=lax" in cookie
    me = client.get("/me")
    assert me.status_code == 200 and me.json() == {"username": "alice_01"}


@pytest.mark.parametrize("body", [
    {}, {"username": "ab", "password": "CorrectHorse-9"},
    {"username": "bad name!", "password": "CorrectHorse-9"},
    {"username": "alice_01", "password": "short"},
    {"username": "alice_01", "password": "x" * 200},
])
def test_registration_input_validation(client, body):
    r = client.post("/register", json=body)
    assert r.status_code == 400 and r.json()["detail"] == "Invalid input"


def test_generic_login_errors(client):
    client.post("/register", json=CREDS)
    wrong_pw = client.post("/login", json={**CREDS, "password": "wrong-password"})
    no_user = client.post("/login", json={"username": "nobody_x", "password": "wrong-password"})
    assert wrong_pw.status_code == no_user.status_code == 401
    assert wrong_pw.json() == no_user.json() == {"detail": "Invalid credentials"}


def test_rate_limit_after_repeated_failures(client):
    client.post("/register", json=CREDS)
    for _ in range(5):
        assert client.post("/login", json={**CREDS, "password": "bad-guess-1"}).status_code == 401
    blocked = client.post("/login", json=CREDS)
    assert blocked.status_code == 429 and "retry-after" in blocked.headers


def test_rate_limit_window_recovers(client, clock):
    client.post("/register", json=CREDS)
    for _ in range(5):
        client.post("/login", json={**CREDS, "password": "bad-guess-1"})
    assert client.post("/login", json=CREDS).status_code == 429
    clock[0] += 61
    assert client.post("/login", json=CREDS).status_code == 200


def test_missing_and_invalid_session_rejected(client):
    assert client.get("/me").status_code == 401
    client.cookies.set("session", "garbage-token")
    assert client.get("/me").status_code == 401


def test_logout_revokes_session_server_side(client):
    register_and_login(client)
    token = client.cookies.get("session")
    assert client.post("/logout").status_code == 200
    assert client.get("/me").status_code == 401
    client.cookies.set("session", token)
    assert client.get("/me").status_code == 401


def test_expired_session_rejected(client, clock):
    register_and_login(client)
    assert client.get("/me").status_code == 200
    clock[0] += 61
    assert client.get("/me").status_code == 401


def test_dashboard_served_at_root(client):
    r = client.get("/")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert "Secure Authentication Lab" in r.text
    assert "default-src" in r.headers["content-security-policy"]
