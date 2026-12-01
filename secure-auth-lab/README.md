# Secure Authentication Lab (FastAPI) - educational, local only

## Setup & run
```bash
cd secure-auth-lab
python3 -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest -v                                      # run tests
uvicorn app.main:create_app --factory --port 8000        # run server
```
Env (optional): `AUTH_DB_PATH`, `AUTH_SESSION_TTL` (sec, default 900), `AUTH_BCRYPT_ROUNDS` (default 12), `AUTH_COOKIE_SECURE` (default false).

Try it: `curl -c j -X POST localhost:8000/register -H 'content-type: application/json' -d '{"username":"alice_01","password":"CorrectHorse-9"}'`
then `curl -c j -b j -X POST localhost:8000/login ...` and `curl -b j localhost:8000/me`.

## Authentication Security Note
| Control | Mitigates | Lab caveat |
|---|---|---|
| bcrypt hashing (salted, cost 12) | Password theft from DB leaks | Tests use cost 4 for speed |
| Server-side validation (username regex, 8-64 char password, 72-byte bcrypt cap), error handler never echoes input | Injection/oversized input, data leakage | Parameterized SQL also blocks SQL injection |
| Random 256-bit session token; only its SHA-256 stored | Token guessing; stolen DB = no usable sessions | |
| Cookie `HttpOnly`, `SameSite=Lax` | XSS token theft; most CSRF | `Secure` is off by default so plain-HTTP localhost works; set `AUTH_COOKIE_SECURE=true` behind HTTPS |
| TTL expiry + server-side logout revocation | Stolen/stale session reuse | Fixed TTL, no refresh/rotation |
| Rate limit (5 fails/60s per IP+username, 20/IP) -> 429 + Retry-After | Brute force / credential stuffing | In-memory, per-process, resets on restart; behind a proxy use real client IP |
| Generic "Invalid credentials" + dummy hash check for unknown users | Username enumeration (message and timing) | Register returns generic 409 but duplicates are still inferable |
Not covered: HTTPS, CSRF tokens, MFA, account lockout alerts, password breach checks.

## Dashboard
Open http://127.0.0.1:8000/ after starting the server: Register, Login, Check session, Logout, live status codes, JSON, session countdown and rate-limit countdown.

## Windows PowerShell
```powershell
cd secure-auth-lab
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned   # only if Activate.ps1 is blocked
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -v
uvicorn app.main:create_app --factory --host 127.0.0.1 --port 8000
```
