"""Save as run_lab.py and run: python run_lab.py"""
import os
import pathlib
import subprocess
import sys
import threading
import time
import webbrowser

FILES = {}

FILES['.gitignore'] = r'''.venv/
__pycache__/
*.db
.pytest_cache/
'''

FILES['app/__init__.py'] = r''''''

FILES['app/dashboard.py'] = r'''"""Built-in single-page dashboard served at GET / (no build tools needed)."""

DASHBOARD_HTML = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,">
<title>Secure Authentication Lab</title>
<style>
:root{--bg:#0b1020;--panel:#121a30;--line:#22305a;--txt:#d7e0ff;--mut:#7f8db8;--ok:#2ecc8f;--warn:#f5b942;--bad:#ff5d6c;--acc:#5b8cff}
*{box-sizing:border-box}
body{margin:0;min-height:100vh;color:var(--txt);font:14px/1.5 system-ui,"Segoe UI",sans-serif;background:radial-gradient(1200px 600px at 10% -10%,#17224a,var(--bg))}
.wrap{max-width:1000px;margin:0 auto;padding:24px 16px 48px}
header{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
h1{font-size:22px;margin:0}
.tag{font-size:12px;color:var(--mut);border:1px solid var(--line);padding:2px 10px;border-radius:99px}
.pills{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:12px;margin:18px 0}
.pill,.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.pill label{display:block;font-size:11px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut)}
.pill b{font-size:14px}
main{display:grid;grid-template-columns:1fr 1.3fr;gap:16px;margin-bottom:16px}
@media(max-width:760px){main{grid-template-columns:1fr}}
h2{font-size:13px;letter-spacing:.08em;text-transform:uppercase;color:var(--mut);margin:0 0 12px}
.card label{display:block;font-size:12px;color:var(--mut);margin:10px 0 4px}
input{width:100%;padding:9px 11px;border-radius:8px;border:1px solid var(--line);background:#0c1327;color:var(--txt);font:inherit}
input:focus{outline:2px solid var(--acc);border-color:transparent}
.btns{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:14px}
button{padding:9px 12px;border:1px solid var(--line);border-radius:8px;background:#1a2547;color:var(--txt);font:inherit;cursor:pointer}
button:hover{background:#243266}
button.primary{background:var(--acc);border-color:var(--acc);color:#fff}
.hint{color:var(--mut);font-size:12px;margin:12px 0 0}
.rline{display:flex;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:8px}
.badge{min-width:52px;text-align:center;padding:2px 10px;border-radius:6px;font-weight:700;background:#1a2547;color:var(--mut)}
.badge.ok,.ok{color:var(--ok)}.badge.warn,.warn{color:var(--warn)}.badge.bad,.bad{color:var(--bad)}.mut{color:var(--mut)}
.badge.ok{background:#11382c}.badge.warn{background:#3d3015}.badge.bad{background:#401a20}
code,pre{font-family:ui-monospace,Consolas,monospace}
pre{margin:0;padding:12px;background:#0c1327;border:1px solid var(--line);border-radius:8px;min-height:120px;max-height:260px;overflow:auto;white-space:pre-wrap;word-break:break-word}
ul{list-style:none;margin:0;padding:0;max-height:180px;overflow:auto;font-family:ui-monospace,Consolas,monospace;font-size:12px}
li{padding:3px 0;border-bottom:1px solid #1a2547}
li .t{color:var(--mut);margin-right:8px}li .s{font-weight:700;margin-right:8px}
</style></head>
<body><div class="wrap">
<header><h1>&#128274; Secure Authentication Lab</h1><span class="tag">local lab &middot; not for production</span></header>

<section class="pills">
 <div class="pill"><label>Session</label><b id="pSession" class="mut">No session</b></div>
 <div class="pill"><label>Rate limit</label><b id="pRate" class="ok">Not limited</b></div>
 <div class="pill"><label>Cookies visible to JavaScript</label><b id="pCookie">...</b></div>
</section>

<main>
 <section class="card"><h2>Credentials</h2>
  <label for="u">Username</label><input id="u" value="alice_01" autocomplete="off">
  <label for="p">Password</label><input id="p" type="password" value="CorrectHorse-9" autocomplete="off">
  <div class="btns">
   <button id="bReg">Register</button>
   <button id="bLogin" class="primary">Login</button>
   <button id="bMe">Check session (/me)</button>
   <button id="bOut">Logout</button>
  </div>
  <p class="hint">Test-only demo credentials. Try 6 wrong-password logins to trigger the 429 rate limit and watch the countdown.</p>
 </section>
 <section class="card"><h2>Response</h2>
  <div class="rline"><span id="badge" class="badge">&mdash;</span><code id="req">no request yet</code><span id="ms" class="mut"></span></div>
  <pre id="out">{}</pre>
 </section>
</main>

<section class="card"><h2>Request log</h2><ul id="log"></ul></section>
</div>
<script>
const $ = id => document.getElementById(id);
let sessionEnd = null, blockedUntil = 0;

const cls = s => (s >= 200 && s < 300) ? 'ok' : (s === 429 || s === 0 || s >= 500) ? 'bad' : 'warn';

function render(method, path, status, data, ms) {
  const b = $('badge');
  b.textContent = status || 'ERR';
  b.className = 'badge ' + cls(status);
  $('req').textContent = method + ' ' + path;
  $('ms').textContent = ms + ' ms';
  $('out').textContent = typeof data === 'string' ? data : JSON.stringify(data, null, 2);
  const li = document.createElement('li');
  const t = document.createElement('span'); t.className = 't'; t.textContent = new Date().toLocaleTimeString();
  const s = document.createElement('span'); s.className = 's ' + cls(status); s.textContent = status || 'ERR';
  li.append(t, s, document.createTextNode(method + ' ' + path));
  $('log').prepend(li);
  while ($('log').children.length > 50) $('log').lastChild.remove();
}

async function call(method, path, body) {
  const t0 = performance.now();
  let status = 0, data, headers = null;
  try {
    const r = await fetch(path, {
      method, credentials: 'same-origin',
      headers: body ? {'Content-Type': 'application/json'} : {},
      body: body ? JSON.stringify(body) : undefined
    });
    status = r.status; headers = r.headers;
    const text = await r.text();
    try { data = JSON.parse(text); } catch (e) { data = text; }
  } catch (e) { data = {error: String(e)}; }
  if (status === 429 && headers) {
    blockedUntil = Date.now() + parseInt(headers.get('Retry-After') || '0', 10) * 1000;
  }
  if (path === '/login' && status === 200 && data && data.expires_in) sessionEnd = Date.now() + data.expires_in * 1000;
  if ((path === '/me' && status === 401) || (path === '/logout' && status === 200)) sessionEnd = null;
  render(method, path, status, data, Math.round(performance.now() - t0));
  tick();
}

function tick() {
  const now = Date.now(), s = $('pSession'), r = $('pRate');
  if (sessionEnd && now < sessionEnd) {
    s.textContent = 'Active \u00b7 expires in ' + Math.ceil((sessionEnd - now) / 1000) + 's (estimate)'; s.className = 'ok';
  } else if (sessionEnd) {
    s.textContent = 'TTL reached \u00b7 press Check session'; s.className = 'warn';
  } else { s.textContent = 'No session'; s.className = 'mut'; }
  const left = Math.ceil((blockedUntil - now) / 1000);
  if (left > 0) { r.textContent = 'Blocked \u00b7 retry in ' + left + 's'; r.className = 'bad'; }
  else { r.textContent = 'Not limited'; r.className = 'ok'; }
  $('pCookie').textContent = document.cookie || 'none (HttpOnly is working)';
}

const creds = () => ({username: $('u').value, password: $('p').value});
$('bReg').addEventListener('click', () => call('POST', '/register', creds()));
$('bLogin').addEventListener('click', () => call('POST', '/login', creds()));
$('bMe').addEventListener('click', () => call('GET', '/me'));
$('bOut').addEventListener('click', () => call('POST', '/logout'));
setInterval(tick, 250); tick();
</script></body></html>
"""
'''

