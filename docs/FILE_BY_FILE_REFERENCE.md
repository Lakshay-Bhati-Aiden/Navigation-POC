# File-by-File Reference: Navigation POC

A quick-lookup reference for **every file** in the project: what it is, what it contains, what it depends on, and what depends on it.
For the slow, beginner-friendly explanation of the code, read [COMPLETE_PROJECT_WALKTHROUGH.md](COMPLETE_PROJECT_WALKTHROUGH.md).

> **How to read the labels used in all these documents**
>
> | Label | Meaning |
> |---|---|
> | **[CODE]** | Verified by reading the source file. |
> | **[RUNTIME]** | Observed while the app was running (reported during development, or visible as files the running app produced). |
> | **[INFERRED]** | Follows from documented behaviour of a library or the browser, but was not observed in this project. |
> | **[UNKNOWN]** | Cannot be determined from the files. |
>
> Snapshot: the project as it was on 28 Nov 2026 in `C:\dev\navigation-poc`.

---

## 1. Project tree

```
navigation-poc/
├── .env                         secrets (DATABASE_URL); git-ignored; not read for these docs
├── .env.example                 sanitized template of .env
├── .gitignore                   files Git must never track
├── requirements.txt             exact Python package versions (pip freeze)
├── backend/
│   ├── __init__.py              empty: marks "backend" as a Python package
│   ├── main.py                  application wiring (entry point for Uvicorn)
│   ├── database.py              engine, SessionLocal, Base, get_db
│   ├── models.py                tables: NavRecord, NavSession
│   ├── schemas.py               JSON shapes: RecordCreate, PreferenceUpdate, RecordOut
│   ├── services.py              business rules, step guards, session logic, all DB writes
│   ├── routers/
│   │   ├── __init__.py          empty: marks "routers" as a package
│   │   ├── records.py           Methods 1–3 API: /api/records/...
│   │   ├── session_flow.py      Method 4 API: /api/session/...
│   │   └── signed_flow.py       LEFTOVER: not imported anywhere (see section 7)
│   └── sql/
│       └── procedures.sql       optional stored procedure: delete expired sessions
├── frontend/
│   ├── index.html               start page with links to the four methods
│   ├── shared/
│   │   ├── api.js               apiRequest(): the only place that calls fetch()
│   │   ├── debug.js             debug panel shown at the bottom of every page
│   │   └── style.css            shared styling
│   ├── query-param/             Method 1: step1.html, step2.html, step3.html
│   ├── session-storage/         Method 2: step1.html, step2.html, step3.html
│   ├── local-storage/           Method 3: step1.html, step2.html, step3.html
│   ├── cookie-session/          Method 4: step1.html, step2.html, step3.html
│   └── signed-cookie/           LEFTOVER: not linked from index.html (see section 7)
├── Claude outputs/
│   └── navigation-flow-diagrams.html   diagram page saved by the Claude app; not part of the app
├── docs/                        these documentation files
├── venv/                        virtual environment (Python 3.13.15); git-ignored
└── .git/                        Git repository data
```

Python caches (`__pycache__/`) also appear inside `backend/` and `backend/routers/` after the app has run. **[RUNTIME]** Their file names contain `cpython-313`, which is evidence that Python 3.13 imported these modules.

---

## 2. Inventory at a glance

