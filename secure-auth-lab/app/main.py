"""Secure Authentication Lab - educational local auth service (NOT for production)."""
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
