# Learning Questions and Answers: Navigation POC

Part A collects the questions and topics from the **development conversation**, organised by subject and answered with this project's code.
Part B is a **self-test**: questions someone might ask you about the POC, with short answers.
Part C lists **what to learn next**, by priority.

> **Where each item comes from**
>
> | Tag | Meaning |
> |---|---|
> | **[ASKED]** | a question you asked during development (wording shortened) |
> | **[CHECK]** | a check question asked to you during development, with your answer |
> | **[TAUGHT]** | a topic explained during development without you asking |
> | **[FROM CODE]** | not discussed; reconstructed from the code for completeness |
>
> Only the development conversation that built this project was available. Nothing here is invented: if a question isn't marked **[ASKED]** or **[CHECK]**, you didn't ask it.

---

# Part A: Questions and topics from development

## Git and project setup

**"Should I create `.gitignore` inside `navigation-poc`?" [ASKED]**
- **Answer:** yes, at the top level, next to `.git`. A `.gitignore` applies to its own folder and everything below it.
- **In the project:** `C:\dev\navigation-poc\.gitignore` ignores `venv/`, `.env`, `__pycache__/`, `*.dump`. [CODE]
- **Example:** `git check-ignore -v .env` prints the rule that ignores `.env`. For `main.py` it prints nothing, because it isn't ignored.

**"If you deleted the `.git` folder, what happens to your files and history?" [CHECK]: your answer: "I don't know"**
- **Answer:** your files stay exactly as they are. **All history disappears**, because `.git` *is* the history (the "photo album" of your project).

**"What will happen to my other POCs inside OneDrive?" [ASKED]**
- **Answer:** nothing happens to them because of this project. If you move one, **don't move its venv** (it contains absolute paths). Copy the project, delete `venv`, recreate it with `pip install -r requirements.txt`, test it, then delete the original. Your database data lives in PostgreSQL, not in the project folder.
- **Why this project is in `C:\dev`:** OneDrive syncing locks and corrupts the many small files in `venv/` and `.git/`.

## Python, venv and packages

**"Unactivated `pip install fastapi`: where does it go?" [CHECK]: your answer: "installs all the dependencies in the folder itself"**
- **Correct answer:** into the **global** Python installation, not the project folder. Which `pip` runs depends on which comes first in `PATH`, and activation puts `venv\Scripts` first.
- **Check it:** `pip -V` shows where pip installs.

**"Why commit `requirements.txt` but ignore `venv/`?" [CHECK]: your answer: "because it has all the libraries we need" (half right)**
- **Full answer:** `requirements.txt` is the small **shopping list**. `venv/` is the large, machine-specific **fridge of groceries**: thousands of files, absolute paths, Windows-specific binaries. It's rebuilt anywhere with `pip install -r requirements.txt`.

**"`'uvicorn' is not recognized…`" [ASKED] (error during development)**
- **Answer:** Command Prompt couldn't find `uvicorn.exe` on `PATH`, because the venv wasn't activated in that terminal. Fix: `venv\Scripts\activate`. Uvicorn is installed **only** in the venv; `python -m http.server` worked anywhere because it's part of every Python installation.

## Database connectivity and SQLAlchemy

**"Let's use the existing database `aiden` and user `aiden_user`." [ASKED] (decision)**
- **Consequence:** tables share the `public` schema with your earlier project, so they're prefixed `nav_`. `create_all` silently **skips** existing tables, so a same-named old table would cause confusing errors.
- **File:** `.env.example`: `postgresql+psycopg://aiden_user:CHANGE_ME@localhost:5432/aiden`. [CODE]

**"If your password were `p@ss`, what would go wrong in `DATABASE_URL`?" [CHECK]: your answer: "@ = %40"**
- **Answer:** correct fix. `@` separates the password from the host, so a second `@` confuses the parser. Percent-encode it in the URL only (`p%40ss`). psql uses the plain password.

**"`create_engine`??" [ASKED]**
- **Answer:** it builds the **Engine**: it knows the dialect (`postgresql`), the driver (`psycopg`) and the address, and it keeps a **connection pool** (like a taxi fleet: connections are reused instead of opened for every request). It's **lazy** (no connection until first use) and **created once** per app.
- **In the project:** `engine = create_engine(DATABASE_URL, echo=True)` in `backend/database.py`. [CODE]