| Relative path | Type | Category | One-line purpose |
|---|---|---|---|
| `.env` | text (KEY=value) | configuration (secret) | Holds the real `DATABASE_URL`. Never committed. |
| `.env.example` | text | configuration (template) | Shows which settings `.env` needs, with fake values. |
| `.gitignore` | text | Git configuration | Keeps `venv/`, `.env`, `__pycache__/`, `*.dump` out of Git. |
| `requirements.txt` | text | dependency list | Exact package versions to recreate the venv. |
| `backend/__init__.py` | Python (empty) | package marker | Lets `backend.main`, `backend.services`... be imported. |
| `backend/main.py` | Python | main application | Creates the FastAPI `app`, error handlers, routers, static file serving. |
| `backend/database.py` | Python | database configuration | Connection engine, DB-session factory, `Base`, `get_db()`. |
| `backend/models.py` | Python | models | Table definitions `nav_records` and `nav_sessions`. |
| `backend/schemas.py` | Python | schemas | Validation and shape of request/response JSON. |
| `backend/services.py` | Python | services | Business rules, step guards, session handling, all database reads/writes. |
| `backend/routers/__init__.py` | Python (empty) | package marker | Lets `backend.routers.records` be imported. |
| `backend/routers/records.py` | Python | router | Endpoints for Methods 1–3 (id in the URL path). |
| `backend/routers/session_flow.py` | Python | router | Endpoints for Method 4 (record found via the session cookie). |
| `backend/routers/signed_flow.py` | Python | router (unused) | Leftover from an abandoned variant. Not loaded. |
| `backend/sql/procedures.sql` | SQL | database script | Defines `nav_delete_expired_sessions()`. Run manually with psql. |
| `frontend/index.html` | HTML | page | Start page: links to the four Step 1 pages. |
| `frontend/shared/api.js` | JavaScript | shared script | `apiRequest()` + `readErrorMessage()`: all API calls go through here. |
| `frontend/shared/debug.js` | JavaScript | shared script | `renderDebugPanel()`: shows navigation type, URL, storage, cookies, history length. |
| `frontend/shared/style.css` | CSS | stylesheet | Layout and the look of the debug panel. |
| `frontend/query-param/step1–3.html` | HTML + inline JS | Method 1 pages | Carry the id in the URL (`?id=7`). |
| `frontend/session-storage/step1–3.html` | HTML + inline JS | Method 2 pages | Keep the id in `sessionStorage`. |
| `frontend/local-storage/step1–3.html` | HTML + inline JS | Method 3 pages | Keep the id in `localStorage`. |
| `frontend/cookie-session/step1–3.html` | HTML + inline JS | Method 4 pages | Keep **no** id; the server uses the `nav_session` cookie. |
| `frontend/signed-cookie/step1–3.html` | HTML + inline JS | pages (unused) | Leftover from the abandoned variant. They call `/api/signed/...`, which no longer exists. |
| `Claude outputs/navigation-flow-diagrams.html` | HTML | generated document | Rendered sequence diagrams. Not part of the application. |

### By category

| Category | Files |
|---|---|
| Backend | everything under `backend/` |
| Frontend | everything under `frontend/` |
| HTML pages | `index.html` + 12 step pages (+ 3 unused in `signed-cookie/`) |
| JavaScript | `shared/api.js`, `shared/debug.js`, plus one inline `<script>` per step page |
| CSS | `shared/style.css` |
| Models | `backend/models.py` |
| Schemas | `backend/schemas.py` |
| Services | `backend/services.py` |
| Routers | `backend/routers/records.py`, `backend/routers/session_flow.py` |
| Database configuration | `backend/database.py`, `.env` (`DATABASE_URL`) |
| Main application | `backend/main.py` |
| Environment / configuration | `.env`, `.env.example`, `.gitignore` |
| Dependencies | `requirements.txt` (and the installed packages in `venv/`) |
| Database scripts | `backend/sql/procedures.sql` |
| **Test files** | **None exist. [CODE]** No `tests/` folder, no `test_*.py`, and `pytest` is not in `requirements.txt`. |
| Documentation | `docs/` (these files). There is **no `README.md`** yet. |

---

## 3. Dependency maps

### 3.1 Backend imports (who imports whom) [CODE]

```mermaid
flowchart LR
    main["main.py"] --> models["models.py"]
    main --> services["services.py"]
    main --> database["database.py"]
    main --> records["routers/records.py"]
    main --> session_flow["routers/session_flow.py"]
    models --> database
    services --> models
    services --> schemas["schemas.py"]
    records --> services
    records --> database
    records --> schemas
    session_flow --> services
    session_flow --> database
    session_flow --> models
    session_flow --> schemas
    database --> env[".env (via python-dotenv)"]
```

Each arrow means **"imports something from"**. For example, `records.py → services.py` means `records.py` contains `from backend import services`.
Notice that **nothing imports `main.py`** except Uvicorn itself (`uvicorn backend.main:app`), and **`schemas.py` imports nothing from the project**: it only uses Pydantic.

### 3.2 Frontend: which page loads which shared file and calls which endpoint [CODE]

