# FAQ: Navigation POC

Short answers to common technical questions about the POC, each pointing to the relevant code. For full explanations, see [COMPLETE_PROJECT_WALKTHROUGH.md](COMPLETE_PROJECT_WALKTHROUGH.md).

## Contents
1. [Purpose and scope](#1-purpose-and-scope)
2. [Architecture](#2-architecture)
3. [FastAPI and Python](#3-fastapi-and-python)
4. [Database](#4-database)
5. [The four navigation methods](#5-the-four-navigation-methods)
6. [Cookies and sessions](#6-cookies-and-sessions)
7. [Security](#7-security)
8. [Running and operations](#8-running-and-operations)

---

## 1. Purpose and scope

**What does the POC demonstrate?**
The same three-step flow (register → choose a newsletter preference → review) implemented four times. Each version carries the record id between pages differently: in the URL query string, in `sessionStorage`, in `localStorage`, or through a cookie that refers to a server-side session.

**What is deliberately out of scope?**
Authentication and authorization, CSRF tokens, automated tests, migrations, and any endpoint that lists or deletes registrations.

**Why does a page need to "carry" the id at all?**
When the browser loads a new page, the previous page's JavaScript variables are gone. The id created in Step 1 must therefore be kept somewhere that survives navigation.

## 2. Architecture

**What are the backend layers?**
`routers/` (HTTP: method + path → function), `schemas.py` (input validation and response shape), `services.py` (business rules, step guards, all database work), `models.py` (table definitions), `database.py` (engine, DB sessions), and `main.py` (wiring).

**How does this map to MVC?**
Model = `models.py` + `services.py`. View = `schemas.py` (the JSON shape) and the HTML pages. Controller = `routers/*.py`. `main.py` is the composition root.

**Why are the routers so thin?**
Each route function only calls one service. Rules live in `services.py`, so they're written once and shared by both routers (`get_review` serves Methods 1–3 and Method 4).

**Why are schemas separate from models?**
A model describes a table row (including the database-generated `id` and `created_at`). A schema describes one message: `RecordCreate` has no `id`, so clients can't set it, and `RecordOut` defines exactly which fields leave the server.

**Why do services raise `RecordNotFound` instead of an HTTP error?**
Services don't depend on HTTP. `main.py` maps the exceptions once: `RecordNotFound` → 404, `StepNotAllowed` → 409, `SessionNotFound` → 401.

**Is the frontend the "View"?**
At the system level, yes. Within the frontend, Methods 1–3 pages also hold state (the id) and decide navigation. Method 4 pages hold no state and rely on the server, which is always the source of truth.

**How are the pages served?**
By the same Uvicorn process, through `app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True))` in `main.py`. The mount is registered last, because a mount at `/` matches every path.

## 3. FastAPI and Python

**What does Uvicorn do that FastAPI doesn't?**
Uvicorn is the server process: it listens on the port and passes each request to the FastAPI application (`backend.main:app`).

**How does FastAPI know where each parameter comes from?**
A name in the path template (`/{record_id}`) is a path parameter. A Pydantic model (`data: RecordCreate`) is the JSON body. `Depends(...)` is a dependency, and `Cookie(...)` reads a cookie.

**What is `Depends(get_db)`?**
Dependency injection. FastAPI calls `get_db()`, passes the database session to the route, and runs its `finally: db.close()` after the response.

**Where is input validated?**
In `schemas.py` (Pydantic), before the route function runs. Invalid input returns 422 with a list of errors.

**Why is the virtual environment not in Git?**
It's large and machine-specific. `requirements.txt` lists the exact versions, and `pip install -r requirements.txt` recreates the environment.

## 4. Database

**What does `create_engine` do?**
It creates the Engine: the dialect (`postgresql`), the driver (`psycopg`), the address, and a connection pool that reuses connections. It's created once (`database.py`) and connects lazily, on first use.

**What is `class Base(DeclarativeBase): pass`?**
The parent class of all models. Defining a model subclass registers its table in `Base.metadata`, which `create_all` uses. This is why `main.py` imports `models` even though it never uses the name.

**How are the tables created?**
`Base.metadata.create_all(bind=engine)` at start-up creates missing tables. It never alters existing ones; there are no migrations.

**When is data saved?**
At `db.commit()` in `create_record`, `set_preference`, `create_session` and `delete_session` (all in `services.py`).

**Who generates the record id?**
PostgreSQL, for the integer primary key. `db.refresh(record)` reads it back after the commit.

**Why is `preference` nullable?**
Step 1 creates the row before a preference exists. The `NULL` is what the Step 3 rule (`get_review`) checks.

**Why are there two tables?**
`nav_records` holds the registration (permanent business data). `nav_sessions` holds temporary login state (token → record, 30-minute expiry). One record can have several sessions, and a session can be deleted without touching the record.

**Is there a stored procedure?**
`backend/sql/procedures.sql` defines `nav_delete_expired_sessions()`, which deletes expired sessions. No Python code calls it; it's run manually with `CALL nav_delete_expired_sessions();`.

**How can I see the SQL?**
`create_engine(..., echo=True)` prints every statement in the Uvicorn log.

## 5. The four navigation methods

**How does each method carry the id?**

| Method | Write | Read |
|---|---|---|
| Query parameter | `location.assign(\`step2.html?id=${record.id}\`)` | `new URLSearchParams(location.search).get("id")` |
| sessionStorage | `sessionStorage.setItem("recordId", record.id)` | `sessionStorage.getItem("recordId")` |
| localStorage | `localStorage.setItem("recordId", record.id)` | `localStorage.getItem("recordId")` |
| Cookie + session | the server sets the `nav_session` cookie | the server reads it in `current_session()` |

**Do the API calls change between Methods 1, 2 and 3?**
No. All three call `/api/records/{record_id}/...`; only where the page keeps the id differs.

**Can the id be seen in the frontend for Methods 2 and 3?**
Yes: in the debug panel, in DevTools → Application → Storage, in the Console (`getItem("recordId")`), and in every API URL in DevTools → Network. Only the address bar is clean.

**Which methods survive a browser restart?**
Method 1 (the id is in the URL), Method 3 (localStorage persists) and Method 4 (the cookie has `Max-Age=1800`, so within 30 minutes). Method 2 doesn't.

**Which methods conflict when two flows run in two tabs?**
Methods 3 and 4: there's one shared localStorage value, or one cookie per browser, per site.

**Why do guards use `location.replace`?**
It replaces the current history entry, so the Back button doesn't return to the refused page.

**What is the `pageshow` handler in the cookie-session pages for?**
Browsers can restore a page from the back/forward cache without running its scripts. The handler reloads such pages, so the guard asks the server again. This prevents personal data from reappearing after logout.

## 6. Cookies and sessions

**What does `response.set_cookie(...)` in `start_flow` send?**
A `Set-Cookie` header: `nav_session=<token>` with `HttpOnly`, `SameSite=lax` and `Max-Age=1800` (`secure=False` for local HTTP).

**Why a random token instead of the record id?**
Ids are sequential and guessable. `secrets.token_urlsafe(32)` isn't, and only the `nav_sessions` table links the token to a record.

**How does the server find the record in Method 4?**
Cookie → `current_session()` → `services.get_valid_session()` (`db.get(NavSession, token)`, expiry check) → `user_session.record_id` → `services.get_record()`.

**What does `HttpOnly` do?**
JavaScript can't read the cookie (`document.cookie` returns `""`), so an injected script can't steal the token.

**What's the difference between cookie `Max-Age` and `expires_at`?**
`Max-Age` is the browser's timer, which the user controls. `expires_at` is the server's rule, checked on every request, and it's the authoritative one.

**What happens if the cookie expires while the user is on Step 2 and clicks Next?**
The PATCH is sent without a cookie, so `get_valid_session` raises `SessionNotFound` → 401. The preference isn't saved, and the page shows "No valid session. Please start again."

**Does logout delete the registration?**
No. `delete_session` removes only the `nav_sessions` row, and `delete_cookie` expires the cookie. The record and its preference remain.

**What if a session is never deleted?**
It stops working after `expires_at` (401), but the row stays in the table until logout (for that browser) or `nav_delete_expired_sessions()`.

**What are the different meanings of "session" in this project?**
`sessionStorage` (browser, per tab), the user session (`nav_sessions` row + cookie), the database session (`db` from `get_db`, one per request), and "session cookie" (a cookie without `Max-Age`; `nav_session` is not one).

## 7. Security

**Is hiding the id (Methods 2 and 3) a security measure?**
No. The value can be read and edited in DevTools, and `/api/records/{id}` accepts any id from anyone. This is IDOR.

**What actually protects data?**
Server-side checks: authentication (who is asking) and authorization (may they access this object). Method 4 approximates this by taking the record from the user's own session, so tampering returns 401.

**Why are there client-side guards if the server enforces the rules?**
For user experience: no pointless requests, and friendly redirects. They can be bypassed; the server guards can't.

**How is CSRF mitigated?**
`SameSite=lax` on the session cookie, state changes only via POST/PATCH, and JSON request bodies. There are no CSRF tokens.

**Why is there no CORS configuration?**
Pages and API share one origin (`http://127.0.0.1:8000`). CORS would only be needed if the frontend were served from a different origin.

**What's the difference between origin and site?**
Origin = scheme + host + port; it governs storage and CORS. Site ignores the port; it's what SameSite uses. Cookies are scoped by host, so they also ignore the port.

**What would a production version need?**
HTTPS with `secure=True`, authentication and ownership checks on every route, CSRF tokens, hashed session tokens, scheduled session cleanup, `echo=False`, and a single transaction for "create record + session".

## 8. Running and operations

**How is the app started?**
`uvicorn backend.main:app --reload --reload-dir backend` from the project folder (venv active), then open `http://127.0.0.1:8000/`.

**Why port 8000, and why `127.0.0.1` instead of `localhost`?**
8000 is Uvicorn's default. `localhost` and `127.0.0.1` are different origins, so storage and cookies wouldn't be shared between them.

**How would this run in production?**
On HTTPS (port 443), typically behind a reverse proxy that routes `/api` to the application and serves the static files from the same origin.

**What does the debug panel show?**
How the page was reached (`navigate`, `reload`, `back_forward`, or restored from the page cache), the URL, query string, both storages, cookies visible to JavaScript, and the history length. It's read-only.

**Are there automated tests?**
No. [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md) contains an 18-test manual plan, and COMMANDS_REFERENCE.md shows how pytest could be added.