**"If `create_engine` were inside `get_db`, what would you lose?" [CHECK]: your answer: "Idk"**
- **Answer:** the reuse. Every request would build a new engine and pool, open a fresh connection (slow), and leave old pools behind until PostgreSQL's connection limit was reached.

**"`class Base(DeclarativeBase): pass`: what does it do?" [ASKED]**
- **Answer:** it's a **class**, not a function. It's the parent of all models. Defining `class NavRecord(Base)` **registers** the table in `Base.metadata`, which `create_all` reads. `pass` means "nothing to add".
- **Example:** without `import backend.models`, `list(Base.metadata.tables)` is `[]`. With it, the table names appear. That's why `main.py` has `from backend import models  # noqa: F401`. [CODE]

**"Why does `get_db` put `db.close()` in `finally`?" [TAUGHT]**
- **Answer:** `finally` runs even when the route raises an error, so the connection always returns to the pool. Without it, connections leak and requests eventually hang.

## PostgreSQL

**"Does the POC have a stored procedure?" [ASKED]**
- **Answer at the time:** no. All logic is in Python, and the database enforces only constraints (primary key, NOT NULL, VARCHAR length, foreign key, defaults). Later an **optional** procedure was added for cleanup.
- **File:** `backend/sql/procedures.sql` → `nav_delete_expired_sessions()` → `DELETE FROM nav_sessions WHERE expires_at < now();`. Run it with `CALL nav_delete_expired_sessions();`. No Python calls it. [CODE]
- **Trade-off:** logic close to the data, vs. all logic in one language that's easy to test and version.

**"Why `CREATE OR REPLACE` instead of `CREATE`?" [TAUGHT]**
- **Answer:** so the file can be run again (idempotent). Plain `CREATE` fails if the procedure already exists.

## FastAPI, routing and architecture

**"I want to understand MVC in more depth." [ASKED]**
- **Answer:** Model = data + rules (`models.py` + `services.py`). View = presentation (`schemas.py` shapes the JSON; the HTML pages). Controller = handles input and picks the response (`routers/*.py`). `main.py` is the wiring, not M, V or C. Common confusions: `models.py` alone isn't "the Model", and MVC and layers aren't either/or.
- **Test for a "fat controller":** an `if` about *what's allowed* inside a router belongs in `services.py`.

**"Isn't the frontend considered the View?" [ASKED]**
- **Answer:** yes at the **system** level: frontend = view tier, backend = rules + data. **Zoomed in**, Methods 1–3 pages also hold state (the id → a little Model) and decide navigation (a little Controller). Method 4 pages hold almost nothing, so they're closer to a pure View. **The server's Model is always the source of truth.**

**"Why does `get_record` raise `RecordNotFound` instead of `HTTPException(404)`?" [CHECK]: skipped**
- **Answer:** so the service doesn't know about HTTP. `main.py` translates the error once (`record_not_found` → 404), and the same function works from scripts and tests.

**"What happens to `"id": 999` sent in Step 1?" [CHECK]: skipped**
- **Answer:** it's silently ignored. `RecordCreate` has no `id` field. [INFERRED: Pydantic default]

**Route order, 404 vs 405 vs 422 [TAUGHT]**
- A specific path must be declared before `/{record_id}`, or FastAPI tries to read it as an int → 422. 404 means no such route or record, 405 means right path but wrong method, 422 means invalid input.

## Browser navigation, URLs and serving pages

**"Are we creating just 3 pages? Can we cover all the navigation types?" [ASKED]**
- **Answer:** 3 pages per method (12 + `index.html`). "Navigation type" has two meanings:
  - **vehicles** (link, `location.assign`, `location.replace`, form submit, server redirect, Back/Forward, new tab, reload, hash, `pushState`)
  - **where state travels** (URL, sessionStorage, localStorage, cookie + session, and others)
- The vehicles appear inside the four methods. Extra variants were postponed, then dropped for simplicity. The debug panel shows the browser's own label: `navigate` / `reload` / `back_forward`.

**"How is the URL `navigation-poc/frontend/query-param/step1.html`?" [ASKED]**
- **Answer:** a URL path is the file path **relative to the server's root folder**. With the root at `C:\dev`, the URL includes `navigation-poc/frontend/…`. With `StaticFiles` (root = `frontend/`), it's just `/query-param/step1.html`. A `file:///` URL means no server at all, and API calls fail.

