# Navigation POC

A small learning project that builds **the same three-step web flow four times**. Each version carries the record id from page to page in a **different way**, so the four techniques can be compared side by side.

**The flow:** Step 1 *register* (name + email) → Step 2 *choose a newsletter preference* (daily / weekly / monthly) → Step 3 *review*.

## The four methods

| # | Method | Where the record id lives | Folder |
|---|---|---|---|
| 1 | Query parameter | in the URL: `step2.html?id=7` | `frontend/query-param/` |
| 2 | sessionStorage | in the browser, one tab only | `frontend/session-storage/` |
| 3 | localStorage | in the browser, shared by all tabs, permanent | `frontend/local-storage/` |
| 4 | Cookie + server session | in PostgreSQL. The browser only holds a random token in an HttpOnly cookie | `frontend/cookie-session/` |

Methods 1–3 use the same API (`/api/records/...`). Method 4 uses `/api/session/...`, where the server finds the record from the cookie, so no id is ever sent.

## Tech stack

- **Backend:** Python 3.13, FastAPI, Uvicorn, SQLAlchemy 2, psycopg 3, Pydantic, python-dotenv
- **Database:** PostgreSQL (tables `nav_records`, `nav_sessions`, created automatically at start-up)
- **Frontend:** plain HTML, CSS and JavaScript (`fetch`), with no framework
- **One server:** Uvicorn serves both the pages and the API at `http://127.0.0.1:8000/`

## Quick start (Windows, Command Prompt)

You need Python 3.13, Git and a running PostgreSQL server with a database and user you can log in with.

```
git clone https://github.com/Lakshay-Bhati-Aiden/Navigation-POC.git
cd Navigation-POC
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Open `.env` and set `DATABASE_URL` to your own database (`postgresql+psycopg://USER:PASSWORD@localhost:5432/DATABASE`). If the password contains special characters, percent-encode them (for example `@` becomes `%40`). Then start the app:

```
uvicorn backend.main:app --reload --reload-dir backend
```

| Open | URL |
|---|---|
| Start page (links to all four methods) | http://127.0.0.1:8000/ |
| Interactive API docs | http://127.0.0.1:8000/docs |

Use `127.0.0.1` rather than `localhost`. Browsers treat them as different sites, so storage and cookies wouldn't carry over.
Full runbook, PowerShell variants and troubleshooting: [docs/COMMANDS_REFERENCE.md](docs/COMMANDS_REFERENCE.md).

## Project structure

```
backend/
  main.py            app wiring: tables, error → status codes, routers, serves the pages
  database.py        database connection, sessions, get_db
  models.py          tables: NavRecord (nav_records), NavSession (nav_sessions)
  schemas.py         request/response shapes and validation (Pydantic)
  services.py        business rules, step guards, session logic
  routers/
    records.py       API for Methods 1–3   (/api/records/...)
    session_flow.py  API for Method 4      (/api/session/...)
  sql/procedures.sql optional: procedure that deletes expired sessions
frontend/
  index.html         start page
  shared/            api.js (fetch helper), debug.js (debug panel), style.css
  query-param/ · session-storage/ · local-storage/ · cookie-session/   step1–3.html each
docs/                full documentation (see below)
```

## API endpoints

| Method 1–3 | Method 4 | Purpose |
|---|---|---|
| `POST /api/records` | `POST /api/session/record` (also sets the cookie) | Step 1: create the record |
| `GET /api/records/{record_id}` | `GET /api/session/record` | Step 2: load the record |
| `PATCH /api/records/{record_id}/preference` | `PATCH /api/session/record/preference` | Step 2: save the preference |
| `GET /api/records/{record_id}/review` | `GET /api/session/record/review` | Step 3: review (409 until a preference is saved) |
| — | `POST /api/session/logout` | delete the session and the cookie (the record is kept) |

## Documentation

All documentation lives in [`docs/`](docs/) and is based on the actual code. Diagrams are written in Mermaid; GitHub shows them as pictures.

| Document | Purpose | Read it when you want to… |
|---|---|---|
| **[COMPLETE_PROJECT_WALKTHROUGH.md](docs/COMPLETE_PROJECT_WALKTHROUGH.md)**: *start here* | The main learning guide: overview, every technology explained simply, the four meanings of "session", how the project was built step by step, and a block-by-block explanation of every file | learn the whole project from the beginning |
| [FILE_BY_FILE_REFERENCE.md](docs/FILE_BY_FILE_REFERENCE.md) | Inventory of every file: purpose, functions and classes, what it depends on, what depends on it, and what breaks if it changes | look up a file or function quickly |
| [ARCHITECTURE_AND_NAVIGATION_FLOWS.md](docs/ARCHITECTURE_AND_NAVIGATION_FLOWS.md) | The layered architecture (routers, schemas, services, models) and an in-depth comparison of the four methods, with a sequence diagram for each | understand how the parts fit together and how each method carries the id |
| [CRUD_AND_DATABASE_EXECUTION.md](docs/CRUD_AND_DATABASE_EXECUTION.md) | Every create / read / update / delete traced from the button click to PostgreSQL, where transactions commit, and the entity-relationship diagram | follow exactly what happens in the database |
| [COOKIES_SESSIONS_AND_SECURITY.md](docs/COOKIES_SESSIONS_AND_SECURITY.md) | Browser storage, cookies and their attributes, the server-side session lifecycle, IDOR, client vs. server guards, CSRF, CORS, origin vs. site, the Back button | understand the security side and the cookie session in depth |
| [COMMANDS_REFERENCE.md](docs/COMMANDS_REFERENCE.md) | A runbook to get the app running, plus every command (Python, venv, pip, psql, Uvicorn, curl, Git), Command Prompt first with PowerShell variants | run the app or find a command |
| [TESTING_AND_TROUBLESHOOTING.md](docs/TESTING_AND_TROUBLESHOOTING.md) | Using DevTools, the VS Code debugger and psql, one debugging exercise per method, 18 manual tests with expected results, and fixes for common errors | test, debug, or fix an error |
| [LEARNING_QUESTIONS_AND_ANSWERS.md](docs/LEARNING_QUESTIONS_AND_ANSWERS.md) | The questions asked while building the project, with answers tied to the code, a 30-question self-test, and what to learn next | review, prepare to explain the project, or plan next steps |

## This is a learning project, not production code

Some gaps are **intentional**, so the methods can be compared:

- **No authentication or ownership checks.** In Methods 1–3 anyone can read or update any record by its id (`/api/records/{id}`). This is the IDOR problem the project demonstrates. Method 4 avoids it by taking the record from the user's own session.
- The session cookie has `secure=False` so it works on local `http://`. In production it must be `True`, served over HTTPS.
- No CSRF tokens, no rate limiting, no automated tests yet.

See [docs/COOKIES_SESSIONS_AND_SECURITY.md](docs/COOKIES_SESSIONS_AND_SECURITY.md) for what a production version would need.