FILES['app/main.py'] = r'''"""Secure Authentication Lab - educational local auth service (NOT for production)."""
import hashlib
import math
import os
import re
import secrets
import sqlite3
import threading
import time
from collections import defaultdict, deque

import bcrypt
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, field_validator

from app.dashboard import DASHBOARD_HTML

COOKIE_NAME = "session"
USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,32}$")


class RegisterIn(BaseModel):
    username: str
    password: str

    @field_validator("username")
    @classmethod
    def check_username(cls, v: str) -> str:
        v = v.strip()
        if not USERNAME_RE.fullmatch(v):
            raise ValueError("Username must be 3-32 characters: letters, digits, underscore")
        return v

    @field_validator("password")
    @classmethod
    def check_password(cls, v: str) -> str:
        if not 8 <= len(v) <= 64:
            raise ValueError("Password must be 8-64 characters")
        if len(v.encode("utf-8")) > 72:
            raise ValueError("Password is too long")
        return v


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class RateLimiter:
    """Sliding-window limiter counting FAILED attempts per key."""

    def __init__(self, max_attempts, window, clock):
        self.max, self.window, self.clock = max_attempts, window, clock
        self.hits = defaultdict(deque)
        self.lock = threading.Lock()

    def retry_after(self, key):
        with self.lock:
            q, now = self.hits[key], self.clock()
            while q and now - q[0] >= self.window:
                q.popleft()
            if len(q) >= self.max:
                return max(1, math.ceil(self.window - (now - q[0])))
            return 0

    def fail(self, key):
        with self.lock:
            self.hits[key].append(self.clock())

    def reset(self, key):
        with self.lock:
            self.hits.pop(key, None)


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_app(db_path=None, session_ttl=None, bcrypt_rounds=None,
               max_attempts=5, window=60, cookie_secure=None) -> FastAPI:
    db_path = db_path or os.environ.get("AUTH_DB_PATH", "auth_lab.db")
    session_ttl = session_ttl or int(os.environ.get("AUTH_SESSION_TTL", "900"))
    rounds = bcrypt_rounds or int(os.environ.get("AUTH_BCRYPT_ROUNDS", "12"))
    if cookie_secure is None:
        cookie_secure = os.environ.get("AUTH_COOKIE_SECURE", "false").lower() == "true"

    app = FastAPI(title="Secure Authentication Lab")
    app.state.clock = time.time
    clock = lambda: app.state.clock()  # noqa: E731

    db = sqlite3.connect(db_path, check_same_thread=False)
    db_lock = threading.Lock()
    with db_lock:
        db.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY, "
                   "username TEXT UNIQUE COLLATE NOCASE NOT NULL, password_hash TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS sessions (token_hash TEXT PRIMARY KEY, "
                   "user_id INTEGER NOT NULL, expires_at REAL NOT NULL)")
        db.commit()

    per_account = RateLimiter(max_attempts, window, clock)
    per_ip = RateLimiter(max_attempts * 4, window, clock)
    dummy_hash = bcrypt.hashpw(b"dummy-password", bcrypt.gensalt(rounds=rounds))

    def err(status, msg, headers=None):
        return JSONResponse({"detail": msg}, status_code=status, headers=headers)

    @app.exception_handler(RequestValidationError)
    async def on_invalid(_request, exc):
        errors = [{"field": str(e["loc"][-1]), "message": e["msg"].replace("Value error, ", "")}
                  for e in exc.errors()]
        return JSONResponse({"detail": "Invalid input", "errors": errors}, status_code=400)

    def current_user(request: Request):
        token = request.cookies.get(COOKIE_NAME)
        if not token or len(token) > 200:
            return None
        with db_lock:
            db.execute("DELETE FROM sessions WHERE expires_at <= ?", (clock(),))
            row = db.execute(
                "SELECT u.username FROM sessions s JOIN users u ON u.id = s.user_id "
                "WHERE s.token_hash = ?", (_hash_token(token),)).fetchone()
            db.commit()
        return row[0] if row else None

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def dashboard():
        csp = ("default-src 'none'; connect-src 'self'; style-src 'unsafe-inline'; "
               "script-src 'unsafe-inline'; frame-ancestors 'none'")
        return HTMLResponse(DASHBOARD_HTML, headers={
            "Content-Security-Policy": csp, "X-Content-Type-Options": "nosniff"})

    @app.post("/register", status_code=201)
    def register(body: RegisterIn):
        pw_hash = bcrypt.hashpw(body.password.encode(), bcrypt.gensalt(rounds=rounds)).decode()
        try:
            with db_lock:
                db.execute("INSERT INTO users (username, password_hash) VALUES (?, ?)",
                           (body.username, pw_hash))
                db.commit()
        except sqlite3.IntegrityError:
            return err(409, "Registration failed")
        return {"message": "Registered"}

    @app.post("/login")
    def login(body: LoginIn, request: Request, response: Response):
        ip = request.client.host if request.client else "unknown"
        acct_key, ip_key = f"{ip}|{body.username.lower()}", ip
        wait = max(per_account.retry_after(acct_key), per_ip.retry_after(ip_key))
        if wait:
            return err(429, "Too many attempts. Try again later.", {"Retry-After": str(wait)})

        with db_lock:
            row = db.execute("SELECT id, password_hash FROM users WHERE username = ?",
                             (body.username,)).fetchone()
        stored = row[1].encode() if row else dummy_hash
        try:
            ok = bcrypt.checkpw(body.password.encode()[:72], stored) and row is not None
        except ValueError:
            ok = False
        if not ok:
            per_account.fail(acct_key)
            per_ip.fail(ip_key)
            return err(401, "Invalid credentials")

        per_account.reset(acct_key)
        token = secrets.token_urlsafe(32)
        with db_lock:
            db.execute("INSERT INTO sessions VALUES (?, ?, ?)",
                       (_hash_token(token), row[0], clock() + session_ttl))
            db.commit()
        response.set_cookie(COOKIE_NAME, token, max_age=session_ttl, httponly=True,
                            samesite="lax", secure=cookie_secure, path="/")
        return {"message": "Logged in", "expires_in": session_ttl}

    @app.get("/me")
    def me(request: Request):
        user = current_user(request)
        if user is None:
            return err(401, "Not authenticated")
        return {"username": user}

    @app.post("/logout")
    def logout(request: Request, response: Response):
        token = request.cookies.get(COOKIE_NAME)
        if token:
            with db_lock:
                db.execute("DELETE FROM sessions WHERE token_hash = ?", (_hash_token(token),))
                db.commit()
        response.delete_cookie(COOKIE_NAME, path="/", httponly=True, samesite="lax")
        return {"message": "Logged out"}

    return app
'''

FILES['pytest.ini'] = r'''[pytest]
pythonpath = .
testpaths = tests
'''

FILES['requirements.txt'] = r'''fastapi>=0.110
uvicorn>=0.29
bcrypt>=4.1
pytest>=8.0
httpx>=0.27
'''

FILES['tests/__init__.py'] = r''''''

FILES['tests/test_auth.py'] = r'''import pytest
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
'''

if __name__ == "__main__":
    root = pathlib.Path("secure-auth-lab").resolve()
    for name, text in FILES.items():
        p = root / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")

    os.chdir(root)
    sys.path.insert(0, str(root))

    print("1/3 Installing required packages...")
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", "-r", "requirements.txt"])

    print("2/3 Running automated security tests...")
    subprocess.check_call([sys.executable, "-m", "pytest", "-v"])

    print("3/3 Starting Secure Authentication Lab at http://127.0.0.1:8000 ...")
    threading.Timer(1.5, lambda: webbrowser.open("http://127.0.0.1:8000")).start()

    import uvicorn
    uvicorn.run("app.main:create_app", factory=True, host="127.0.0.1", port=8000)