| Page | Loads | Calls (via `apiRequest`) |
|---|---|---|
| `index.html` | `shared/style.css`, `shared/debug.js` | nothing |
| `query-param/step1.html`, `session-storage/step1.html`, `local-storage/step1.html` | `../shared/style.css`, `../shared/api.js`, `../shared/debug.js` | `POST /api/records` |
| `query-param/step2.html`, `session-storage/step2.html`, `local-storage/step2.html` | same three | `GET /api/records/{id}`, `PATCH /api/records/{id}/preference` |
| `query-param/step3.html`, `session-storage/step3.html`, `local-storage/step3.html` | same three | `GET /api/records/{id}/review` |
| `cookie-session/step1.html` | same three | `POST /api/session/record` |
| `cookie-session/step2.html` | same three | `GET /api/session/record`, `PATCH /api/session/record/preference` |
| `cookie-session/step3.html` | same three | `GET /api/session/record/review`, `POST /api/session/logout` |

All pages, including the HTML, CSS and JS files themselves, are **served by the same Uvicorn process**, through the `StaticFiles` mount in `main.py`. **[CODE]**

---

## 4. File reference cards

### 4.1 Configuration and dependency files

#### `.env` (git-ignored)
- **Purpose:** holds `DATABASE_URL`, which includes the database password.
- **Read by:** `backend/database.py` → `load_dotenv()` then `os.getenv("DATABASE_URL")`. **[CODE]**
- **Contents:** **[UNKNOWN]**. Not opened for this documentation, on purpose. Its size grew after the abandoned signed-cookie step, so it probably also contains an unused `SESSION_SECRET` line. **[INFERRED]**
- **If missing:** the app stops at start-up with `RuntimeError: DATABASE_URL is not set. Did you create .env?` (raised in `database.py`). **[CODE]**

#### `.env.example`
```
# Copy this file to .env and fill in real values
DATABASE_URL=postgresql+psycopg://aiden_user:CHANGE_ME@localhost:5432/aiden
```
- **Purpose:** a committed template that shows which settings are needed, without real secrets. **[CODE]**
- **URL parts:** `postgresql` (dialect) + `psycopg` (driver, psycopg 3) · `aiden_user` (database user) · `CHANGE_ME` (password placeholder) · `localhost:5432` (host:port) · `aiden` (database name).

#### `.gitignore`
Ignores `venv/`, `.env`, `__pycache__/`, `*.dump`. **[CODE]**
**Not ignored:** `Claude outputs/` (a 2.2 MB HTML file). It will be committed by `git add .` unless you delete it or add it to `.gitignore`. **[CODE]**

#### `requirements.txt` (pip freeze output) [CODE]

| Package | Version | Why it is here |
|---|---|---|
| `fastapi` | 0.165.0 | Web framework: routing, validation, `/docs` |
| `starlette` | 1.10.0 | Toolkit underneath FastAPI (requests, responses, `StaticFiles`, cookies) |
| `pydantic`, `pydantic_core` | 2.14.4 / 2.50.5 | Data validation used by `schemas.py` |
| `email-validator`, `dnspython`, `idna` | 2.4.0 / 2.9.2 / 3.20 | Needed by Pydantic's `EmailStr` |
| `uvicorn` | 0.54.0 | The ASGI server that runs the app |
| `watchfiles` | 1.3.0 | Lets `--reload` notice file changes |
| `httptools`, `websockets`, `PyYAML`, `h11`, `click` | various | Uvicorn's HTTP parsing / extras / CLI |
| `SQLAlchemy` | 2.1.9 | ORM: Python classes ↔ tables |
| `psycopg`, `psycopg-binary` | 3.3.9 | PostgreSQL driver used by SQLAlchemy |
| `python-dotenv` | 1.2.4 | Loads `.env` |
| `anyio`, `typing_extensions`, `typing-inspection`, `annotated-types`, `annotated-doc`, `tzdata` | various | Support libraries pulled in by the above |
| `opentelemetry-api` | 1.45.2 | Pulled in by one of the above packages **[INFERRED]**. Not used by project code **[CODE]** |
| `itsdangerous` | 2.2.0 | **Leftover:** installed for the abandoned signed-cookie variant. Not used by the current code **[CODE]** |

