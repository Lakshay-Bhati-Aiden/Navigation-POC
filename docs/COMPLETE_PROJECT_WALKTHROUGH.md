# Complete Project Walkthrough: Navigation POC

The main learning document. It explains **what** was built, **why** each technology is used, **how it was built step by step**, and **what every line of code does**, always using the real files in this project.

> **Labels used in all documents**
>
> | Label | Meaning |
> |---|---|
> | **[CODE]** | Verified by reading the source file. |
> | **[RUNTIME]** | Observed while the app was running (reported during development, or visible as files the running app produced). |
> | **[INFERRED]** | Follows from documented behaviour of a library or the browser, but not observed in this project. |
> | **[UNKNOWN]** | Cannot be determined from the files. |
> | **[HISTORY]** | Taken from the development conversation that built this project. |

## Contents

0. [How to use these documents](#0-how-to-use-these-documents)
1. [Project overview](#1-project-overview)
2. [Where the project description and the code differ](#2-where-the-project-description-and-the-code-differ)
3. [Prerequisites and technology overview](#3-prerequisites-and-technology-overview)
4. [The four meanings of "session"](#4-the-four-meanings-of-session)
5. [How the project was built, step by step](#5-how-the-project-was-built-step-by-step)
6. [Code walkthrough: backend](#6-code-walkthrough-backend)
7. [Code walkthrough: frontend](#7-code-walkthrough-frontend)
8. [How everything works together](#8-how-everything-works-together)

---

## 0. How to use these documents

| File | Read it when you want to… |
|---|---|
| **COMPLETE_PROJECT_WALKTHROUGH.md** (this file) | learn the whole project from the beginning |
| [FILE_BY_FILE_REFERENCE.md](FILE_BY_FILE_REFERENCE.md) | quickly look up a file, function, or dependency |
| [ARCHITECTURE_AND_NAVIGATION_FLOWS.md](ARCHITECTURE_AND_NAVIGATION_FLOWS.md) | understand the layers and the four navigation methods in depth, with diagrams |
| [CRUD_AND_DATABASE_EXECUTION.md](CRUD_AND_DATABASE_EXECUTION.md) | follow exactly what happens in PostgreSQL on create / read / update / delete |
| [COOKIES_SESSIONS_AND_SECURITY.md](COOKIES_SESSIONS_AND_SECURITY.md) | understand storage, cookies, sessions, IDOR, CSRF, CORS, the Back button |
| [COMMANDS_REFERENCE.md](COMMANDS_REFERENCE.md) | run the app, or find any command (runbook included) |
| [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md) | test, debug (DevTools, VS Code, psql), or fix an error |
| [LEARNING_QUESTIONS_AND_ANSWERS.md](LEARNING_QUESTIONS_AND_ANSWERS.md) | review the questions asked while building it, and what to learn next |

**Viewing the diagrams:** the diagrams are written in **Mermaid**, a text format for diagrams. GitHub shows them as pictures automatically. In VS Code, install the extension **"Markdown Preview Mermaid Support"** and open the preview with **Ctrl+Shift+V**.

**Suggested reading order:** sections 1–4 of this file → ARCHITECTURE_AND_NAVIGATION_FLOWS → run the app with COMMANDS_REFERENCE → sections 5–8 of this file → the rest.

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

Everyday analogies:

- **Method 1** is a parcel with the tracking number printed on the label: anyone holding it can read it.
- **Method 2** is a cafeteria tray that belongs to one queue (tab) and is cleared when you leave.
- **Method 3** is a whiteboard on the family fridge: every tab reads and overwrites the same note.
- **Method 4** is a coat-check ticket: the ticket means nothing by itself, and the attendant's ledger (the database) holds the real information.

### 1.2 The business flow (identical in all four methods) [CODE]

| Step | Page | What happens | API (Methods 1–3) | API (Method 4) |
|---|---|---|---|---|
| 1 | `step1.html` | enter name + email → a record is created | `POST /api/records` | `POST /api/session/record` |
| 2 | `step2.html` | the page greets you by name, you choose `daily` / `weekly` / `monthly` | `GET /api/records/{id}` then `PATCH /api/records/{id}/preference` | `GET /api/session/record` then `PATCH /api/session/record/preference` |
| 3 | `step3.html` | review: name, email, preference, created time | `GET /api/records/{id}/review` | `GET /api/session/record/review` |
| — | `step3.html` | log out (Method 4 only) | — | `POST /api/session/logout` |

### 1.3 What this POC deliberately does **not** contain [CODE]

- **No login, authentication or ownership checks.** These are planned for the next POC [HISTORY]. Methods 1–3 let anyone read any record by id (see COOKIES_SESSIONS_AND_SECURITY.md, IDOR).
- **No automated tests** and no test packages.
- **No "delete record" or "list records" feature.** The only deletion is of **session** rows (logout, and the optional SQL procedure).
- **No migrations tool.** Tables are created by `Base.metadata.create_all()` when the app starts.
- **No CORS configuration.** It isn't needed because one server serves everything (explained in section 3).

---

## 2. Where the project description and the code differ

| Description says | The code actually does | Label |
|---|---|---|
| "Models: database tables and persistence" | `models.py` only **describes** tables. Saving (`db.add`, `db.commit`) happens in `services.py` | [CODE] |
| "Services: business logic, validation and step guards" | Services hold business logic and **step guards**. **Input validation** (name length, email format, allowed preference) happens in `schemas.py` through Pydantic, before the service runs | [CODE] |
| "Backend validates that the user can access the step" | Methods 1–3: the server checks only that the record **exists** (Step 2) and that a preference is **set** (Step 3). It does **not** check *who* is asking. Method 4: the record comes from the user's own session | [CODE] |
| "Backend returns the generated record ID" | True for all four. Method 4's Step 1 page **ignores** the returned id; the cookie carries the session instead | [CODE] |
| "Test files" | none exist | [CODE] |
| CRUD | Create, Read, Update exist for records. **Delete exists only for sessions** | [CODE] |
| "Prefer Windows PowerShell commands" | At the start of development you said PowerShell scripts are blocked on your laptop and you use **Command Prompt**. So the docs give Command Prompt first, plus PowerShell versions that don't run scripts | [HISTORY] |
| Git | Branch is `master`, with only **2 commits** ("First commit", "Backend"). All frontend and Method 4 work is **uncommitted** | [CODE] (`.git/HEAD`, `.git/logs/HEAD`) |
| Extra files | `backend/routers/signed_flow.py`, `frontend/signed-cookie/`, `itsdangerous` package: leftovers of an abandoned variant, not wired in | [CODE] |

---

## 3. Prerequisites and technology overview

Each technology below is explained the same way: **what it is → why it's needed → how it works → how this POC uses it → which file → how it connects.**

### 3.1 Required software and versions

| Software | Version | Source |
|---|---|---|
| Windows + VS Code + Command Prompt terminal | — | [HISTORY] |
| Python | **3.13.15** | `venv/pyvenv.cfg` [CODE] |
| PostgreSQL server + `psql` client | **[UNKNOWN]**: the version isn't recorded in the project | — |
| Git | **[UNKNOWN]**: the version isn't recorded | — |
| A modern browser (Chrome or Edge) with DevTools | — | — |
| Python packages | see `requirements.txt` (FastAPI 0.165.0, Uvicorn 0.54.0, SQLAlchemy 2.1.9, psycopg 3.3.9, Pydantic 2.14.4, python-dotenv 1.2.4, email-validator 2.4.0) | [CODE] |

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
- **Connects to:** `requirements.txt` (recreate the venv anywhere), Uvicorn (installed only inside the venv, which is why `'uvicorn' is not recognized` appears when it isn't activated [HISTORY]).

### 3.4 Packages and dependency management (pip, requirements.txt)
- **What:** `pip` installs packages from PyPI. `requirements.txt` lists exact versions.
- **Why:** anyone can recreate the same environment with `pip install -r requirements.txt`.
- **How:** `pip freeze > requirements.txt` writes everything installed, *including dependencies of dependencies*. That's why the file has 26 lines although you installed about 6 packages.
- **Extras:** `uvicorn[standard]` and `psycopg[binary]` install optional add-ons. In the frozen file they appear as separate packages (`watchfiles`, `httptools`, `websockets`, `psycopg-binary`). [CODE]

### 3.5 HTTP and HTTPS
- **What:** the language browsers and servers speak. A **request** has a **method** (GET, POST, PATCH…), a **path** (`/api/records/7`), **headers** (`Content-Type`, `Cookie`…) and an optional **body** (JSON). A **response** has a **status code** (200, 201, 204, 401, 404, 409, 422, 500), headers (`Set-Cookie`, `content-type`) and a body.
- **HTTPS** is HTTP encrypted with TLS. This POC runs on plain `http://127.0.0.1:8000` because it's local. In production it must be HTTPS, which is why the cookie has `secure=False` with the comment "must be True in production". [CODE]
- **Status codes used in this POC [CODE]:**

| Code | Meaning | Produced by |
|---|---|---|
| 200 | OK | successful GET/PATCH |
| 201 | Created | `POST /api/records`, `POST /api/session/record` (`status_code=201`) |
| 204 | No Content | `POST /api/session/logout` |
| 401 | no valid credentials | `SessionNotFound` → `main.session_not_found` |
| 404 | not found | `RecordNotFound` → `main.record_not_found`, or no matching route/file |
| 405 | method not allowed | right path, wrong method [INFERRED] |
| 409 | conflict with current state | `StepNotAllowed` → `main.step_not_allowed` |
| 422 | invalid input | FastAPI/Pydantic validation (`schemas.py`, `record_id: int`) |
| 500 | server bug | any exception without a handler [INFERRED] |

### 3.6 REST APIs and JSON
- **REST** is a convention: URLs name **resources** (`/api/records/7`) and methods say **what to do** (GET = read, POST = create, PATCH = partly update, DELETE = remove).
- **JSON** is the text format for data: `{"name": "Rana", "email": "rana@example.com"}`.
- **In this POC:** the routers define the REST endpoints. `schemas.py` defines the JSON shapes. `api.js` sends and parses JSON.
- **Note:** logout is `POST /api/session/logout` (an action, not a resource). That's a common, practical choice: it changes state, so it must not be a GET. [CODE]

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
- **In this POC:** the existing database **`aiden`**, user **`aiden_user`** (from `.env.example`) [CODE]. Tables `nav_records` and `nav_sessions`. The `nav_` prefix avoids clashes with tables from your previous project in the same database [HISTORY].

### 3.11 Database driver (psycopg 3)
- **What:** the library that actually talks to PostgreSQL over the network.
- **Why:** SQLAlchemy writes SQL, but it needs a driver to send it.
- **How:** chosen by the `+psycopg` part of `DATABASE_URL`. Without it, SQLAlchemy would look for the older `psycopg2`, which isn't installed. [INFERRED]
- **File:** none directly. It's used through `create_engine(DATABASE_URL)` in `database.py`.

### 3.12 SQLAlchemy 2 (ORM)
- **What:** an **ORM** (Object-Relational Mapper): Python classes stand for tables, objects stand for rows.
- **Why:** you write `db.get(NavRecord, 7)` instead of writing SQL by hand, and SQLAlchemy generates SQL suited to PostgreSQL.
- **Key objects:**
  - **Engine** (`database.engine`): connection settings + a **connection pool** (reusable open connections).
  - **Session** (`SessionLocal()` → `db`): one unit of work. It tracks objects you `add` or change and sends everything on `commit()`.
  - **Declarative models** (`NavRecord`, `NavSession`): classes that inherit `Base`.
  - **`Base.metadata.create_all(engine)`** creates missing tables.
- **SQL logging:** `create_engine(..., echo=True)` prints every SQL statement in the Uvicorn terminal. [CODE] This is how you see the real SQL. These docs don't quote SQL that hasn't been observed.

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
- **In this POC:** `start_flow()` sets `nav_session=<random token>` with `HttpOnly`, `SameSite=lax`, `Max-Age=1800`. `current_session()` reads it. `logout()` deletes it. [CODE]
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
- **In this POC:** pages and API share **one origin**, so no CORS is needed. That's why `main.py` has no CORS middleware. [CODE] (Earlier in development the pages ran on port 5500 and CORS *was* needed [HISTORY].)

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

## 5. How the project was built, step by step

This reconstruction comes from **the development conversation** [HISTORY] and is checked against the **current code** [CODE]. Where the two differ (code that changed later), both are mentioned.

> **Git history check [CODE]:** `.git/logs/HEAD` shows only two commits: *"First commit"* (project setup) and *"Backend"* (after Phase 1). Everything from the frontend onwards exists only as uncommitted files. Commit soon: see COMMANDS_REFERENCE.md → Git.

### Step 1: Project initialization
- **What:** created the project folder and a Git repository.
- **Why:** a clean, version-controlled home for the code.
- **History:** the folder was first created inside **OneDrive** (`…\OneDrive - …\Desktop\AI-E\Navigation-POC`). It was moved to **`C:\dev\navigation-poc`**, because OneDrive syncing locks the venv's and `.git`'s many small files and corrupted a venv in a previous project. [HISTORY]
- **Commands:** `mkdir C:\dev\navigation-poc`, then `git init`. The suggested `git init -b main` would have named the branch `main`, but `.git/HEAD` says **`master`** [CODE]. Either works.
- **Then:** `.gitignore` was written **before** the venv existed, so Git never sees the venv's files. [HISTORY] [CODE]
- **Concepts first:** Git repository, `.git` folder (deleting it deletes history but not your files), `.gitignore`.

### Step 2: Creating the folder structure
- **What:** `backend/` (with `routers/`) and `frontend/` (one folder per method + `shared/`).
- **Why:** **layers**: each backend file has one job, so things stay findable as the project grows (see section 8, and the MVC notes in ARCHITECTURE_AND_NAVIGATION_FLOWS.md).
- **Files:** `backend/__init__.py`, `backend/routers/__init__.py` (empty package markers), placeholders for `main.py`, `database.py`, `models.py`, `schemas.py`, `services.py`, `routers/records.py`. [HISTORY]
- **Concept:** Git tracks files, not folders. An empty `frontend/` folder doesn't appear in `git status` until it contains a file. [HISTORY]

### Step 3: Setting up Python
- **What:** checked `python --version` → Python 3.13 (the venv records **3.13.15** [CODE]).
- **Why:** all backend libraries need Python, and the venv is built from it.

### Step 4: Creating the virtual environment
- **Commands:** `python -m venv venv` → `venv\Scripts\activate` → `where python` (the first line must be `…\navigation-poc\venv\Scripts\python.exe`). In VS Code: *Python: Select Interpreter* → `.\venv\Scripts\python.exe`. [HISTORY]
- **Why:** isolates this project's packages.
- **Next step depends on it:** packages must be installed *into* the venv.
- **Concept:** without activation, `pip install` installs into the **global** Python, not the project folder. [HISTORY]

### Step 5: Installing dependencies
- **Command:** `pip install fastapi "uvicorn[standard]" sqlalchemy "psycopg[binary]" python-dotenv email-validator`, then `pip freeze > requirements.txt`. [HISTORY]
- **Why each:** FastAPI (framework) · Uvicorn (server) · SQLAlchemy (ORM) · psycopg (PostgreSQL driver) · python-dotenv (`.env`) · email-validator (needed by `EmailStr`).
- **Later:** `itsdangerous` was installed for the signed-cookie variant, which was then dropped. It's still in `requirements.txt`. [CODE]
- **Concept:** commit `requirements.txt` (the shopping list), never `venv/` (the fridge full of groceries).

### Step 6: Configuring PostgreSQL access
- **What:** created `.env` (real `DATABASE_URL`) and `.env.example` (template). Checked the login with `psql -h localhost -U aiden_user -d aiden`, then `\conninfo` and `\dt`. [HISTORY]
- **Decision:** **reuse the existing database `aiden` and user `aiden_user`** instead of creating new ones. [HISTORY] [CODE: `.env.example`]
- **Concepts:** connection URL parts. **Special characters in a password must be percent-encoded** in the URL (`@` → `%40`). [HISTORY]

### Step 7: "Creating the database"
- **What actually happened:** **no new database was created.** Only **tables** are created, automatically, by `Base.metadata.create_all(bind=engine)` in `main.py` when the app starts. [CODE]
- **Decision:** prefix tables with `nav_` so they can't clash with your previous project's tables in the same `public` schema. `create_all` silently **skips** existing tables and never changes them, so a clash would cause confusing "column does not exist" errors. [HISTORY]

### Step 8: Creating the database models
- **Files:** `backend/database.py` (Engine, `SessionLocal`, `Base`, `get_db`), `backend/models.py` (`NavRecord` first; `NavSession` added in Method 4). [CODE]
- **Why:** SQLAlchemy needs to know the table shapes. `Base` collects them so `create_all` can create them.
- **Concept:** `preference` is the only nullable column, because Step 1 creates the row **before** a preference exists. That `NULL` is exactly what the Step 3 guard checks. [CODE]

### Step 9: Creating request and response schemas
- **File:** `backend/schemas.py`: `RecordCreate`, `PreferenceUpdate`, `RecordOut`. [CODE]
- **Why:** automatic **422** for bad input, and control over exactly which fields leave the server.
- **Concept:** the client must never choose the id, so `RecordCreate` has no `id`. Extra fields such as `"id": 999` are silently ignored by Pydantic's default settings. [HISTORY] [INFERRED]

### Step 10: Implementing services
- **File:** `backend/services.py`: first `create_record`, `get_record` with the exceptions `RecordNotFound` / `StepNotAllowed`; then `set_preference`, `get_review`; later `create_session`, `get_valid_session`, `delete_session`, `SessionNotFound`. [CODE]
- **Why:** business rules in one place, independent of HTTP, and reusable by both routers.

### Step 11: Implementing routers
- **Files:** `backend/routers/records.py` (Methods 1–3), later `backend/routers/session_flow.py` (Method 4). [CODE]
- **Why:** each route maps **method + path → function** and translates HTTP input into service calls.
- **Concept:** route order matters. A specific path like `/latest` must come before `/{record_id}`, or FastAPI tries to read `"latest"` as an int and answers 422. (Not an issue with the current routes.) [HISTORY]

### Step 12: Wiring everything in `main.py`
- **History of `main.py`** [HISTORY]:
  1. Created with `create_all`, the `app`, and a `/api/health` test route.
  2. `include_router(records.router)` added.
  3. Exception handlers added: `RecordNotFound` was first showing up as a **500** until a handler turned it into **404**.
  4. `CORSMiddleware` added, while the pages ran on port 5500.
  5. `include_router(session_flow.router)` + the `SessionNotFound` → 401 handler.
  6. `allow_credentials=True` added for cookies across origins.
  7. `StaticFiles` mount added ("Option B").
  8. **Simplification:** CORS and `/api/health` removed, docstring added.
- **Current state:** see section 6.7. [CODE]

### Step 13: Serving the HTML pages through FastAPI
- **History:** pages were first served by a second server on port **5500** (VS Code Live Server was discussed; `python -m http.server 5500 --bind 127.0.0.1 --directory frontend` was used). That made pages and API **different origins** and required CORS. Later `app.mount("/", StaticFiles(...))` let Uvicorn serve everything, and the second server was dropped. [HISTORY]
- **Current:** one server, `http://127.0.0.1:8000/`. [CODE]

### Step 14: The shared `api.js` helper
- **What:** `apiRequest()` wraps `fetch`, checks `response.ok`, and turns failures into `Error` objects with `.status`. [CODE]
- **History:** it first had `API_BASE = "http://127.0.0.1:8000"`, then `credentials: "include"` (for cookies across origins), then a port-based `API_BASE` switch. All of this was removed in the simplification, because one origin needs none of it. [HISTORY]

### Step 15: The query-parameter implementation (Method 1)
- `query-param/step1.html` → `step2.html` (+ client guard) → `step3.html` (+ guard). The id is passed in every URL. [CODE]
- **Built first** because it's the simplest and the others are copies with small changes.

### Step 16: The sessionStorage implementation (Method 2)
- Copied the Method 1 pages. Changed only the lines that **write** (`sessionStorage.setItem`) and **read** (`sessionStorage.getItem`) the id. Navigation URLs became plain `step2.html` / `step3.html`. [HISTORY] [CODE]
- **Lesson:** the **API calls did not change at all**.

### Step 17: The localStorage implementation (Method 3)
- Copied the Method 2 pages and replaced `sessionStorage` with `localStorage`. (The pages were created a little later than the concept was taught.) [HISTORY] [CODE]

### Step 18: The cookie + server-session implementation (Method 4)
- **Backend:** `NavSession` model → `create_session` / `get_valid_session` → `session_flow.py` with `start_flow` (`set_cookie`), the `current_session` dependency, three cookie-based routes → `delete_session` + `logout`. [CODE]
- **Frontend:** `cookie-session/` pages that store and read **no id**. They just call `/api/session/...`. [CODE]

### Step 19: Step guards
- **Client guards** (convenience): the `/^\d+$/` id check + redirect on 404/409 (Methods 1–3), and redirect on 401/409 (Method 4). All redirects use `location.replace` so the Back button doesn't trap users. [CODE]
- **Server guards** (enforcement): `get_record` → 404, `get_review` → 409, `get_valid_session` → 401. [CODE]

### Step 20: Logout and expiry
- **Expiry:** `expires_at = now + 30 min` in the row (checked by the server) and `Max-Age=1800` on the cookie (obeyed by the browser). [CODE]
- **Logout:** `POST /api/session/logout` → `delete_session` deletes the **session row only** (never the record) + `delete_cookie`. [CODE]
- **Cleanup:** `backend/sql/procedures.sql` → `CALL nav_delete_expired_sessions();` removes expired rows. Optional and manual. [CODE]

### Step 21: The debug panel
- **Files:** `shared/debug.js` + `.debug-panel` style in `shared/style.css`, loaded by every page. [CODE]
- **Why:** compare the methods at a glance: how you arrived (`navigate`/`reload`/`back_forward`), URL, storage contents, cookies visible to JavaScript, history length.

### Step 22: Testing and fixing issues [HISTORY]

| Problem found | Cause | Fix |
|---|---|---|
| Folder inside OneDrive | sync locks/corrupts venv & `.git` | moved to `C:\dev\navigation-poc` |
| `RecordNotFound` showed as **500** | no exception handler | handlers in `main.py` (404/409/401) |
| CORS error from the `:5500` page | different origin | `CORSMiddleware` (later removed with one-origin hosting) |
| `'uvicorn' is not recognized…` [RUNTIME] | venv not activated in that terminal | `venv\Scripts\activate` |
| **Back after logout showed personal data** | page restored from the back/forward cache without running scripts | `pageshow` handler → `location.reload()` in `cookie-session/step2.html` and `step3.html` |
| Two tabs in Method 3/4 overwrite each other | one shared storage / one cookie per browser | documented as a property of those methods |
| "Cannot reach the server. Is Uvicorn running?" on cookie-session Step 1 [RUNTIME] | after simplification, a page still opened from the old `:5500` origin sent API calls to the stopped server (most likely cause; the address bar wasn't confirmed) | open pages from `http://127.0.0.1:8000/` |
| Expired session rows accumulate | nobody deletes them | `procedures.sql` cleanup procedure |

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
| `load_dotenv()` | finds `.env` (searching upward from this file's folder) and loads each line as an environment variable [INFERRED: python-dotenv's documented search] | so `os.getenv` sees `DATABASE_URL` |
| `DATABASE_URL = os.getenv(...)` + `if not …: raise RuntimeError` | **fail fast** with a clear message if `.env` is missing | otherwise a cryptic error later |
| `engine = create_engine(DATABASE_URL, echo=True)` | creates the Engine. **Lazy:** it doesn't connect yet. `echo=True` logs SQL | one Engine for the whole app; its connection pool reuses expensive connections |
| `SessionLocal = sessionmaker(bind=engine)` | a **factory**: each `SessionLocal()` is a new DB session tied to the engine | one DB session per request |
| `class Base(DeclarativeBase): pass` | the parent class of all models. Defining a subclass of `Base` **registers** its table in `Base.metadata` | `create_all` reads `Base.metadata` |
| `get_db()` | a **generator dependency**: FastAPI runs the code up to `yield` before the route, gives `db` to the route, and runs `finally: db.close()` **after the response, even on errors** | returns the connection to the pool. Without it, connections leak |

- **Called by:** `main.py` (imports `Base`, `engine`). `models.py` (imports `Base`). `records.py` / `session_flow.py` (use `Depends(get_db)`).
- **Talks to:** `.env` (file), PostgreSQL (through psycopg, on first use).
- **Uncommitted work is rolled back** when the session closes without `commit()`. [INFERRED: SQLAlchemy default] That's why every service function that writes calls `db.commit()`.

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
- `primary_key=True` on an `int` makes PostgreSQL **generate** the numbers (1, 2, 3…). Exactly how (SERIAL or IDENTITY) is **[UNKNOWN]**; check with `\d nav_records`.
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
- **`@router.post("")`:** the empty string means exactly `/api/records`. Using `"/"` would create `/api/records/` and cause redirect confusion. [HISTORY]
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
- **Two commits:** the record and the session are saved in two separate transactions. If the second failed, a record without a session would remain. That's acceptable for a POC; real apps use one transaction. [CODE] [HISTORY]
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
- **One DB session per request:** the route and `current_session` both ask for `get_db`, and FastAPI calls it **once per request** and shares the result. [INFERRED: FastAPI's documented dependency caching]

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
- **`delete_cookie`** sends a `Set-Cookie` that expires the cookie immediately. [INFERRED: Starlette behaviour; visible in DevTools]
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

1. Python imports `backend.main`. Its imports load `backend.models`, which imports `backend.database`. That runs `load_dotenv()`, reads `DATABASE_URL` and creates the `engine`. [CODE]
2. Importing `models` **defines** `NavRecord` and `NavSession`, which registers both tables in `Base.metadata`. That's why `from backend import models  # noqa: F401` exists even though `main.py` never uses the name `models`.
3. `Base.metadata.create_all(bind=engine)` opens the **first real connection** and creates any missing table. If PostgreSQL is down or the password is wrong, **start-up fails here**. [INFERRED]
4. `app = FastAPI(...)` creates the application, and FastAPI registers `/docs` and `/openapi.json`. [INFERRED]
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
This stores a small program **inside PostgreSQL**. `CREATE OR REPLACE` makes the file safe to run again. Run it with `CALL nav_delete_expired_sessions();`. **No Python code calls it.** [CODE] Whether it exists in your database is **[UNKNOWN]**.

### 6.9 `backend/routers/signed_flow.py` (leftover)
Defines `/api/signed/...` routes using Starlette's `request.session`. It is **not imported by `main.py`**, so these routes don't exist at runtime. [CODE] Safe to delete.

---

## 7. Code walkthrough: frontend

### 7.1 How pages are found (frontend file-based routing)
`StaticFiles` maps **URL path → file in `frontend/`**:
`http://127.0.0.1:8000/query-param/step2.html?id=7` → `frontend/query-param/step2.html`.
The `?id=7` part is **ignored by the server**; only the page's JavaScript reads it. [CODE] [INFERRED]

All links and script paths are **relative** (`step2.html`, `../shared/api.js`). They're resolved from the current page's folder, so they keep working no matter where the site is hosted.

### 7.2 `frontend/index.html`
A start page with an ordered list (`<ol>`) of four links, one per method's `step1.html`. It loads `shared/style.css` in `<head>` and `shared/debug.js` before `</body>`. No API calls. [CODE]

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
- `document.cookie` shows only cookies **not** marked HttpOnly. The `nav_session` cookie is HttpOnly, so it **never** appears here, even while it's being sent. [CODE] [INFERRED]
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
`loadReview()` calls `GET /api/records/${id}/review`, fills the `<dd>` elements with `textContent`, converts `created_at` with `new Date(...).toLocaleString()` (your local time format), and un-hides `#summary`. On error: **404 → `replace("step1.html")`, 409 → `replace(\`step2.html?id=${id}\`)`**. [CODE]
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

`setItem` stores **strings**: `7` becomes `"7"`, which is why the same regex guard works. `getItem` returns `null` when nothing is stored. **Nothing in the project ever calls `removeItem`** [CODE], so a stored id stays until it's overwritten by the next Step 1, or cleared by the browser.

### 7.8 Method 4 pages (`cookie-session/`)

**step1:** `await apiRequest("/api/session/record", "POST", { name, email });` then `location.assign("step2.html")`. The returned record **is not stored**. The response's `Set-Cookie` header did the important work (the browser stores the cookie automatically). [CODE]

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
When the browser shows a page from its back/forward cache, **the page's scripts don't run again**, so the guard would be skipped. After logout, pressing Back could then show your name and email again. This handler forces a real reload, so the guard asks the server, which answers 401 and sends you to Step 1. [CODE] [HISTORY: found by experiment, then fixed]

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