**"Can we go live with `python -m http.server 5500 --directory frontend`?" [ASKED]**
- **Answer (then):** yes, with `--bind 127.0.0.1`. It logs every request (frontend file-based routing made visible), but doesn't auto-refresh. Now FastAPI serves the pages, so it isn't needed any more.

**"Why are we using 8000? Shouldn't we be using 5500?" [ASKED]**
- **Answer:** one server (Uvicorn) now serves both pages and API, and 8000 is Uvicorn's default port. 5500 was only the second server's port. Any port works, as long as the pages and API use **the same** one (same origin).

**"Which one do real-world apps use?" [ASKED]**
- **Answer:** neither port. Production uses HTTPS on 443, which is hidden in the URL. Either **one origin** behind a reverse proxy (Nginx/Caddy routes `/api` to the app and serves the files; that's what we simplified to), or **two origins** (`app.` and `api.` subdomains) with CORS, like our earlier 5500/8000 setup.

**Why `location.replace` in guards? [TAUGHT]**
- **Answer:** it replaces the history entry, so Back doesn't return to the refused page and bounce again (a "Back trap"). `location.assign` adds an entry and is used for forward steps. [CODE]

## Query parameters, sessionStorage, localStorage

**Method 1 [TAUGHT]:** `location.assign(\`step2.html?id=${record.id}\`)` and `new URLSearchParams(location.search).get("id")`. Robust and shareable, but visible, editable and leaky (history, logs). Every link must carry the id, which is why `query-param/step3.html` rebuilds `change-link`. [CODE]

**"Aren't we done with session storage?" [ASKED]**
- **Answer:** yes, **Method 2 (sessionStorage)** was finished. Method 4's "session" is something different. There are four meanings: `sessionStorage` (browser tab), user session (`nav_sessions` + cookie), DB session (`get_db`'s `db`) and "session cookie" (a cookie without Max-Age; `nav_session` is *not* one).

**"In Method 3, Alice in tab 1, Bob in tab 2, F5 in Alice's tab: whose name?" [CHECK]: skipped**
- **Answer:** Bob's. One localStorage per origin, so the last writer wins. [CODE] + [INFERRED]

**"Bookmark Method 2's Step 3, reopen it tomorrow?" [CHECK]: skipped**
- **Answer:** Step 1. A new tab has empty sessionStorage, and the URL carries nothing.

## Cookies and server-side sessions

**"Why `nav_sessions` when we already have `nav_records`?" [ASKED]**
- **Answer:** different data (business data vs. temporary login state), different lifetimes (permanent vs. 30 minutes / logout), and one record can have **many** sessions (laptop + phone). It's the standard `users` + `sessions` pattern. A record id can't be the cookie, because it's guessable; the random token needs a table that maps it to the record.

**"What does `document.cookie` show for `nav_session`?" [CHECK]: skipped**
- **Answer:** `""`. It's **HttpOnly**: sent by the browser, invisible to JavaScript.

**"After logout, why does the same token get 401 with curl?" [CHECK]: skipped**
- **Answer:** `delete_session` deleted the row, so `db.get(NavSession, token)` finds nothing. The token was only a reference.

**Signed cookie vs. sessions table [TAUGHT]**
- **Signed cookie:** data inside the cookie, readable but tamper-proof, can't be revoked early. **Table:** an opaque token, revocable, one lookup per request. The signed variant was started, then dropped. Its leftover files are unused. [CODE]

## Security

**IDOR [TAUGHT]**
- `http://127.0.0.1:8000/api/records/1` shows anyone's record. Hiding the id (Methods 2–3) doesn't help. Protection = authentication + ownership checks on the server. Method 4 gets the record from the session, so tampering → 401. [CODE]

**"Authentication and authorization will be covered in the next POC, right?" [ASKED]**
- **Answer:** yes, they're out of scope here. This POC teaches the key idea: only server checks protect data.

**CSRF [TAUGHT]**
- Another site makes your browser send a request carrying your cookie. Here: `SameSite=lax`, POST/PATCH for changes, JSON bodies, and no CORS reduce the risk. There are no CSRF tokens (next POC).

**"Which `curl` status after logout with the copied token?" [CHECK]: skipped** → 401 (row deleted).

## CORS, origin vs. site

