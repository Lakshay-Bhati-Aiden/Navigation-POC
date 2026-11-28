# Testing and Troubleshooting: Navigation POC

How to watch the app while it runs (browser DevTools, VS Code debugger, psql, SQL log), a complete **manual** test plan with expected results, and fixes for common errors.

> Labels: **[CODE]** read in source · **[RUNTIME]** observed while running (reported during development) · **[INFERRED]** expected from code + documented library/browser behaviour, not observed here · **[UNKNOWN]** not determinable from the files · **[HISTORY]** from the development conversation.
>
> **Automated tests:** none exist. [CODE] **Every test below is manual.** COMMANDS_REFERENCE.md §10 shows how you could start adding pytest tests.
>
> **Safety:** the database `aiden` also contains your earlier project's tables. Only touch tables starting with `nav_`, and only rows you created for testing. No test here deletes registration records.

## Contents
1. [Browser DevTools](#1-browser-devtools)
2. [VS Code debugger](#2-vs-code-debugger)
3. [PostgreSQL inspection and SQL logging](#3-postgresql-inspection-and-sql-logging)
4. [Debugging exercises, one per method](#4-debugging-exercises-one-per-method)
5. [Manual test plan (18 tests)](#5-manual-test-plan-18-tests)
6. [Comparing the four methods](#6-comparing-the-four-methods)
7. [Edge cases and security tests](#7-edge-cases-and-security-tests)
8. [Troubleshooting](#8-troubleshooting)

---

## 1. Browser DevTools

Open with **F12**. Before testing: **Network → tick "Disable cache"** (keeps the browser from using old copies of JS files), and tick **"Preserve log"** (keeps requests visible when the page navigates; otherwise every `location.assign` clears the list).

| What you want to see | Where |
|---|---|
| Request URL, method, status | Network → click the request → **Headers** → *General* |
| Query parameters (`?id=7`) | Network → the page request → **Payload** (*Query String Parameters*), or the address bar. The debug panel shows "Query string" too |
| Request body (JSON sent) | Network → request → **Payload** |
| Response body | Network → request → **Response** / **Preview** |
| Response headers (`set-cookie`, `content-type`) | Network → request → Headers → *Response Headers* |
| Request headers (`cookie`, `content-type`) | Network → request → Headers → *Request Headers* |
| Cookies | **Application → Storage → Cookies → `http://127.0.0.1:8000`**. Columns: Name, Value, Expires, **HttpOnly**, **SameSite** |
| sessionStorage / localStorage | **Application → Session Storage / Local Storage → `http://127.0.0.1:8000`**. You can edit and delete values here |
| Redirects / navigations | Network with *Preserve log*: page loads (`step2.html`, `step1.html`) appear in order. Guard redirects show as a new document request right after an API call returned 401/404/409 |
| Failed requests | red rows. Status `(failed) net::ERR_CONNECTION_REFUSED` means no server was reached. 4xx/5xx means the server answered with an error |
| JavaScript errors | **Console** (red text), e.g. `ReferenceError: apiRequest is not defined` |
| Try code by hand | Console on a step page: `await apiRequest("/api/records/1")` |
| JS breakpoints | **Sources** → open `step2.html` → click a line number in the script |

The **debug panel** at the bottom of every page shows: Arrived by (`navigate` / `reload` / `back_forward`), URL, Query string, sessionStorage, localStorage, Cookies visible to JS, and History entries in this tab. [CODE]

---

## 2. VS Code debugger

**Goal:** pause the backend inside a function, inspect variables, and follow router → service → database.

### 2.1 Launch configuration
Create `.vscode/launch.json` in the project (VS Code: *Run and Debug* → *create a launch.json file*, or create it by hand):

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Navigation POC (Uvicorn)",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": ["backend.main:app"],
      "cwd": "${workspaceFolder}",
      "justMyCode": true
    }
  ]
}
```

- `"module": "uvicorn"` works like `python -m uvicorn …`, using the interpreter selected in VS Code (choose the venv).
- `--reload` is **left out on purpose**. With reload on, Uvicorn runs your code in a child process, and breakpoints may not be hit. Restart the debug session after code changes instead. [INFERRED]
- `"type": "debugpy"` needs the **Python Debugger** extension (installed with the Python extension). Older setups used `"type": "python"`.
- **Stop any Uvicorn running in a terminal first**, or port 8000 will be busy.

### 2.2 Using it
| Action | How |
|---|---|
| Set a breakpoint | click left of a line number (red dot), e.g. in `backend/services.py` on `record = NavRecord(name=data.name, email=data.email)` |
| Start | **F5** (choose "Navigation POC (Uvicorn)") |
| Trigger | submit Step 1 in the browser. The request **waits** while you're paused (normal) |
| Step over | **F10**: run the line, stay in this function |
| Step into | **F11**: go into the called function (e.g. from `records.create_record` into `services.create_record`) |
| Step out | **Shift+F11** |
| Continue | **F5** |
| Variables | *Run and Debug* → **Variables** (e.g. `data`, `record`, `user_session`) |
| Call stack | **Call Stack** panel: shows FastAPI internals → your router → your service |
| Evaluate | **Debug Console**: type `record.id` or `data.email` |

### 2.3 Following router → service → database
1. Breakpoints at `records.create_record` (the `return services.create_record(db, data)` line) and at `db.commit()` in `services.create_record`.
2. Submit Step 1 (Method 1). Execution stops in the router. Inspect `data` (a validated `RecordCreate`).
3. **F11** into `services.create_record`. After **F10** over `NavRecord(...)`, `record.id` is still `None`.
4. **F10** over `db.commit()`: watch the terminal print the SQL (`echo=True`).
5. **F10** over `db.refresh(record)`: now `record.id` has a number.
6. **F5**. The browser receives 201 and moves to Step 2.

---

## 3. PostgreSQL inspection and SQL logging

### 3.1 SQL logging
`backend/database.py` creates the engine with `echo=True` [CODE], so the Uvicorn terminal prints every statement SQLAlchemy sends, with its parameters and the transaction markers (`BEGIN (implicit)`, `COMMIT`, `ROLLBACK`). After each click, compare the log with CRUD_AND_DATABASE_EXECUTION.md. That's how you verify the real SQL.

### 3.2 psql queries for testing
```sql
\pset null '(null)'
-- registrations and preferences
SELECT id, name, email, preference, created_at FROM nav_records ORDER BY id DESC LIMIT 5;
-- sessions with expiry information
SELECT token, record_id, created_at, expires_at, expires_at < now() AS expired
FROM nav_sessions ORDER BY created_at DESC LIMIT 5;
```

| After… | Look for |
|---|---|
| Step 1 | a new `nav_records` row, `preference = (null)`. Method 4: also a new `nav_sessions` row, `expires_at` ≈ now + 30 min |
| Step 2 | `preference` filled |
| Logout | that session row is gone, the record is unchanged |

---

## 4. Debugging exercises, one per method

**Method 1: follow the id through the URL**
1. With Network open (*Preserve log*), complete Step 1.
2. Find `POST /api/records` → Response: note `id`.
3. Find the next document request: `step2.html?id=<that id>`.
4. Find `GET /api/records/<id>`. In the Uvicorn log, find the matching SQL.
5. Question to answer: *at which line of which file did the id move from the JSON response into the URL?* (`query-param/step1.html`, `location.assign(...)`)

**Method 2: watch tab isolation**
1. Complete Step 1. In Application → Session Storage, note `recordId`.
2. Duplicate the tab (right-click the tab → Duplicate), then open `session-storage/step2.html` in a **brand-new** tab.
3. Compare the debug panel's *sessionStorage* row in all three tabs, and explain the differences.

**Method 3: produce the conflict on purpose**
1. Tab A: Step 1 as "Alice", and stay on Step 2.
2. Tab B: Step 1 as "Bob".
3. Tab A: press F5. Whose name appears? Check Application → Local Storage, then explain it with the code (`localStorage.setItem` in `local-storage/step1.html`).

**Method 4: follow the cookie**
1. Complete Step 1. On `POST /api/session/record` → Response Headers, find `set-cookie`.
2. On `GET /api/session/record` → Request Headers, find `cookie: nav_session=…`.
3. In the Console, type `document.cookie`, and explain why the result is `""` (HttpOnly).
4. Set a VS Code breakpoint in `services.get_valid_session`, refresh Step 2, and inspect `token` and `user_session.expires_at`.

---

## 5. Manual test plan (18 tests)

All tests are **manual**. "Expected" comes from the code. Results from runs during development were not recorded, so tick them yourself. [INFERRED]

| # | Test | Steps | Expected result |
|---|---|---|---|
| 1 | **Application start-up** | `uvicorn backend.main:app --reload --reload-dir backend` | log: SQL lines, then `Uvicorn running on http://127.0.0.1:8000`, `Application startup complete.` `http://127.0.0.1:8000/` shows the start page |
| 2 | **PostgreSQL connection** | `python -c "from backend.database import engine; engine.connect().close(); print('connected')"` (project folder, venv active) | prints `connected` (plus a few SQL log lines) |
| 3 | **Step 1 registration** | any method: name + email → Next | Network: POST **201** with `id`. Next page loads. psql: new row, preference NULL |
| 4 | **Step 2 preference** | choose Weekly → Next | PATCH **200**. psql: `preference = weekly`. Step 3 loads |
| 5 | **Step 3 review** | arrive on Step 3 | GET `…/review` **200**. Name, email, preference and a local date/time are shown |
| 6 | **Query parameter tampering** | Method 1 Step 3: change `?id=` to another **existing** id | **another person's record is shown** (200): IDOR, by design in Methods 1–3 |
| 7 | **Missing id** | open `query-param/step2.html` (no `?id`) | instant `location.replace` to Step 1. **No API request** in Network |
| 8 | **Invalid id** | `query-param/step2.html?id=abc`, then `?id=99999` | `abc`: Step 1 with no API call. `99999`: GET **404**, then Step 1 |
| 9 | **sessionStorage refresh** | Method 2 Step 2 → F5 | still shows your name. Debug panel: `reload`, sessionStorage contains `recordId` |
| 10 | **New tab** | from each method's Step 3, Ctrl+click "Change preference" | M1 ✓ (link carries `?id`) · M2 usually → Step 1 (new tab, empty sessionStorage; browser-dependent) · M3 ✓ · M4 ✓ (shared cookie) |
| 11 | **localStorage multi-tab** | Method 3: Alice in tab A (stay on Step 2), Bob in tab B, then F5 in tab A | tab A shows **Bob**: one shared value, last writer wins |
| 12 | **Browser restart** | finish each method, close **all** browser windows, reopen the Step 3 URL (Method 1: the full URL with `?id`) | M1 ✓ · M2 → Step 1 · M3 ✓ · M4 ✓ if within 30 min |
| 13 | **Cookie / session expiration** | Method 4: find your record id on Step 3 (Network → review response), then in psql: `UPDATE nav_sessions SET expires_at = now() - interval '1 minute' WHERE record_id = <your id>;` → F5 | **401** → Step 1, even though the browser still has the cookie (server-side expiry) |
| 14 | **Logout** | Method 4 Step 3 → Log out | POST logout **204**, the response deletes the cookie. Application → Cookies: `nav_session` gone. psql: session row gone, **record still there**. You land on Step 1 |
| 15 | **Back button** | Method 4: Log out → press Back | you end on Step 1. The debug panel may briefly show "restored from page cache" before the `pageshow` reload. Personal data must **not** stay visible |
| 16 | **Session invalidation** | Method 4: new flow, copy the `nav_session` value (Application → Cookies). Run `curl -i -b "nav_session=<value>" http://127.0.0.1:8000/api/session/record` → then log out in the browser → run the same curl again | before: **200** with your record. After logout: **401**. The copied token is dead because the row is deleted |
| 17 | **Server-side guard** | bypass the pages: create a record in `/docs` (POST `/api/records`), then immediately GET `/api/records/{id}/review`. Also PATCH preference `"yearly"` | review → **409** "Choose a preference before reviewing." `yearly` → **422**. The server enforces the rules even without the pages |
| 18 | **Database verification** | after tests 3, 4, 13, 14, run the psql queries in §3.2 | rows match each action as in the §3.2 table |

---

## 6. Comparing the four methods

Fill this in from your own results, and compare with the expected values in ARCHITECTURE_AND_NAVIGATION_FLOWS.md §11.

| Experiment | 1. Query param | 2. sessionStorage | 3. localStorage | 4. Cookie + session |
|---|---|---|---|---|
| Refresh | | | | |
| Back button | | | | |
| New tab | | | | |
| Two tabs at once | | | | |
| Close and reopen browser | | | | |
| Bookmark / share link | | | | |
| Different browser | | | | |
| Edit the stored value (tampering) | | | | |
| Restart backend | | | | |
| Clear site data | | | | |

---

## 7. Edge cases and security tests

| Case | How | Expected | Label |
|---|---|---|---|
| Name of spaces only | `"   "` via `/docs` | 422 (trimmed to `""`, fails `min_length=1`) | [CODE] + [INFERRED] |
| Name of 101 characters | via `/docs` | 422 (`max_length=100`) | [CODE] |
| Extra field `"id": 999` in Step 1 body | via `/docs` | 201. The `999` is ignored; the database assigns the id | [INFERRED: Pydantic default] |
| Double-click Next on Step 1 | click fast twice | possibly **two** records (the button isn't disabled during the request) | [INFERRED] |
| HTML in a name, e.g. `<b>Rana</b>` | complete the flow | Step 3 shows the tags as plain text (`textContent`) | [CODE] |
| `localhost` vs `127.0.0.1` | finish Method 3 on `127.0.0.1`, open `http://localhost:8000/local-storage/step3.html` | Step 1: different origin, different storage | [INFERRED] |
| Page opened as a file (`file:///…`) | double-click an HTML file in Explorer | API calls fail ("Cannot reach the server"). Always use `http://127.0.0.1:8000/` | [INFERRED] |
| Cookie tampering | change one character of `nav_session` in Application → Cookies → F5 | 401 → Step 1 | [CODE] |
| HttpOnly | Console: `document.cookie` | `""`, although the cookie exists | [CODE] + [INFERRED] |
| IDOR | `http://127.0.0.1:8000/api/records/1` in any browser | returns record 1 (open by design; authentication is next POC) | [CODE] |

---

## 8. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `'uvicorn' is not recognized as an internal or external command` [RUNTIME] | venv not activated in this terminal | `cd C:\dev\navigation-poc` → `venv\Scripts\activate` → `where uvicorn`. PowerShell: `.\venv\Scripts\python.exe -m uvicorn …` |
| `ModuleNotFoundError: No module named 'fastapi'` (or another package) | packages installed globally, or venv not active | activate the venv. `pip -V` must point into `navigation-poc\venv`. Then `pip install -r requirements.txt` |
| `No module named 'backend'` / `Could not import module "backend.main"` | started from the wrong folder | `cd C:\dev\navigation-poc` first |
| `RuntimeError: DATABASE_URL is not set. Did you create .env?` | `.env` missing, or no `DATABASE_URL` line | `copy .env.example .env` and fill in the password |
| Start-up error mentioning **password authentication failed** | wrong password in `.env`, or a special character not percent-encoded | test with `psql -h localhost -U aiden_user -d aiden`. Encode `@` as `%40`, etc. |
| Start-up error mentioning **connection refused** / can't connect | the PostgreSQL service isn't running | `sc query state= all \| findstr /i postgres` → start the service |
| Error mentioning **database "aiden" does not exist** | database missing on this machine | create it (COMMANDS_REFERENCE.md, Runbook §4) or point `DATABASE_URL` at an existing one |
| `No module named 'psycopg2'` | the URL starts with `postgresql://` instead of `postgresql+psycopg://` | fix `DATABASE_URL` |
| Port already in use (`[Errno 10048]` / "address already in use") | another Uvicorn (or a debug session) is running | stop it (Ctrl+C), or `netstat -ano \| findstr :8000` → `taskkill /PID <pid> /F`, or use `--port 8001` |
| **"Cannot reach the server. Is Uvicorn running?"** on a page [RUNTIME] | `fetch` got no response: Uvicorn is stopped, **or the page was opened from another address** (old `:5500` tab, `file:///`) so the relative `/api/...` went elsewhere | start Uvicorn. Open pages from `http://127.0.0.1:8000/`. In Network, check the failed request's host and port |
| API returns **500** / page shows "Request failed (500)" | a bug: an exception with no handler | read the **traceback** at the bottom of the Uvicorn log |
| **CORS error** in the Console | the page isn't served from `127.0.0.1:8000` (another port or `localhost`), so the request is cross-origin and the API has no CORS settings [CODE] | open the page from `http://127.0.0.1:8000/`. (If a CORS error appears together with a 500, read the traceback first) |
| Method 4: **cookie not being sent** (always 401) | wrong host (`localhost` vs `127.0.0.1`), cookie expired (30 min), cookies blocked, or site data cleared | check Application → Cookies for `nav_session` and its expiry. Use `127.0.0.1`. Start again at Step 1 |
| `{"detail":"No valid session. Please start again."}` (401) | no cookie, an unknown token, an expired session, or after logout | expected behaviour. Start again at Step 1 |
| Always sent back to Step 1 (Methods 1–3) | the id is missing or invalid in the URL / storage, or the record doesn't exist (404) | check the debug panel (Query string / storage) and Network (404?) |
| `409 Choose a preference before reviewing.` | Step 3 opened before Step 2 was saved | expected: the page redirects to Step 2 |
| `422` with a list of messages | input failed validation (name, email, preference, or a non-numeric id in the path) | read `detail[].msg`. The page shows them joined by `;` |
| JavaScript error `apiRequest is not defined` | `shared/api.js` didn't load (wrong path, or page opened from a different root) | Network: is `api.js` 200? Open pages under `http://127.0.0.1:8000/` |
| Old JavaScript still running after an edit | browser cache | DevTools → Network → **Disable cache** (with DevTools open), then **Ctrl+F5** |
| `relation "nav_records" does not exist` | tables not created (e.g. a new database, or the models import removed) | restart Uvicorn: `create_all` runs at start-up. Check that `main.py` still imports `models` |
| Changed a model column but nothing changed in the database | `create_all` never alters existing tables [INFERRED] | for this POC: drop **only** the `nav_` table in psql (losing its rows) and restart. Real projects use a migration tool (e.g. Alembic) |