**Not present:** `pytest`, `httpx` (needed for FastAPI's `TestClient`), `jinja2`. **[CODE]**

#### `venv/pyvenv.cfg`
Records the Python that created the venv: **version = 3.13.15**. **[CODE]**

---

### 4.2 Backend files

#### `backend/__init__.py` and `backend/routers/__init__.py`
Empty files. They mark the folders as **packages**, so imports like `from backend.routers import records` work and `uvicorn backend.main:app` can find the app. **[CODE]**
*If removed:* Python 3 usually still imports them as "namespace packages" **[INFERRED]**, but keeping them is clearer and avoids tool confusion.

#### `backend/database.py`

| Name | Kind | What it is |
|---|---|---|
| `DATABASE_URL` | module variable (str) | Read from the environment after `load_dotenv()` |
| `engine` | SQLAlchemy `Engine` | Connection manager + pool. `echo=True` prints every SQL statement |
| `SessionLocal` | `sessionmaker` | Factory: `SessionLocal()` creates a new **DB session** |
| `Base` | class (`DeclarativeBase`) | Parent of all models. Its `Base.metadata` lists every table |
| `get_db()` | generator function | FastAPI dependency: yields one DB session per request and always closes it (`finally`) |

- **Depends on:** `python-dotenv`, `os`, `sqlalchemy`, `.env`.
- **Used by:** `main.py` (`Base`, `engine`), `models.py` (`Base`), `records.py` and `session_flow.py` (`get_db`).
- **If `db.close()` were removed:** connections would leak, and after about 15 requests new requests would wait and then fail (pool exhausted). **[INFERRED]** from SQLAlchemy's default pool size 5 + overflow 10.

#### `backend/models.py`

| Class | Table | Columns |
|---|---|---|
| `NavRecord` | `nav_records` | `id` int **primary key** · `name` `String(100)` NOT NULL · `email` `String(255)` NOT NULL · `preference` `String(20)` **NULL allowed** · `created_at` timezone-aware datetime, `server_default=func.now()` |
| `NavSession` | `nav_sessions` | `token` `String(64)` **primary key** · `record_id` int, **foreign key → `nav_records.id`, `ondelete="CASCADE"`** · `created_at` (like above) · `expires_at` timezone-aware datetime, NOT NULL |

- **Depends on:** `backend.database.Base`, SQLAlchemy.
- **Used by:** `main.py` (import registers the tables), `services.py`, `session_flow.py` (`NavSession` type hint).
- **Important:** models only **describe** tables. Saving and loading happen in `services.py`. **[CODE]**
- **If the import in `main.py` were removed:** `Base.metadata.create_all()` would know no tables, so a **fresh** database would get no tables and every request would fail with "relation does not exist". **[INFERRED]** (Your existing tables would remain, because `create_all` never drops anything.)

#### `backend/schemas.py`

| Name | Kind | Used for | Rules |
|---|---|---|---|
| `Preference` | type alias (`Literal`) | allowed values | exactly `"daily"`, `"weekly"` or `"monthly"` |
| `RecordCreate` | Pydantic model | Step 1 request body | `name`: 1–100 chars after trimming spaces (`str_strip_whitespace=True`) · `email`: valid email (`EmailStr`) |
| `PreferenceUpdate` | Pydantic model | Step 2 request body | `preference`: must be a `Preference` |
| `RecordOut` | Pydantic model | every response that returns a record | `id`, `name`, `email`, `preference` (str or null), `created_at`. `from_attributes=True` lets it read a `NavRecord` object |

- **Used by:** `records.py`, `session_flow.py`, `services.py` (type hint `RecordCreate`).
- **Effect:** invalid bodies are rejected with **422** *before* any router function runs. **[INFERRED]** from FastAPI's documented behaviour, and consistent with the code.

#### `backend/services.py`

| Name | Kind | Input → Output | What it does | Called by |
|---|---|---|---|---|
| `RecordNotFound` | exception | — | "no record with this id" | raised in `get_record`; handled in `main.py` → 404 |
| `StepNotAllowed` | exception | message | "you skipped a step" | raised in `get_review`; handled → 409 |
| `create_record(db, data)` | function | `RecordCreate` → `NavRecord` | `NavRecord(...)`, `db.add`, `db.commit`, `db.refresh` | `records.create_record`, `session_flow.start_flow` |
| `get_record(db, record_id)` | function | int → `NavRecord` | `db.get(NavRecord, record_id)`. Raises `RecordNotFound` if `None` | `records.read_record`, `session_flow.read_my_record`, `set_preference`, `get_review` |
| `set_preference(db, record_id, preference)` | function | → `NavRecord` | `get_record`, set `record.preference`, `db.commit`, `db.refresh` | `records.update_preference`, `session_flow.update_my_preference` |
| `get_review(db, record_id)` | function | → `NavRecord` | `get_record`. Raises `StepNotAllowed` if `preference is None` (**Step 3 guard**) | `records.review_record`, `session_flow.review_my_record` |
| `SESSION_LIFETIME` | constant | — | `timedelta(minutes=30)` | `create_session`, `session_flow.start_flow` (cookie `max_age`) |
| `SessionNotFound` | exception | — | "no valid session for this cookie" | raised in `get_valid_session`; handled → 401 |
| `create_session(db, record_id)` | function | → `NavSession` | random token (`secrets.token_urlsafe(32)`), `expires_at = now(UTC) + 30 min`, `db.add`, `db.commit` | `session_flow.start_flow` |
| `get_valid_session(db, token)` | function | str or None → `NavSession` | no token / unknown token / expired → `SessionNotFound` | `session_flow.current_session` |
| `delete_session(db, token)` | function | → None | if the row exists: `db.delete`, `db.commit` | `session_flow.logout` |

- **Depends on:** `secrets`, `datetime`, SQLAlchemy `Session` (type hint), `models`, `schemas`.
- **Knows nothing about HTTP:** no status codes, no FastAPI imports. **[CODE]**

#### `backend/routers/records.py` (Methods 1–3)

Router prefix: `/api/records` · tag: `records` **[CODE]**

| Function | Method + path | Parameters (and where they come from) | Calls | Success |
|---|---|---|---|---|
| `create_record` | `POST /api/records` | `data: RecordCreate` (JSON body), `db` (`Depends(get_db)`) | `services.create_record` | **201** `RecordOut` |
| `read_record` | `GET /api/records/{record_id}` | `record_id: int` (path), `db` | `services.get_record` | 200 `RecordOut` |
| `update_preference` | `PATCH /api/records/{record_id}/preference` | `record_id` (path), `data: PreferenceUpdate` (body), `db` | `services.set_preference` | 200 `RecordOut` |
| `review_record` | `GET /api/records/{record_id}/review` | `record_id` (path), `db` | `services.get_review` | 200 `RecordOut` |

Note: the router function `create_record` and the service function `services.create_record` share a name but live in different modules. The router one calls the service one.

#### `backend/routers/session_flow.py` (Method 4)

Router prefix: `/api/session` · tag: `cookie session` · `COOKIE_NAME = "nav_session"` **[CODE]**

| Function | Kind | Method + path | Parameters | Calls | Success |
|---|---|---|---|---|---|
| `start_flow` | route | `POST /api/session/record` | `data: RecordCreate`, `response: Response`, `db` | `services.create_record`, `services.create_session`, `response.set_cookie(...)` | **201** `RecordOut` + `Set-Cookie` |
| `current_session` | **dependency** (not a route) | — | `token` from cookie `nav_session` (`Cookie(default=None, alias=COOKIE_NAME)`), `db` | `services.get_valid_session` | returns `NavSession` |
| `read_my_record` | route | `GET /api/session/record` | `user_session` (`Depends(current_session)`), `db` | `services.get_record(db, user_session.record_id)` | 200 |
| `update_my_preference` | route | `PATCH /api/session/record/preference` | `data: PreferenceUpdate`, `user_session`, `db` | `services.set_preference` | 200 |
| `review_my_record` | route | `GET /api/session/record/review` | `user_session`, `db` | `services.get_review` | 200 |
| `logout` | route | `POST /api/session/logout` | `response`, `token` (cookie), `db` | `services.delete_session`, `response.delete_cookie(COOKIE_NAME)` | **204** |

Cookie settings in `set_cookie` **[CODE]**: `max_age = 1800` (30 min), `httponly=True`, `samesite="lax"`, `secure=False` (comment: must be True in production).

#### `backend/main.py` (entry point)

| Line(s) | What happens **[CODE]** |
|---|---|
| imports | FastAPI, `Request`, `JSONResponse`, `StaticFiles`, `models` (registers tables), `services`, `Base`, `engine`, both routers |
| `FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"` | absolute path to `frontend/`, independent of the terminal's current folder |
| `Base.metadata.create_all(bind=engine)` | creates any missing tables **at import time** (never alters or drops) |
| `app = FastAPI(title="Navigation POC")` | the application object Uvicorn runs |
| `record_not_found` | `RecordNotFound` → **404** `{"detail": "Record not found"}` |
| `step_not_allowed` | `StepNotAllowed` → **409** `{"detail": <message>}` |
| `session_not_found` | `SessionNotFound` → **401** `{"detail": "No valid session. Please start again."}` |
| `app.include_router(records.router)`, `app.include_router(session_flow.router)` | attach the API routes |
| `app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")` | serve `frontend/` for every other path. **Must stay last** |

**Not present [CODE]:** no CORS middleware (not needed: one origin), no health route, no authentication, no logging configuration.

#### `backend/sql/procedures.sql`
Defines `PROCEDURE nav_delete_expired_sessions()` → `DELETE FROM nav_sessions WHERE expires_at < now();` **[CODE]**
Not called by any Python code. **[CODE]** Whether it was ever loaded into your database is **[UNKNOWN]**. Check with `\df nav_*` in psql.

---

### 4.3 Frontend files

#### `frontend/shared/api.js`

| Function | Input | Output | Behaviour **[CODE]** |
|---|---|---|---|
| `apiRequest(path, method = "GET", body)` | relative path, HTTP method, optional object | parsed JSON (or `null`) | Builds `fetch` options. Adds `Content-Type: application/json` + `JSON.stringify(body)` only when a body is given. Network failure → `Error("Cannot reach the server. Is Uvicorn running?")`. Non-2xx → `Error` with `.status` |
| `readErrorMessage(data, status)` | parsed body, status | string | Uses `data.detail` (string) or joins Pydantic's list of `msg`s, or `Request failed (status)` |

Used by all 12 step pages. Because paths are relative (`/api/...`), requests go to the **same server** that served the page.

#### `frontend/shared/debug.js`

| Function | Behaviour **[CODE]** |
|---|---|
| `renderDebugPanel(fromPageCache)` | Removes any old panel, then builds an `<aside class="debug-panel">` listing: *Arrived by* (`performance.getEntriesByType("navigation")[0].type`, or "back_forward (restored from page cache)"), *URL*, *Query string*, *sessionStorage*, *localStorage*, *Cookies visible to JS* (`document.cookie`), *History entries in this tab* (`history.length`) |
| `window.addEventListener("pageshow", ...)` | Calls `renderDebugPanel(event.persisted)` on every page show, including Back/Forward restores from the page cache |

Loaded by `index.html` and all 12 step pages. Read-only: it never changes storage or navigation.

#### `frontend/shared/style.css`
`body` layout (system font, 40rem column, centred), block labels, button/link spacing, `dt`/`dd` list styling, `.debug-panel` look (grey background, dashed border, monospace, `word-break: break-all`). **[CODE]**

#### `frontend/index.html`
Ordered list of links: `query-param/step1.html`, `session-storage/step1.html`, `local-storage/step1.html`, `cookie-session/step1.html`. Loads `shared/style.css` and `shared/debug.js`. **[CODE]**

#### Step pages: common HTML elements [CODE]

| Page | Elements |
|---|---|
| every `step1.html` | `<form id="details-form">` with inputs `name` (`required`, `maxlength="100"`) and `email` (`type="email"`, `required`), a submit button, `<p id="message">` |
| every `step2.html` | `<p id="greeting">`, `<form id="preference-form">` with three radio buttons `name="preference"` (`daily` / `weekly` / `monthly`, `required`), submit button, `<p id="message">`, link "Start again" → `step1.html` |
| every `step3.html` | `<dl id="summary" hidden>` with `<dd>` ids `name`, `email`, `preference`, `created`, `<p id="message">`, link "Change preference", link "Start again" |
| `query-param/step3.html` only | the "Change preference" link has `id="change-link"`; its `href` is rebuilt with the id |
| `cookie-session/step3.html` only | `<button id="logout" type="button">Log out</button>` |

#### Step pages: inline script functions [CODE]

| Page group | Step 1 | Step 2 | Step 3 |
|---|---|---|---|
| `query-param/` | unnamed `submit` handler → `apiRequest("/api/records","POST",…)` → `location.assign(\`step2.html?id=${record.id}\`)` | id from `URLSearchParams` → guard → `loadRecord()`; unnamed `submit` handler → PATCH → `location.assign(\`step3.html?id=${id}\`)` | id from `URLSearchParams` → guard → set `change-link` href → `loadReview()` |
| `session-storage/` | … → `sessionStorage.setItem("recordId", record.id)` → `location.assign("step2.html")` | id from `sessionStorage.getItem("recordId")` → guard → `loadRecord()`; submit → PATCH → `location.assign("step3.html")` | id from `sessionStorage` → guard → `loadReview()` |
| `local-storage/` | same with `localStorage` | same with `localStorage` | same with `localStorage` |
| `cookie-session/` | unnamed `submit` handler → `apiRequest("/api/session/record","POST",…)` → `location.assign("step2.html")` | `loadRecord()` (no id); submit → PATCH `/api/session/record/preference`; **`pageshow` handler → `location.reload()` if `event.persisted`** | `loadReview()`; unnamed `click` handler on `#logout` → POST logout → `location.replace("step1.html")`; same `pageshow` handler |

---

## 5. Function-level call graph [CODE]

| Caller (file) | Calls | Callee (file) |
|---|---|---|
| any step page inline script | → | `apiRequest` (`shared/api.js`) |
| `apiRequest` | → | `fetch` (browser), `readErrorMessage` (on error) |
| `pageshow` listener | → | `renderDebugPanel` (`shared/debug.js`) |
| `records.create_record` | → | `services.create_record` |
| `records.read_record` | → | `services.get_record` |
| `records.update_preference` | → | `services.set_preference` → `services.get_record` |
| `records.review_record` | → | `services.get_review` → `services.get_record` |
| `session_flow.start_flow` | → | `services.create_record`, `services.create_session`, `Response.set_cookie` |
| `session_flow.current_session` | → | `services.get_valid_session` |
| `session_flow.read_my_record` | → | `current_session` (dependency), `services.get_record` |
| `session_flow.update_my_preference` | → | `current_session`, `services.set_preference` |
| `session_flow.review_my_record` | → | `current_session`, `services.get_review` |
| `session_flow.logout` | → | `services.delete_session`, `Response.delete_cookie` |
| every route function | → | `database.get_db` (via `Depends`) → `SessionLocal()` |
| FastAPI (on exception) | → | `main.record_not_found` / `main.step_not_allowed` / `main.session_not_found` |

---

## 6. What breaks if you change or remove something

| Change | Effect |
|---|---|
| Delete `.env` | Start-up fails: `RuntimeError: DATABASE_URL is not set...` **[CODE]** |
| Remove an exception handler in `main.py` | That error becomes **500** **[INFERRED]**. The page guards check for 401/404/409, so they would show the error text instead of redirecting **[CODE]** |
| Move `app.mount("/", …)` above `include_router` | The catch-all mount would answer `/api/...` paths first, so the API stops working **[INFERRED]** |
| Remove `<script src="../shared/api.js">` from a page | Console: `ReferenceError: apiRequest is not defined` **[INFERRED]** |
| Remove `debug.js` | Pages still work, just without the panel (404 for the script) **[INFERRED]** |
| Remove `event.preventDefault()` in a submit handler | The browser does a native GET form submission (`step1.html?name=…&email=…`) and the page reloads **[INFERRED]** |
| Change `COOKIE_NAME` | Existing cookies stop matching: users get 401 until they start again **[INFERRED]** |
| Set `echo=False` in `database.py` | Same behaviour, no SQL printed in the log **[CODE]** |

---

## 7. Leftover and non-application files

| Path | What it is | Status |
|---|---|---|
| `backend/routers/signed_flow.py` | Router for an abandoned signed-cookie variant (`/api/signed/...`, uses `request.session`) | **Not imported by `main.py`** **[CODE]**, so its routes don't exist. Safe to delete |
| `frontend/signed-cookie/step1–3.html` | Pages for that variant | **Not linked from `index.html`** **[CODE]**. If opened, their API calls fail (no `/api/signed` routes). Safe to delete |
| `itsdangerous` in `requirements.txt` | Library for that variant | Unused. Can be uninstalled |
| `SESSION_SECRET` in `.env` (probable) | Secret for that variant | **[INFERRED]** from the file size. Unused |
| `Claude outputs/` | Diagram page generated during development | Not part of the app. Not git-ignored |