**"The log says 200 OK but the Console shows a CORS error: who blocked it?" [CHECK]: skipped**
- **Answer:** the **browser**. The server answered, but the browser refused to give the response to a page from another origin (`:5500`) without an `Access-Control-Allow-Origin` header. CORS doesn't protect the API from `curl`; it protects users' browsers.

**"Why can't `allow_origins` be `"*"` with credentials?" [CHECK]: skipped**
- **Answer:** then any website could send requests with your cookie and read the replies.

**Origin vs site [TAUGHT]:** origin includes the port (storage and CORS). Site and cookies ignore it. So `localhost` vs `127.0.0.1` gives different storage **and** different cookies.

## Debugging

**"Explain the debug file in brief." [ASKED]**
- **Answer:** `shared/debug.js` is a read-only observer. On every `pageshow` it shows: how you arrived, URL, query string, both storages, JS-visible cookies, and history length. It flags pages restored from the back/forward cache. [CODE]

**"When testing cookie-session Step 1, Next gave 'Cannot reach the server. Is Uvicorn running?'" [ASKED]**
- **Answer:** `fetch` received **no response**. After the simplification, `api.js` uses relative paths, so a tab still open from the old `:5500` server (or `file:///`) sends API calls to a server that isn't running. Open pages from `http://127.0.0.1:8000/`. (The likely cause; the address bar wasn't confirmed.)

**"Can you provide the URL?" [ASKED]** → `http://127.0.0.1:8000/` plus `/query-param/step1.html`, `/session-storage/step1.html`, `/local-storage/step1.html`, `/cookie-session/step1.html`, and `/docs`.

**The Back-after-logout bug [TAUGHT]:** experiment 13 showed personal data after logout + Back (a page-cache restore without scripts). Fixed with a `pageshow` → `location.reload()` handler in `cookie-session/step2.html` and `step3.html`. [CODE]

---

# Part B: Self-test (questions someone might ask you)

Try to answer before reading.

| # | Question | Short answer |
|---|---|---|
| 1 | What does Uvicorn do that FastAPI doesn't? | Uvicorn is the server process that listens on the port. FastAPI is the application that handles each request |
| 2 | How does FastAPI know `record_id` comes from the URL? | its name appears in the path template `"/{record_id}"`; `data: RecordCreate` comes from the body because it's a Pydantic model |
| 3 | What is `Depends(get_db)`? | dependency injection: FastAPI calls `get_db`, passes the DB session in, and runs its `finally` after the response |
| 4 | Where is input validated? | `schemas.py` (Pydantic), before the router function runs → 422 |
| 5 | Where are the step rules? | `services.get_record` (record exists), `services.get_review` (preference set), `services.get_valid_session` (Method 4) |
| 6 | How do business errors become status codes? | `@app.exception_handler` functions in `main.py`: 404 / 409 / 401 |
| 7 | When is data actually saved? | at `db.commit()` in `create_record`, `set_preference`, `create_session`, `delete_session` |
| 8 | Who generates the record id? | PostgreSQL, for the integer primary key. `db.refresh` reads it back |
| 9 | Why `db.refresh(record)` after commit? | to load database-generated values (`id`, `created_at`) into the object |
| 10 | What's the difference between `models.py` and `schemas.py`? | table shape vs. message shape. The client can't set `id`, and only `RecordOut` fields leave the server |
| 11 | Why is `preference` nullable? | Step 1 creates the row before a preference exists. NULL is what the Step 3 guard checks |
| 12 | What does `ON DELETE CASCADE` do here? | deleting a record deletes its sessions (only relevant for manual deletes) |
| 13 | Does logout delete the registration? | no. Only the `nav_sessions` row and the cookie |
| 14 | How does the server know which record a Method 4 request is about? | cookie → `current_session` → `get_valid_session` → `user_session.record_id` |
| 15 | Why a random token rather than the id in the cookie? | ids are guessable; tokens from `secrets.token_urlsafe(32)` aren't |
| 16 | What do HttpOnly / SameSite=lax / Secure do? | no JS access / not sent on cross-site background requests / HTTPS only (off here, on in production) |
| 17 | Cookie Max-Age vs `expires_at`? | the browser's timer (user-controllable) vs. the server's rule (authoritative) |
| 18 | Why does `api.js` check `response.ok`? | `fetch` doesn't fail on 404/409/422/500, only when no response arrives |
| 19 | Why does the PATCH request send a `Content-Type` header but GETs don't? | only requests with a body get the JSON header (`if (body !== undefined)`) |
| 20 | Why `location.replace` in guards? | no Back-button trap |
| 21 | What is the back/forward cache, and how is it handled? | the browser restores a page from memory without running scripts. `pageshow` + `event.persisted` → `location.reload()` (Method 4) |
| 22 | Why doesn't this app need CORS? | pages and API share one origin, `http://127.0.0.1:8000` |
| 23 | Why does `app.mount("/", StaticFiles…)` come last? | a mount at `/` matches everything and would swallow `/api/...` |
| 24 | Is Method 2 more secure than Method 1? | no. It's less visible, but equally editable; the API accepts any id (IDOR) |
| 25 | Which methods survive a browser restart? | 1 (via the URL), 3, and 4 (within 30 min). Not 2 |
| 26 | Which methods conflict with two tabs? | 3 and 4 (one shared value / one cookie per browser) |
| 27 | What does `echo=True` do? | prints every SQL statement in the Uvicorn log |
| 28 | How are tables created? | `Base.metadata.create_all(bind=engine)` at start-up. It never alters existing tables |
| 29 | What's in `.env`, and why isn't it in Git? | `DATABASE_URL` with the password. Secrets never go in Git; `.env.example` is the template |
| 30 | What would you change for production? | HTTPS + `secure=True`, authentication + ownership checks, CSRF tokens, hashed tokens, scheduled session cleanup, `echo=False`, one transaction for record + session |

