# Complete Project Walkthrough: Navigation POC

A technical walkthrough of the Navigation POC: what it does, the technologies it uses, how it is implemented, and a block-by-block explanation of every source file.


## Contents

0. [How to use these documents](#0-how-to-use-these-documents)
1. [Project overview](#1-project-overview)
2. [Scope and implementation notes](#2-scope-and-implementation-notes)
3. [Prerequisites and technology overview](#3-prerequisites-and-technology-overview)
4. [The four meanings of "session"](#4-the-four-meanings-of-session)
5. [Implementation steps](#5-implementation-steps)
6. [Code walkthrough: backend](#6-code-walkthrough-backend)
7. [Code walkthrough: frontend](#7-code-walkthrough-frontend)
8. [How everything works together](#8-how-everything-works-together)

---

## 0. How to use these documents

| File | Read it when you want to… |
|---|---|
| **COMPLETE_PROJECT_WALKTHROUGH.md** (this file) | get a complete technical overview of the project |
| [FILE_BY_FILE_REFERENCE.md](FILE_BY_FILE_REFERENCE.md) | quickly look up a file, function, or dependency |
| [ARCHITECTURE_AND_NAVIGATION_FLOWS.md](ARCHITECTURE_AND_NAVIGATION_FLOWS.md) | understand the layers and the four navigation methods in depth, with diagrams |
| [CRUD_AND_DATABASE_EXECUTION.md](CRUD_AND_DATABASE_EXECUTION.md) | follow exactly what happens in PostgreSQL on create / read / update / delete |
| [COOKIES_SESSIONS_AND_SECURITY.md](COOKIES_SESSIONS_AND_SECURITY.md) | understand storage, cookies, sessions, IDOR, CSRF, CORS, the Back button |
| [COMMANDS_REFERENCE.md](COMMANDS_REFERENCE.md) | run the app, or find any command (runbook included) |
| [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md) | test, debug (DevTools, VS Code, psql), or fix an error |
| [FAQ.md](FAQ.md) | find quick answers to common technical questions about the POC |

**Viewing the diagrams:** the diagrams are written in **Mermaid**, a text format for diagrams. GitHub shows them as pictures automatically. In VS Code, install the extension **"Markdown Preview Mermaid Support"** and open the preview with **Ctrl+Shift+V**.

**Recommended order:** the project README → sections 1–4 of this file → ARCHITECTURE_AND_NAVIGATION_FLOWS → the remaining documents as needed.

---

## 1. Project overview

### 1.1 What the POC demonstrates

A web page cannot "remember" anything by itself: **every time the browser loads a new page, the previous page's JavaScript variables are gone.** So if Step 1 creates a record with id `7`, Step 2 must get that `7` from *somewhere*.

This POC builds the **same three-step flow four times**. Only the *somewhere* changes:

| # | Method | Folder | Where the id is kept | Who reads it |
|---|---|---|---|---|
| 1 | Query parameter | `frontend/query-param/` | in the page URL: `step2.html?id=7` | the page's JavaScript |
| 2 | sessionStorage | `frontend/session-storage/` | the browser's per-tab storage | the page's JavaScript |
| 3 | localStorage | `frontend/local-storage/` | the browser's per-site storage, shared by all tabs, permanent | the page's JavaScript |
| 4 | Cookie + server session | `frontend/cookie-session/` | **PostgreSQL** (`nav_sessions` table). The browser only holds a random token in a cookie | the **server** |

### 1.2 The business flow (identical in all four methods)

| Step | Page | What happens | API (Methods 1–3) | API (Method 4) |
|---|---|---|---|---|
| 1 | `step1.html` | enter name + email → a record is created | `POST /api/records` | `POST /api/session/record` |
| 2 | `step2.html` | the page greets you by name, you choose `daily` / `weekly` / `monthly` | `GET /api/records/{id}` then `PATCH /api/records/{id}/preference` | `GET /api/session/record` then `PATCH /api/session/record/preference` |
| 3 | `step3.html` | review: name, email, preference, created time | `GET /api/records/{id}/review` | `GET /api/session/record/review` |
| — | `step3.html` | log out (Method 4 only) | — | `POST /api/session/logout` |

### 1.3 What this POC deliberately does **not** contain

- **No login, authentication or ownership checks.** These are out of scope. Methods 1–3 let anyone read any record by id (see COOKIES_SESSIONS_AND_SECURITY.md, IDOR).
- **No automated tests** and no test packages.
- **No "delete record" or "list records" feature.** The only deletion is of **session** rows (logout, and the optional SQL procedure).
- **No migrations tool.** Tables are created by `Base.metadata.create_all()` when the app starts.
- **No CORS configuration.** It isn't needed because one server serves everything (explained in section 3).

---

## 2. Scope and implementation notes

| Topic | Implementation |
|---|---|
| Persistence | `models.py` describes the tables. Reads and writes (`db.add`, `db.get`, `db.commit`, `db.delete`) are performed in `services.py` |
| Input validation | Pydantic schemas in `schemas.py` (name length, email format, allowed preference values), applied by FastAPI before any service code runs (422 on failure) |
| Step rules | `services.py`: the record must exist for Step 2 (404), and a preference must be saved before Step 3 (409). Method 4 also requires a valid session (401) |
| Access control | Methods 1–3 don't identify the user: any existing record id is accepted. Method 4 resolves the record from the user's own session. Authentication and authorization are out of scope |
| Record id in Method 4 | the Step 1 response still contains the id, but the Method 4 pages don't use it; the cookie identifies the session |
| Operations | create, read and update for registrations; delete only for sessions (logout, and the optional cleanup procedure). There's no list or delete endpoint for registrations |
| Schema management | tables are created at start-up by `Base.metadata.create_all()`. There's no migration tool |
| Tests | no automated tests. The manual test plan is in [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md) |
| Shell | commands are documented for Command Prompt, with PowerShell variants that don't require running scripts |

---

## 3. Prerequisites and technology overview

Each technology below is explained the same way: **what it is → why it's needed → how it works → how this POC uses it → which file → how it connects.**

### 3.1 Required software and versions

| Software | Version |
|---|---|
| Windows + VS Code + Command Prompt terminal | — |
| Python | **3.13.15** |
| PostgreSQL server + `psql` client | not pinned by the project |
| Git | not pinned by the project |
| A modern browser (Chrome or Edge) with DevTools | — |
| Python packages | see `requirements.txt` (FastAPI 0.165.0, Uvicorn 0.54.0, SQLAlchemy 2.1.9, psycopg 3.3.9, Pydantic 2.14.4, python-dotenv 1.2.4, email-validator 2.4.0) |

### 3.2 Python
- **What:** a programming language. The backend is written in it.
- **Why:** FastAPI, SQLAlchemy and Pydantic are Python libraries.
- **How:** `python` runs `.py` files. `import` loads code from other files (modules) or installed packages.
- **In this POC:** every file in `backend/`. Uvicorn starts Python and imports `backend.main`.
- **Modules and packages:** a `.py` file is a **module** (`backend/services.py` → `backend.services`). A folder with `__init__.py` is a **package** (`backend`, `backend.routers`).

### 3.3 Virtual environment (venv)
- **What:** a private copy of Python for one project, in the `venv/` folder.
- **Why:** packages installed for this project don't clash with other projects, and you know exactly what this project needs.
- **How:** `python -m venv venv` creates it. **Activating** it (`venv\Scripts\activate` in Command Prompt) puts `venv\Scripts` first in your `PATH`, so `python`, `pip` and `uvicorn` mean the venv's copies. The prompt shows `(venv)`.
- **In this POC:** `venv/` (git-ignored). Its `pyvenv.cfg` records Python 3.13.15.
- **Connects to:** `requirements.txt` (recreate the venv anywhere), Uvicorn (installed only inside the venv, which is why `'uvicorn' is not recognized` appears when it isn't activated).

### 3.4 Packages and dependency management (pip, requirements.txt)
- **What:** `pip` installs packages from PyPI. `requirements.txt` lists exact versions.
- **Why:** anyone can recreate the same environment with `pip install -r requirements.txt`.
- **How:** `pip freeze > requirements.txt` writes everything installed, *including dependencies of dependencies*. That's why the file has 26 lines although you installed about 6 packages.
- **Extras:** `uvicorn[standard]` and `psycopg[binary]` install optional add-ons. In the frozen file they appear as separate packages (`watchfiles`, `httptools`, `websockets`, `psycopg-binary`).

### 3.5 HTTP and HTTPS
- **What:** the language browsers and servers speak. A **request** has a **method** (GET, POST, PATCH…), a **path** (`/api/records/7`), **headers** (`Content-Type`, `Cookie`…) and an optional **body** (JSON). A **response** has a **status code** (200, 201, 204, 401, 404, 409, 422, 500), headers (`Set-Cookie`, `content-type`) and a body.
- **HTTPS** is HTTP encrypted with TLS. This POC runs on plain `http://127.0.0.1:8000` because it's local. In production it must be HTTPS, which is why the cookie has `secure=False` with the comment "must be True in production".
- **Status codes used in this POC:**

| Code | Meaning | Produced by |
|---|---|---|
| 200 | OK | successful GET/PATCH |
| 201 | Created | `POST /api/records`, `POST /api/session/record` (`status_code=201`) |
| 204 | No Content | `POST /api/session/logout` |
| 401 | no valid credentials | `SessionNotFound` → `main.session_not_found` |
| 404 | not found | `RecordNotFound` → `main.record_not_found`, or no matching route/file |
| 405 | method not allowed | right path, wrong method |
| 409 | conflict with current state | `StepNotAllowed` → `main.step_not_allowed` |
| 422 | invalid input | FastAPI/Pydantic validation (`schemas.py`, `record_id: int`) |
| 500 | server bug | any exception without a handler |

### 3.6 REST APIs and JSON
- **REST** is a convention: URLs name **resources** (`/api/records/7`) and methods say **what to do** (GET = read, POST = create, PATCH = partly update, DELETE = remove).
- **JSON** is the text format for data: `{"name": "Rana", "email": "rana@example.com"}`.
- **In this POC:** the routers define the REST endpoints. `schemas.py` defines the JSON shapes. `api.js` sends and parses JSON.
- **Note:** logout is `POST /api/session/logout` (an action, not a resource). That's a common, practical choice: it changes state, so it must not be a GET.

### 3.7 FastAPI (and Starlette)
- **What:** a Python web framework. **Starlette** is the toolkit underneath it: requests, responses, cookies, `StaticFiles`.
- **Why:** it turns Python functions into HTTP endpoints, validates input automatically, and generates interactive docs at `/docs`.
- **How:** decorators like `@router.post("")` register "method + path → function". **Type hints** tell FastAPI where each parameter comes from:
  - a name in the path → **path parameter**
  - a Pydantic model → **JSON body**
  - `Depends(...)` → **dependency** (FastAPI calls a function for you)
  - `Cookie(...)` → a **cookie** value
- **In this POC:** `main.py` (app, exception handlers, static files), `routers/records.py`, `routers/session_flow.py`.

### 3.8 Uvicorn
- **What:** an **ASGI server**: the program that listens on a network port and passes each HTTP request to FastAPI.
- **Why:** FastAPI is only the application. Something must accept the network connections.
- **How:** `uvicorn backend.main:app --reload --reload-dir backend` imports `backend/main.py`, takes its `app` variable, and listens on `127.0.0.1:8000` (the default). `--reload` restarts on code changes in `backend/`.
- **In this POC:** the **one server** for both pages and API.

### 3.9 HTML, CSS, JavaScript
- **HTML** describes page structure: forms, inputs, links, buttons (the step pages).
- **CSS** describes appearance (`shared/style.css`).
- **JavaScript** runs in the browser and makes pages interactive. Concepts used here:
  - **Events:** `form.addEventListener("submit", handler)` runs `handler` when the form is submitted.
  - **`async` / `await`:** wait for a network response without freezing the page.
  - **`fetch`:** the browser's function for HTTP requests (used only inside `api.js`).
  - **`location.assign(url)`** navigates and **adds** a history entry. **`location.replace(url)`** navigates and **replaces** the current entry.
  - **Storage APIs:** `sessionStorage` / `localStorage` with `setItem` and `getItem`.

### 3.10 PostgreSQL
- **What:** a relational database server. Data lives in **tables** with **rows** and **columns**.
- **Why:** the records must survive server restarts and be shared by all users.
- **How:** a server process (usually a Windows service) listens on port **5432**. Programs connect with a username and password. A server holds **databases**; a database holds **schemas** (default `public`); a schema holds **tables**.
- **In this POC:** the existing database **`aiden`**, user **`aiden_user`** (from `.env.example`). Tables `nav_records` and `nav_sessions`. The `nav_` prefix keeps them separate from other applications' tables in the same database.

### 3.11 Database driver (psycopg 3)
- **What:** the library that actually talks to PostgreSQL over the network.
- **Why:** SQLAlchemy writes SQL, but it needs a driver to send it.
- **How:** chosen by the `+psycopg` part of `DATABASE_URL`. Without it, SQLAlchemy would look for the older `psycopg2`, which isn't installed.
- **File:** none directly. It's used through `create_engine(DATABASE_URL)` in `database.py`.

### 3.12 SQLAlchemy 2 (ORM)
- **What:** an **ORM** (Object-Relational Mapper): Python classes stand for tables, objects stand for rows.
- **Why:** you write `db.get(NavRecord, 7)` instead of writing SQL by hand, and SQLAlchemy generates SQL suited to PostgreSQL.
- **Key objects:**
  - **Engine** (`database.engine`): connection settings + a **connection pool** (reusable open connections).
  - **Session** (`SessionLocal()` → `db`): one unit of work. It tracks objects you `add` or change and sends everything on `commit()`.
  - **Declarative models** (`NavRecord`, `NavSession`): classes that inherit `Base`.
  - **`Base.metadata.create_all(engine)`** creates missing tables.
- **SQL logging:** `create_engine(..., echo=True)` prints every SQL statement in the Uvicorn terminal. This is how you see the real SQL. These docs don't quote SQL that hasn't been observed.

### 3.13 Pydantic
- **What:** data validation with type hints.
- **Why:** every incoming JSON body is checked before your code runs, and responses are shaped consistently.
- **In this POC:** `schemas.py`. `RecordCreate` (name 1–100 chars, valid email), `PreferenceUpdate` (only daily/weekly/monthly), `RecordOut` (the response shape, readable from a `NavRecord` thanks to `from_attributes=True`).

### 3.14 python-dotenv and environment variables
- **What:** an **environment variable** is a named setting given to a program from outside its code. `.env` is a file of such settings. `python-dotenv` loads it.
- **Why:** passwords never appear in code or in Git.
- **In this POC:** `database.py` calls `load_dotenv()` then `os.getenv("DATABASE_URL")`.

### 3.15 Browser storage
- **`sessionStorage`:** key/value strings, per **origin** and per **tab**, cleared when the tab closes. Used by Method 2.
- **`localStorage`:** key/value strings, per **origin**, shared by all tabs, **no expiry**. Used by Method 3.
- **Never sent to the server automatically.** JavaScript must read the value and put it into the request (here, into the URL path).
- **Visible in** DevTools → Application → Storage, and in the debug panel.

### 3.16 Cookies and HTTP headers
- **What:** a cookie is a small `name=value` that the **server** asks the browser to store, via the `Set-Cookie` **response header**. The browser then sends it back **automatically** in the `Cookie` **request header**.
- **In this POC:** `start_flow()` sets `nav_session=<random token>` with `HttpOnly`, `SameSite=lax`, `Max-Age=1800`. `current_session()` reads it. `logout()` deletes it.
- **Headers used in this POC:** `Content-Type: application/json` (added by `api.js` when there is a body), `Set-Cookie` / `Cookie` (Method 4), `content-type: application/json` on API responses.

### 3.17 Server-side sessions
- **What:** the server remembers "this visitor is working on record 12" across many requests, keyed by a random token.
- **In this POC:** the `nav_sessions` table. `services.create_session` / `get_valid_session` / `delete_session`. A 30-minute lifetime (`SESSION_LIFETIME`).

### 3.18 Database sessions
- **What:** SQLAlchemy's `Session` object (`db`). One conversation with the database, used for **one HTTP request**.
- **In this POC:** created by `get_db()` (`database.py`), injected into every route with `Depends(get_db)`, closed in `finally`.

### 3.19 Origin, site and CORS (short version; details in COOKIES_SESSIONS_AND_SECURITY.md)
- **Origin** = scheme + host + **port** (`http://127.0.0.1:8000`).
- **Site** = scheme + host, ignoring the port.
- **CORS** is the browser's rule for letting a page from one origin read responses from **another** origin.
- **In this POC:** pages and API share **one origin**, so no CORS is needed. That's why `main.py` has no CORS middleware.

---

## 4. The four meanings of "session"

The word "session" appears in four unrelated places in this project. Mixing them up is the most common source of confusion.

| Name | Lives in | Lasts | Created by | In this POC |
|---|---|---|---|---|
| **`sessionStorage`** | the browser, one tab | until the tab closes | your JavaScript: `sessionStorage.setItem` | Method 2: `session-storage/step1.html` stores `recordId` |
| **User / application session** | PostgreSQL row in `nav_sessions` + a cookie with its token | 30 minutes, or until logout | `services.create_session` | Method 4 |
| **Database session (SQLAlchemy `Session`)** | Python memory on the server | **one HTTP request** | `database.get_db()` → `SessionLocal()` | every API call, all methods |
| **"Session cookie"** | the browser | until the browser closes | a `Set-Cookie` **without** `Max-Age`/`Expires` | **Not used:** `nav_session` has `Max-Age=1800`, so it's a *persistent* cookie despite its name |

**Practical examples:**

1. You fill in Step 1 of **Method 2**. Your **tab's `sessionStorage`** now holds `recordId = "12"`. No server session exists.
2. You fill in Step 1 of **Method 4**. The server inserts a **row into `nav_sessions`** (the user session) and sends a **cookie**. During that single request, `get_db()` opened and closed one **database session**.
3. You open `/docs` and call `GET /api/records/12`. One **database session** is created and closed. No user session or storage is involved.
4. The `nav_session` cookie survives a browser restart (within 30 minutes) because it has `Max-Age`. A true "session cookie" would not.

---

## 5. Implementation steps

The system is built in the following order. Each step lists what it adds, the files involved, and why it's needed. Sections 6 and 7 explain the resulting code in detail.

### 5.1 Project setup
- **What:** a project folder at `C:\dev\navigation-poc`, a Git repository, and a `.gitignore`.
- **Why:** version control from the start. The folder sits outside cloud-synchronised folders, because sync tools can lock or corrupt the many small files in `venv/` and `.git/`.
- **Files:** `.gitignore` (ignores `venv/`, `.env`, `__pycache__/`, `*.dump`, and `cookies.txt`, which the curl tests create). It's created before the virtual environment, so Git never sees the venv's files.

### 5.2 Python environment
- **What:** Python 3.13 (the venv records 3.13.15) and a virtual environment: `python -m venv venv`, then `venv\Scripts\activate`. In VS Code, the interpreter is set to `.\venv\Scripts\python.exe`.
- **Why:** isolates the project's packages from other projects and from the global Python installation.

### 5.3 Dependencies
- **Command:** `pip install fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary]" python-dotenv email-validator`, then `pip freeze > requirements.txt`.
- **Purpose of each:** FastAPI (web framework) · Uvicorn (server) · SQLAlchemy (ORM) · psycopg (PostgreSQL driver) · python-dotenv (loads `.env`) · email-validator (needed by `EmailStr`).
- `requirements.txt` is committed; `venv/` is not. Any machine can recreate the environment with `pip install -r requirements.txt`.

### 5.4 Database configuration
- **What:** `.env` holds the real `DATABASE_URL` (git-ignored); `.env.example` is the committed template. The application uses the PostgreSQL database `aiden` with user `aiden_user`.
- **Why:** credentials never appear in code or in Git. Special characters in the password must be percent-encoded in the URL (`@` → `%40`).
- **Tables:** `nav_records` and `nav_sessions` are created automatically at start-up by `Base.metadata.create_all()`. The `nav_` prefix keeps them separate from other tables in the same database. `create_all` creates missing tables only; it never alters existing ones.

### 5.5 Folder structure and layers
- **What:** `backend/` with `main.py`, `database.py`, `models.py`, `schemas.py`, `services.py` and `routers/`; `frontend/` with `shared/` and one folder per method.
- **Why:** each backend file has a single responsibility (see section 8.2 and ARCHITECTURE_AND_NAVIGATION_FLOWS.md §2).

### 5.6 Database layer
- **Files:** `database.py` (Engine with connection pool, `SessionLocal`, `Base`, `get_db`) and `models.py` (`NavRecord`, `NavSession`).
- **Design point:** `preference` is the only nullable column of `nav_records`, because Step 1 creates the row before a preference exists. That `NULL` is what the Step 3 rule checks.

### 5.7 Request and response schemas
- **File:** `schemas.py`: `RecordCreate`, `PreferenceUpdate`, `RecordOut`.
- **Why:** automatic 422 responses for invalid input, and exact control over which fields leave the server. The client can never set `id`.

### 5.8 Services
- **File:** `services.py`: `create_record`, `get_record`, `set_preference`, `get_review` for registrations; `create_session`, `get_valid_session`, `delete_session` for Method 4; and the exceptions `RecordNotFound`, `StepNotAllowed`, `SessionNotFound`.
- **Why:** the business rules are written once, independent of HTTP, and shared by both routers.

### 5.9 Routers
- **Files:** `routers/records.py` (Methods 1–3, `/api/records/...`) and `routers/session_flow.py` (Method 4, `/api/session/...`).
- **Why:** each route maps an HTTP method and path to one service call; each function body is a single line.

### 5.10 Application wiring
- **File:** `main.py`: creates the tables, maps business exceptions to status codes (404 / 409 / 401), attaches both routers, and serves `frontend/` through `StaticFiles`. The static mount must be registered last.
- **Why:** pages and API share one origin (`http://127.0.0.1:8000`), so no CORS configuration is needed.

### 5.11 Shared frontend
- **Files:** `shared/api.js` (`apiRequest`: one place for `fetch`, the `response.ok` check and error handling), `shared/style.css`, `shared/debug.js` (debug panel), and `index.html`.

### 5.12 Method 1: query parameter
- **Files:** `query-param/step1.html`, `step2.html`, `step3.html`. The id is written into every URL (`location.assign(\`step2.html?id=${record.id}\`)`) and read with `URLSearchParams`.

### 5.13 Methods 2 and 3: sessionStorage and localStorage
- **Files:** `session-storage/` and `local-storage/`. They're identical to Method 1 except for the lines that **write** (`setItem("recordId", …)`) and **read** (`getItem("recordId")`) the id. The API calls are unchanged.

### 5.14 Method 4: cookie + server session
- **Backend:** the `NavSession` model; `create_session` / `get_valid_session` / `delete_session`; `session_flow.py` with `start_flow` (sets the cookie), the `current_session` dependency, three session-based routes, and `logout`.
- **Frontend:** `cookie-session/` pages that store and read no id. They call `/api/session/...`, and the browser sends the cookie automatically.

### 5.15 Step guards
- **Client side** (user experience): the `/^\d+$/` id check and redirects on 404/409 (Methods 1–3), or on 401/409 (Method 4), using `location.replace`.
- **Server side** (enforcement): `get_record` → 404, `get_review` → 409, `get_valid_session` → 401.

### 5.16 Session expiry, logout and cleanup
- **Expiry:** `expires_at = now + 30 min` in the session row (checked by the server), and `Max-Age=1800` on the cookie (applied by the browser).
- **Logout:** `POST /api/session/logout` deletes the session row (never the registration) and expires the cookie.
- **Cleanup:** `backend/sql/procedures.sql` defines `nav_delete_expired_sessions()` for removing expired rows. It's run manually.

### 5.17 Back/forward cache handling
- **What:** a `pageshow` handler in `cookie-session/step2.html` and `step3.html` reloads the page when the browser restores it from the back/forward cache.
- **Why:** a restored page doesn't rerun its scripts, so without the reload, pressing Back after logout could display the previous user's data.

### 5.18 Verification
- **SQL:** `echo=True` in `database.py` prints every SQL statement in the Uvicorn log.
- **Tests:** the 18-test manual plan, debugging exercises and troubleshooting guide are in [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md).

---

## 6. Code walkthrough: backend

Files are explained in the order Python loads them when Uvicorn starts: `database.py` → `models.py` → `schemas.py` → `services.py` → routers → `main.py`.

### 6.1 `backend/database.py`: the connection to PostgreSQL

**Problem it solves:** one shared, correctly configured way to talk to the database, and a safe way to give each request its own database session.

```python
"""Database connection: engine, DB session factory, Base class and get_db."""

import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
if not DATABASE_URL:
    raise RuntimeError("DATABASE_URL is not set. Did you create .env?")

# echo=True prints every SQL statement in the Uvicorn log (handy while learning).
engine = create_engine(DATABASE_URL, echo=True)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

| Block | What it does | Why |
|---|---|---|
| `"""…"""` | module docstring: one-line description | readability |
| `import os` | access to environment variables | `os.getenv` |
| `from dotenv import load_dotenv` | python-dotenv | reads `.env` |
| `from sqlalchemy import create_engine` | builds the Engine | connection + pool |
| `from sqlalchemy.orm import DeclarativeBase, sessionmaker` | ORM building blocks | models and DB sessions |
| `load_dotenv()` | finds `.env` (searching upward from this file's folder) and loads each line as an environment variable | so `os.getenv` sees `DATABASE_URL` |
| `DATABASE_URL = os.getenv(...)` + `if not …: raise RuntimeError` | **fail fast** with a clear message if `.env` is missing | otherwise a cryptic error later |
| `engine = create_engine(DATABASE_URL, echo=True)` | creates the Engine. **Lazy:** it doesn't connect yet. `echo=True` logs SQL | one Engine for the whole app; its connection pool reuses expensive connections |
| `SessionLocal = sessionmaker(bind=engine)` | a **factory**: each `SessionLocal()` is a new DB session tied to the engine | one DB session per request |
| `class Base(DeclarativeBase): pass` | the parent class of all models. Defining a subclass of `Base` **registers** its table in `Base.metadata` | `create_all` reads `Base.metadata` |
| `get_db()` | a **generator dependency**: FastAPI runs the code up to `yield` before the route, gives `db` to the route, and runs `finally: db.close()` **after the response, even on errors** | returns the connection to the pool. Without it, connections leak |

- **Called by:** `main.py` (imports `Base`, `engine`). `models.py` (imports `Base`). `records.py` / `session_flow.py` (use `Depends(get_db)`).
- **Talks to:** `.env` (file), PostgreSQL (through psycopg, on first use).
- **Uncommitted work is rolled back** when the session closes without `commit()`. That's why every service function that writes calls `db.commit()`.

### 6.2 `backend/models.py`: the two tables

```python
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from backend.database import Base


class NavRecord(Base):
    __tablename__ = "nav_records"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(255))
    preference: Mapped[str | None] = mapped_column(String(20))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )


class NavSession(Base):
    __tablename__ = "nav_sessions"

    token: Mapped[str] = mapped_column(String(64), primary_key=True)
    record_id: Mapped[int] = mapped_column(
        ForeignKey("nav_records.id", ondelete="CASCADE")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
```

**Key ideas:**
- `Mapped[str]` means **NOT NULL**. `Mapped[str | None]` means **NULL allowed**. The type hint decides it.
- `primary_key=True` on an `int` makes PostgreSQL **generate** the numbers (1, 2, 3…). Whether the column uses SERIAL or IDENTITY can be checked with `\d nav_records`.
- `String(100)` becomes `VARCHAR(100)`, a maximum length enforced by the database itself (the last line of defence behind Pydantic).
- `DateTime(timezone=True)` stores a timezone-aware time. `server_default=func.now()` makes **PostgreSQL** fill in the time on insert.
- `ForeignKey("nav_records.id", ondelete="CASCADE")`: a session must point to an existing record, and **deleting a record deletes its sessions automatically**. (The app never deletes records; this only matters if you delete one by hand in psql.)
- `token` is the primary key of `nav_sessions`. Looking a session up by token is a primary-key lookup.
- **Why two tables:** different data (business data vs. temporary login state), different lifetimes (permanent vs. 30 minutes), and one record could have several sessions (several browsers).

### 6.3 `backend/schemas.py`: the JSON contract

```python
Preference = Literal["daily", "weekly", "monthly"]

class RecordCreate(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1, max_length=100)
    email: EmailStr

class PreferenceUpdate(BaseModel):
    preference: Preference

class RecordOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    email: str
    preference: str | None
    created_at: datetime
```
*(imports and docstring omitted here; see the file)*

| Piece | Meaning | Example result |
|---|---|---|
| `Literal[...]` | only these exact strings | `"yearly"` → 422 |
| `str_strip_whitespace=True` | trims spaces before checking | `"  Rana  "` → `"Rana"`; `"   "` → `""` → fails `min_length` |
| `Field(min_length=1, max_length=100)` | length rules, matching `String(100)` | 101 characters → 422 (instead of a database error / 500) |
| `EmailStr` | email format check (uses the email-validator package) | `"not-an-email"` → 422 |
| `from_attributes=True` | build the response from object **attributes** (`record.id`), not dict keys | lets FastAPI convert a `NavRecord` |

**Why schemas are separate from models:** a model is the shape of a **table row**. A schema is the shape of **one particular JSON message**. `RecordCreate` has no `id` (the client must not choose it), and `RecordOut` lists exactly what may leave the server.

### 6.4 `backend/services.py`: rules, guards and all database work

**Problem it solves:** business rules written once, independent of HTTP, reused by both routers.

**Block A: business exceptions**

```python
class RecordNotFound(Exception):
    """No record with this id exists."""

class StepNotAllowed(Exception):
    """The user tried to skip ahead in the flow."""
```
Plain Python exceptions. The service says **what** went wrong. `main.py` decides the **HTTP status** (404 / 409).

**Block B: create a record (Step 1)**

```python
def create_record(db: Session, data: RecordCreate) -> NavRecord:
    record = NavRecord(name=data.name, email=data.email)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record
```
1. `NavRecord(...)` creates a Python object only. `record.id` is still `None`.
2. `db.add(record)` tells the DB session to track it.
3. `db.commit()` sends the INSERT and commits the transaction. The row is now permanent.
4. `db.refresh(record)` reloads the row, so `record.id` and `record.created_at` (generated by PostgreSQL) are filled in.
5. It returns the object to the router.

**Block C: read a record (the Step 2 server guard)**

```python
def get_record(db: Session, record_id: int) -> NavRecord:
    record = db.get(NavRecord, record_id)
    if record is None:
        raise RecordNotFound(record_id)
    return record
```
`db.get` looks the row up by primary key and returns `None` if it doesn't exist. This **is** the Step 2 rule: the record must exist.

**Block D: update the preference**

```python
def set_preference(db: Session, record_id: int, preference: str) -> NavRecord:
    record = get_record(db, record_id)
    record.preference = preference
    db.commit()
    db.refresh(record)
    return record
```
It reuses `get_record` (so a missing record raises `RecordNotFound` automatically). Setting the attribute marks the object as changed, `commit()` sends the UPDATE, and `refresh()` reloads it. No `db.add` is needed, because the object came from this same DB session.

**Block E: the Step 3 server guard**

```python
def get_review(db: Session, record_id: int) -> NavRecord:
    record = get_record(db, record_id)
    if record.preference is None:
        raise StepNotAllowed("Choose a preference before reviewing.")
    return record
```
You can't review before Step 2 is done. This is the "rule" `if` that belongs in a service, not in a router.

**Block F: user sessions (Method 4)**

```python
SESSION_LIFETIME = timedelta(minutes=30)

class SessionNotFound(Exception):
    """No valid (existing, unexpired) session for this cookie."""

def create_session(db: Session, record_id: int) -> NavSession:
    user_session = NavSession(
        token=secrets.token_urlsafe(32),
        record_id=record_id,
        expires_at=datetime.now(timezone.utc) + SESSION_LIFETIME,
    )
    db.add(user_session)
    db.commit()
    return user_session

def get_valid_session(db: Session, token: str | None) -> NavSession:
    if not token:
        raise SessionNotFound()
    user_session = db.get(NavSession, token)
    if user_session is None or user_session.expires_at <= datetime.now(timezone.utc):
        raise SessionNotFound()
    return user_session

def delete_session(db: Session, token: str | None) -> None:
    if not token:
        return
    user_session = db.get(NavSession, token)
    if user_session is not None:
        db.delete(user_session)
        db.commit()
```

| Line | Meaning |
|---|---|
| `secrets.token_urlsafe(32)` | 32 cryptographically random bytes as URL-safe text (about 43 characters). Impossible to guess, unlike a sequential id |
| `datetime.now(timezone.utc) + SESSION_LIFETIME` | expiry 30 minutes from now, in UTC |
| variable name `user_session` | chosen on purpose, so it isn't confused with `db` (the **database** session) |
| `if not token: raise` | no cookie was sent |
| `db.get(NavSession, token)` | primary-key lookup by token. `None` means an unknown or forged token |
| `expires_at <= now` | **server-side expiry**: refused even if the browser still has the cookie |
| one exception for all three cases | reveals nothing to attackers, and the user's next step is the same (start again) |
| `delete_session` | deletes **only the session row**. It returns quietly if there's nothing to delete, so logout always "succeeds" |

### 6.5 `backend/routers/records.py`: API for Methods 1–3

```python
router = APIRouter(prefix="/api/records", tags=["records"])

@router.post("", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def create_record(data: RecordCreate, db: Session = Depends(get_db)):
    return services.create_record(db, data)

@router.get("/{record_id}", response_model=RecordOut)
def read_record(record_id: int, db: Session = Depends(get_db)):
    return services.get_record(db, record_id)

@router.patch("/{record_id}/preference", response_model=RecordOut)
def update_preference(
    record_id: int, data: PreferenceUpdate, db: Session = Depends(get_db)
):
    return services.set_preference(db, record_id, data.preference)

@router.get("/{record_id}/review", response_model=RecordOut)
def review_record(record_id: int, db: Session = Depends(get_db)):
    return services.get_review(db, record_id)
```

- **`APIRouter(prefix=..., tags=...)`:** a group of routes. Every path starts with `/api/records`, and `tags` groups them in `/docs`.
- **`@router.post("")`:** the empty string means exactly `/api/records`. Using `"/"` would create `/api/records/` and cause redirect confusion.
- **Parameter sources:**
  - `data: RecordCreate` → **JSON body**, validated → 422 if invalid
  - `record_id: int` → **path parameter**, converted to int → 422 if not a number
  - `db = Depends(get_db)` → **dependency injection**
- **`response_model=RecordOut`:** the returned `NavRecord` is converted to JSON through `RecordOut`, so only those fields leave the server.
- **Thin controller:** each function is one line. No rules, no SQL.

### 6.6 `backend/routers/session_flow.py`: API for Method 4

**Block A: create record + session + cookie**

```python
COOKIE_NAME = "nav_session"
router = APIRouter(prefix="/api/session", tags=["cookie session"])

@router.post("/record", response_model=RecordOut, status_code=status.HTTP_201_CREATED)
def start_flow(data: RecordCreate, response: Response, db: Session = Depends(get_db)):
    record = services.create_record(db, data)
    user_session = services.create_session(db, record.id)
    response.set_cookie(
        key=COOKIE_NAME,
        value=user_session.token,
        max_age=int(services.SESSION_LIFETIME.total_seconds()),
        httponly=True,
        samesite="lax",
        secure=False,  # must be True in production (HTTPS only)
    )
    return record
```
- **`response: Response`:** FastAPI hands over the outgoing response early, so you can add headers or cookies while still `return`ing a normal object.
- **Two commits:** the record and the session are saved in two separate transactions. If the second failed, a record without a session would remain. That's acceptable for a POC; real apps use one transaction.
- **`set_cookie`** writes the `Set-Cookie` header. See COOKIES_SESSIONS_AND_SECURITY.md for each attribute.

**Block B: the look-up dependency**

```python
def current_session(
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
) -> NavSession:
    return services.get_valid_session(db, token)
```
- **`Cookie(default=None, alias=COOKIE_NAME)`:** read the `nav_session` cookie from the request. If it's missing, `token` is `None`, not an error.
- **It's a dependency, not a route:** routes write `Depends(current_session)`, and FastAPI runs it **before** the route body. If it raises `SessionNotFound`, the route never runs and the client gets 401.
- **One DB session per request:** the route and `current_session` both ask for `get_db`, and FastAPI calls it **once per request** and shares the result.

**Block C: the three protected routes**

```python
@router.get("/record", response_model=RecordOut)
def read_my_record(user_session: NavSession = Depends(current_session), db: Session = Depends(get_db)):
    return services.get_record(db, user_session.record_id)
```
*(line wrapping simplified)* `update_my_preference` and `review_my_record` follow the same pattern with `set_preference` and `get_review`.
**The record id comes from `user_session.record_id`, a database value. The browser never sends an id.**

**Block D: logout**

```python
@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    response: Response,
    token: str | None = Cookie(default=None, alias=COOKIE_NAME),
    db: Session = Depends(get_db),
):
    services.delete_session(db, token)
    response.delete_cookie(COOKIE_NAME)
```
- **POST, not GET:** GETs must never change anything (links, prefetching and other websites can trigger GETs).
- **No `Depends(current_session)`:** logout must work even when the session has already expired.
- **`delete_cookie`** sends a `Set-Cookie` that expires the cookie immediately.
- **204:** success with no body.

### 6.7 `backend/main.py`: wiring everything together

```python
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Navigation POC")

@app.exception_handler(services.RecordNotFound)
def record_not_found(request: Request, exc: services.RecordNotFound):
    return JSONResponse(status_code=404, content={"detail": "Record not found"})

@app.exception_handler(services.StepNotAllowed)
def step_not_allowed(request: Request, exc: services.StepNotAllowed):
    return JSONResponse(status_code=409, content={"detail": str(exc)})

@app.exception_handler(services.SessionNotFound)
def session_not_found(request: Request, exc: services.SessionNotFound):
    return JSONResponse(status_code=401, content={"detail": "No valid session. Please start again."})

app.include_router(records.router)
app.include_router(session_flow.router)

# Must stay last: a mount at "/" matches every path not handled above.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
```

**What happens when Uvicorn starts, in order:**

1. Python imports `backend.main`. Its imports load `backend.models`, which imports `backend.database`. That runs `load_dotenv()`, reads `DATABASE_URL` and creates the `engine`.
2. Importing `models` **defines** `NavRecord` and `NavSession`, which registers both tables in `Base.metadata`. That's why `from backend import models  # noqa: F401` exists even though `main.py` never uses the name `models`.
3. `Base.metadata.create_all(bind=engine)` opens the **first real connection** and creates any missing table. If PostgreSQL is down or the password is wrong, **start-up fails here**.
4. `app = FastAPI(...)` creates the application, and FastAPI registers `/docs` and `/openapi.json`.
5. The three exception handlers register the translation **business error → HTTP status**, once for the whole app.
6. `include_router` attaches all `/api/records/...` and `/api/session/...` routes.
7. `app.mount("/", StaticFiles(..., html=True))` serves files from `frontend/` for every other path. `html=True` makes `/` serve `index.html`. It **must be last**, because a mount at `/` matches everything.

`FRONTEND_DIR` is built from `__file__` (this file's own location), so it works no matter which folder you start Uvicorn from.

### 6.8 `backend/sql/procedures.sql` (optional)

```sql
CREATE OR REPLACE PROCEDURE nav_delete_expired_sessions()
LANGUAGE sql
AS $$
  DELETE FROM nav_sessions WHERE expires_at < now();
$$;
```
This stores a small program **inside PostgreSQL**. `CREATE OR REPLACE` makes the file safe to run again. Run it with `CALL nav_delete_expired_sessions();`. **No Python code calls it.** To check whether it has been loaded into the database, run `\df nav_*` in psql.

---

## 7. Code walkthrough: frontend

### 7.1 How pages are found (frontend file-based routing)
`StaticFiles` maps **URL path → file in `frontend/`**:
`http://127.0.0.1:8000/query-param/step2.html?id=7` → `frontend/query-param/step2.html`.
The `?id=7` part is **ignored by the server**; only the page's JavaScript reads it.

All links and script paths are **relative** (`step2.html`, `../shared/api.js`). They're resolved from the current page's folder, so they keep working no matter where the site is hosted.

### 7.2 `frontend/index.html`
A start page with an ordered list (`<ol>`) of four links, one per method's `step1.html`. It loads `shared/style.css` in `<head>` and `shared/debug.js` before `</body>`. No API calls.

### 7.3 `frontend/shared/style.css`
| Rule | Effect |
|---|---|
| `body { font-family: system-ui…; max-width: 40rem; margin: 2rem auto; … }` | a readable, centred column using the operating system's font |
| `label { display: block; … }` | each input on its own line |
| `button`, `a` | spacing and a pointer cursor |
| `dt { font-weight: bold }`, `dd { … }` | the Step 3 summary and the debug panel |
| `.debug-panel { … dashed border, monospace, word-break: break-all }` | marks the "developer area" and wraps long URLs |

### 7.4 `frontend/shared/api.js`: the only place that talks to the API

```js
async function apiRequest(path, method = "GET", body) {
  const options = { method };
  if (body !== undefined) {
    options.headers = { "Content-Type": "application/json" };
    options.body = JSON.stringify(body);
  }

  let response;
  try {
    response = await fetch(path, options);
  } catch (networkError) {
    throw new Error("Cannot reach the server. Is Uvicorn running?");
  }

  const data = await response.json().catch(() => null);

  if (!response.ok) {
    const error = new Error(readErrorMessage(data, response.status));
    error.status = response.status;
    throw error;
  }
  return data;
}

function readErrorMessage(data, status) {
  if (data && typeof data.detail === "string") return data.detail;
  if (data && Array.isArray(data.detail)) return data.detail.map((e) => e.msg).join("; ");
  return `Request failed (${status})`;
}
```

| Part | Explanation |
|---|---|
| `async function` | can use `await`, which waits for the network without freezing the page |
| `method = "GET"` | default method. Callers write `apiRequest("/api/records", "POST", {...})` or just `apiRequest("/api/records/7")` |
| `if (body !== undefined)` | only requests with data get the JSON header and body |
| `fetch(path, options)` | `path` is **relative** (`/api/...`), so it goes to the same server that served the page. Same origin: no CORS, and cookies are sent automatically |
| `try / catch` around `fetch` | `fetch` only **rejects** when no response arrives at all (server down, wrong address). That becomes the friendly "Cannot reach the server" message |
| `response.json().catch(() => null)` | parse the JSON body. If it isn't JSON (or is empty, as with **204** from logout), use `null` |
| `if (!response.ok)` | **`fetch` does not fail on 404/409/422/500.** `response.ok` is only true for 200–299, so this check is essential |
| `error.status = response.status` | lets pages decide where to redirect (401/404/409) |
| `readErrorMessage` | our handlers send `{"detail": "text"}`. Pydantic's 422 sends `{"detail": [ {...,"msg": "..."} ]}`. Both become one readable string |

**Called by:** all 12 step pages. **If removed:** every page fails with `ReferenceError: apiRequest is not defined`.

### 7.5 `frontend/shared/debug.js`: the debug panel
```js
function renderDebugPanel(fromPageCache) {
  document.querySelector(".debug-panel")?.remove();
  const navType = performance.getEntriesByType("navigation")[0]?.type ?? "unknown";
  const rows = [ /* 7 label/value pairs */ ];
  /* builds <aside class="debug-panel"><dl><dt>label</dt><dd>value</dd>…</dl></aside> */
}
window.addEventListener("pageshow", (event) => renderDebugPanel(event.persisted));
```
- `performance.getEntriesByType("navigation")[0].type` is the **browser's own record** of how the page was loaded: `navigate` (link, typed URL, `location.assign`/`replace`, form), `reload` (F5) or `back_forward`.
- `pageshow` fires on every display of the page, including when the browser **restores it from the back/forward cache**. In that case `event.persisted` is `true`, and the panel says "restored from page cache".
- `{ ...sessionStorage }` / `{ ...localStorage }` copy all stored keys into an object for display.
- `document.cookie` shows only cookies **not** marked HttpOnly. The `nav_session` cookie is HttpOnly, so it **never** appears here, even while it's being sent.
- `history.length` is the number of entries in this tab's history. It grows with `location.assign`, but not with `location.replace`.
- Values are inserted with `textContent` (shown as text, never run as HTML).
- **It never changes storage or navigation.** It's purely an observer.

### 7.6 Method 1 pages (`frontend/query-param/`), explained fully

**`step1.html`: form + script**

```html
<form id="details-form">
  <label>Name <input name="name" required maxlength="100"></label>
  <label>Email <input name="email" type="email" required></label>
  <button type="submit">Next</button>
</form>
<p id="message"></p>
```
`required`, `maxlength` and `type="email"` are **browser-side** checks for convenience. The real checks are in `schemas.py`.

```js
const form = document.getElementById("details-form");
const message = document.getElementById("message");

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const name = form.elements.name.value;
  const email = form.elements.email.value;
  try {
    const record = await apiRequest("/api/records", "POST", { name, email });
    location.assign(`step2.html?id=${record.id}`);
  } catch (error) {
    message.textContent = error.message;
  }
});
```
1. `addEventListener("submit", …)` registers an **unnamed (anonymous) async function** to run on submit.
2. `event.preventDefault()` stops the browser's own form submission (which would reload the page as `step1.html?name=…&email=…`).
3. `form.elements.name.value` reads the input whose `name` attribute is `name`.
4. `apiRequest(..., { name, email })` sends a POST. `{ name, email }` is shorthand for `{ name: name, email: email }`.
5. `record.id` is the database-generated id from the `RecordOut` response.
6. **`location.assign(\`step2.html?id=${record.id}\`)` is Method 1 in one line:** the id is written into the next URL, and a history entry is added.
7. `catch` shows server messages (for example 422 details) in `#message`, using `textContent` (safe).

**`step2.html`: read the id, guard, load, save**

```js
const id = new URLSearchParams(location.search).get("id");
const form = document.getElementById("preference-form");
const message = document.getElementById("message");

// Client-side step guard: no valid id in the URL → back to Step 1.
if (!/^\d+$/.test(id ?? "")) {
  location.replace("step1.html");
} else {
  loadRecord();
}

async function loadRecord() {
  try {
    const record = await apiRequest(`/api/records/${id}`);
    document.getElementById("greeting").textContent =
      `Hi ${record.name}, how often should we email you?`;
    if (record.preference) form.elements.preference.value = record.preference;
  } catch (error) {
    if (error.status === 404) location.replace("step1.html");
    else message.textContent = error.message;
  }
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  try {
    await apiRequest(`/api/records/${id}/preference`, "PATCH", {
      preference: form.elements.preference.value,
    });
    location.assign(`step3.html?id=${id}`);
  } catch (error) {
    message.textContent = error.message;
  }
});
```
| Line | Meaning |
|---|---|
| `location.search` | the query part of the URL, e.g. `"?id=7"` |
| `new URLSearchParams(...).get("id")` | `"7"` (a **string**), or `null` if absent |
| `/^\d+$/.test(id ?? "")` | "digits only, at least one". `?? ""` turns `null` into `""`. It rejects missing, empty, `abc` and anything with extra characters |
| `location.replace("step1.html")` | guard redirect that **replaces** the history entry, so Back can't return to the broken page (no "Back trap") |
| `if / else` | the script keeps running briefly after `replace`. The `else` makes sure `loadRecord()` is never called with a bad id |
| `loadRecord()` | named async function: GET the record, show the greeting, pre-select the saved preference (useful when coming back) |
| `error.status === 404` | the id looked valid, but the server says that record doesn't exist (tampered id, or deleted data) |
| `form.elements.preference.value` | the `value` of the ticked radio button. Setting it ticks the matching button |
| `location.assign(\`step3.html?id=${id}\`)` | **passes the id forward again.** Every link in Method 1 must carry it |

**`step3.html`: guard, link building, review**

```js
const id = new URLSearchParams(location.search).get("id");

if (!/^\d+$/.test(id ?? "")) {
  location.replace("step1.html");
} else {
  document.getElementById("change-link").href = `step2.html?id=${id}`;
  loadReview();
}
```
`loadReview()` calls `GET /api/records/${id}/review`, fills the `<dd>` elements with `textContent`, converts `created_at` with `new Date(...).toLocaleString()` (your local time format), and un-hides `#summary`. On error: **404 → `replace("step1.html")`, 409 → `replace(\`step2.html?id=${id}\`)`**.
The `change-link` line shows Method 1's maintenance cost: the static `href="step2.html"` has no id, so the script must rebuild it.

### 7.7 Method 2 (`session-storage/`) and Method 3 (`local-storage/`): only the differences

| Location | Method 1 | Method 2 | Method 3 |
|---|---|---|---|
| step1, after POST | `location.assign(\`step2.html?id=${record.id}\`)` | `sessionStorage.setItem("recordId", record.id);` then `location.assign("step2.html")` | `localStorage.setItem("recordId", record.id);` then `location.assign("step2.html")` |
| step2 & step3, first line | `new URLSearchParams(location.search).get("id")` | `sessionStorage.getItem("recordId")` | `localStorage.getItem("recordId")` |
| step2, after PATCH | `location.assign(\`step3.html?id=${id}\`)` | `location.assign("step3.html")` | same as Method 2 |
| step3 "Change preference" link | rebuilt with the id (`change-link`) | plain `href="step2.html"` | same as Method 2 |
| step3 on 409 | `location.replace(\`step2.html?id=${id}\`)` | `location.replace("step2.html")` | same as Method 2 |
| API calls | `/api/records/...` | **identical** | **identical** |

`setItem` stores **strings**: `7` becomes `"7"`, which is why the same regex guard works. `getItem` returns `null` when nothing is stored. **Nothing in the project ever calls `removeItem`**, so a stored id stays until it's overwritten by the next Step 1, or cleared by the browser.

### 7.8 Method 4 pages (`cookie-session/`)

**step1:** `await apiRequest("/api/session/record", "POST", { name, email });` then `location.assign("step2.html")`. The returned record **is not stored**. The response's `Set-Cookie` header did the important work (the browser stores the cookie automatically).

**step2:**
```js
loadRecord();

async function loadRecord() {
  try {
    const record = await apiRequest("/api/session/record");
    /* greeting + preselect, same as Method 1 */
  } catch (error) {
    // Step guard: the server says "no valid session" → back to Step 1.
    if (error.status === 401) location.replace("step1.html");
    else message.textContent = error.message;
  }
}
```
There's no id and no regex: **the page has nothing local to check**. The submit handler PATCHes `/api/session/record/preference`, then calls `location.assign("step3.html")`.

**step3:** `loadReview()` calls `GET /api/session/record/review`: **401 → step1, 409 → step2**. Plus the logout button:
```js
document.getElementById("logout").addEventListener("click", async () => {
  try {
    await apiRequest("/api/session/logout", "POST");
    location.replace("step1.html");
  } catch (error) {
    message.textContent = error.message;
  }
});
```

**step2 and step3: the back/forward cache fix**
```js
window.addEventListener("pageshow", (event) => {
  if (event.persisted) location.reload();
});
```
When the browser shows a page from its back/forward cache, **the page's scripts don't run again**, so the guard would be skipped. After logout, pressing Back could then show your name and email again. This handler forces a real reload, so the guard asks the server, which answers 401 and sends you to Step 1.

---

## 8. How everything works together

### 8.1 One request, end to end: saving the preference in Method 1

1. **Browser (`query-param/step2.html`):** you pick "weekly" and press Next. The unnamed `submit` listener runs and calls `event.preventDefault()`.
2. **`api.js`:** `apiRequest("/api/records/7/preference", "PATCH", {preference: "weekly"})` builds the request: method PATCH, header `Content-Type: application/json`, body `{"preference":"weekly"}`.
3. **Network:** the request goes to `127.0.0.1:8000`, the same origin that served the page.
4. **Uvicorn** receives it and passes it to the FastAPI `app`.
5. **Routing:** `PATCH /api/records/{record_id}/preference` matches `records.update_preference`. (The `StaticFiles` mount is never reached, because API routes are checked first.)
6. **Validation:** FastAPI converts `"7"` to `record_id: int` and validates the body against `PreferenceUpdate`. Any problem returns **422**, and nothing below runs.
7. **Dependency:** `get_db()` creates a database session `db`.
8. **Service:** `services.set_preference(db, 7, "weekly")` → `get_record` → `db.get(NavRecord, 7)` (SELECT). If the record is missing → `RecordNotFound` → **404**. Otherwise it sets `record.preference`, then `db.commit()` (UPDATE + COMMIT) and `db.refresh()` (SELECT).
9. **Response:** the router returns the `NavRecord`. FastAPI converts it with `RecordOut` and sends **200** with JSON.
10. **Cleanup:** `get_db`'s `finally` closes the database session, returning the connection to the pool.
11. **Browser:** `apiRequest` sees `response.ok` and returns the data. The page runs `location.assign("step3.html?id=7")`.
12. **Uvicorn** serves `frontend/query-param/step3.html` through `StaticFiles`, its script runs, and the next request (`GET …/review`) begins.

You can watch steps 8–9 as SQL lines in the **Uvicorn terminal** (`echo=True`), and steps 2–3 and 9 in **DevTools → Network**.

### 8.2 Responsibilities in one table

| Layer | File(s) | Responsible for | Never does |
|---|---|---|---|
| Page (view + small controller) | `*/step*.html` | collect input, decide where to navigate, show data | trust its own checks for security |
| HTTP helper | `shared/api.js` | build requests, turn failures into `Error`s | business decisions |
| Router (controller) | `routers/*.py` | method + path → function; parameter sources; response model | business rules, SQL |
| Schema (API contract / backend view) | `schemas.py` | validate input, shape output | touch the database |
| Service (model: rules) | `services.py` | step guards, sessions, all reads/writes | know about HTTP status codes |
| Model (model: data shape) | `models.py` | table definitions | contain logic |
| Database plumbing | `database.py` | engine, DB sessions | business logic |
| Wiring | `main.py` | create tables, map exceptions → status codes, attach routers, serve files | business logic |