---

# Part C: What to learn next

| Priority | Topic | Why it's useful | Where it appears in this POC |
|---|---|---|---|
| **Beginner** | **HTTP** (methods, status codes, headers) | every interaction here is HTTP | DevTools → Network; `routers/*.py` status codes |
| | **REST API design** | naming endpoints and choosing methods | `/api/records/{record_id}/preference` (PATCH), `/api/session/logout` (POST) |
| | **JavaScript `fetch`, `async`/`await`, promises** | how the pages talk to the server | `shared/api.js` |
| | **JSON** | the data format between browser and server | request bodies, `RecordOut` responses |
| | **Python modules and imports** | how files find each other | `from backend import services`, `__init__.py` |
| | **FastAPI routers** | organising endpoints | `APIRouter(prefix=…)`, `include_router` |
| | **PostgreSQL queries** (SELECT, UPDATE, JOIN, `\d`) | inspect and verify data | the psql queries in TESTING_AND_TROUBLESHOOTING.md |
| **Intermediate** | **Dependency injection** | reusable request-scoped resources | `Depends(get_db)`, `Depends(current_session)` |
| | **Database transactions** | knowing what is atomic | the two commits in `start_flow` |
| | **Session management** | lifetimes, rotation, revocation | `nav_sessions`, `SESSION_LIFETIME` |
| | **Authentication and authorization** | the missing piece behind IDOR | Method 4 is a first step; next POC |
| | **Cookies and CSRF in depth** | safe cookie-based apps | `set_cookie(...)`, SameSite |
| | **API testing** (`/docs`, curl, Postman) | test without the pages | COMMANDS_REFERENCE.md §8 |
| | **Unit and integration testing** (pytest, TestClient, a test database) | automate the 18 manual tests | none exist yet |
| | **Logging and debugging** | find problems faster | `echo=True`, VS Code debugger |
| **Advanced** | **Application architecture / separation of concerns** | grow without chaos | routers / services / models / schemas |
| | **MVC and layered architecture** | explain the design to others | ARCHITECTURE_AND_NAVIGATION_FLOWS.md §2 |
| | **Middleware** | cross-cutting concerns (CORS, sessions, logging) | CORS middleware existed earlier [HISTORY] |
| | **Migrations (Alembic)** | change tables safely; `create_all` can't | `models.py` changes |
| | **Security testing** (OWASP Top 10) | systematic checks | IDOR, CSRF, cookie flags |
| | **Database indexing** | fast lookups as data grows | primary keys on `id` and `token`; maybe `nav_sessions.record_id` |
| | **Deployment, reverse proxies** | running for real users | the "one origin behind a proxy" discussion |
| | **Production configuration** | secrets, HTTPS, logging levels | `secure=False` comment, `echo=True` |
