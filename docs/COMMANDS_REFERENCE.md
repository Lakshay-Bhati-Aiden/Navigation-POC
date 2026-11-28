# Commands Reference: Navigation POC

Part 1 is a **runbook** (how to get the app running from zero). Part 2 is a **reference** of every useful command, grouped by topic: what it does, when to use it, and what success looks like.

> Labels: **[CODE]** read in source · **[INFERRED]** documented tool behaviour, not observed here · **[UNKNOWN]** not determinable from the files · **[HISTORY]** from the development conversation.

## Command Prompt or PowerShell?

At the start of development you said **PowerShell scripts are blocked on your company laptop** and you use **Command Prompt** in VS Code. [HISTORY] So every command below is given **for Command Prompt first**. Where PowerShell needs something different, the PowerShell version is shown too, written so that it **doesn't run any `.ps1` script** (no execution-policy change is needed).

| Command Prompt | PowerShell equivalent | Why it differs |
|---|---|---|
| `venv\Scripts\activate` | **Don't activate.** Call the venv's Python directly: `.\venv\Scripts\python.exe -m …` | activating in PowerShell runs `Activate.ps1`, which is a script, and scripts are blocked |
| `curl …` | `curl.exe …` | in Windows PowerShell, `curl` is an alias for `Invoke-WebRequest` |
| `where python` | `where.exe python` | in PowerShell, `where` is an alias for `Where-Object` |
| `type nul > file.txt` | `New-Item file.txt -ItemType File` | different shell syntax |
| `echo %errorlevel%` | `$LASTEXITCODE` | different variable syntax |
| `%USERPROFILE%` | `$env:USERPROFILE` | different variable syntax |

---

# Part 1: Runbook

### 1. Required software
- **Python 3.13** (the venv was created with 3.13.15 [CODE: `venv/pyvenv.cfg`])
- **PostgreSQL** server + `psql` client (version [UNKNOWN])
- **Git**, **VS Code**, and a browser with DevTools (Chrome or Edge)

### 2. Check the tools
```
python --version
git --version
psql --version
```
Expected: `Python 3.13.x`, `git version …`, `psql (PostgreSQL) …`.
If `psql` is "not recognized", use the full path: `"C:\Program Files\PostgreSQL\<version>\bin\psql.exe"`. The quotes are needed because of the space in `Program Files`.

### 3. Make sure PostgreSQL is running
```
sc query state= all | findstr /i postgres
```
Lists Windows services whose name contains "postgres" (for example `postgresql-x64-<version>`), with their `STATE`. You want `RUNNING`. If it's stopped, start it from **Services** (`services.msc`) → right-click → Start, or with `net start <service-name>` in an administrator terminal. The exact service name on your PC is [UNKNOWN].

### 4. The database
This project **reuses the existing database `aiden` and user `aiden_user`**. No database needs to be created. [CODE: `.env.example`] [HISTORY]
Check that you can log in:
```
psql -h localhost -U aiden_user -d aiden
```
- Enter the password when asked. **Nothing appears while you type**; that's normal.
- Success shows the prompt `aiden=>`. Type `\conninfo` to confirm the user and database, and `\q` to leave.

*(Optional: only for a brand-new machine, run as a PostgreSQL admin such as `postgres`:)*
```sql
CREATE USER aiden_user WITH PASSWORD 'choose-a-password';
CREATE DATABASE aiden OWNER aiden_user;
```

### 5. Environment configuration
```
cd C:\dev\navigation-poc
copy .env.example .env
```
Then open `.env` in VS Code and replace `CHANGE_ME` with the real password. If the password contains special characters, **percent-encode them in the URL**: `@` → `%40`, `:` → `%3A`, `/` → `%2F`, `#` → `%23`, `%` → `%25`. [HISTORY]
*(If `.env` already exists, skip this step.)*

### 6. Virtual environment and packages
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```
| Command | What it does | Success looks like |
|---|---|---|
| `python -m venv venv` | creates `venv\` (skip if it exists) | no output, folder appears |
| `venv\Scripts\activate` | uses the venv's Python/pip in this terminal | prompt starts with `(venv)` |
| `pip install -r requirements.txt` | installs the 26 pinned packages | `Successfully installed …` |

PowerShell (no activation): `.\venv\Scripts\python.exe -m pip install -r requirements.txt`

### 7. Database initialisation
**There are no migrations.** When the app starts, `Base.metadata.create_all(bind=engine)` in `backend/main.py` creates `nav_records` and `nav_sessions` if they're missing. [CODE]
*(Optional)* load the cleanup procedure:
```
psql -h localhost -U aiden_user -d aiden -f backend/sql/procedures.sql
```
Expected output: `CREATE PROCEDURE`.

### 8. Start the app
```
uvicorn backend.main:app --reload --reload-dir backend
```
PowerShell: `.\venv\Scripts\python.exe -m uvicorn backend.main:app --reload --reload-dir backend`

| Part | Meaning |
|---|---|
| `backend.main:app` | import `backend/main.py` and use the variable `app` |
| `--reload` | restart automatically when Python files change |
| `--reload-dir backend` | watch only `backend/` (not `venv/` or `frontend/`) |

**Success:** the log shows SQLAlchemy lines (`echo=True`), then `Uvicorn running on http://127.0.0.1:8000` and `Application startup complete.`

### 9. Open the app
- Start page: **http://127.0.0.1:8000/**
- Methods: `/query-param/step1.html` · `/session-storage/step1.html` · `/local-storage/step1.html` · `/cookie-session/step1.html`
- API docs: **http://127.0.0.1:8000/docs**

Use **`127.0.0.1`**, not `localhost`. They're different origins, with different storage and cookies.

### 10. Test the API quickly
In `/docs`: **POST `/api/records`** → *Try it out* → `{"name": "Rana", "email": "rana@example.com"}` → *Execute* → **201** with an `id`.
Or from a second terminal: see Part 2, §8.

### 11. Test the four methods
Go through Step 1 → 2 → 3 for each method from the start page. The full test list is in [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md).

### 12. Stop the server
Press **Ctrl+C** in the Uvicorn terminal. Expected: `Shutting down`, `Finished server process`.

---

# Part 2: Command reference

### 1. Python and version checks
| Command | What it does / when |
|---|---|
| `python --version` | which Python runs |
| `where python` (PS: `where.exe python`) | **every** python.exe on PATH, in search order. With the venv active, the first line must be `…\navigation-poc\venv\Scripts\python.exe` |
| `pip -V` | which pip runs and **where it installs**. Check this before installing anything |
| `python -c "import backend.services; print('services OK')"` | quick import check of project code (run from the project folder) |

### 2. Virtual environment
| Command | What it does |
|---|---|
| `python -m venv venv` | create the venv |
| `venv\Scripts\activate` | activate (Command Prompt) |
| `deactivate` | leave the venv |
| VS Code: Ctrl+Shift+P → *Python: Select Interpreter* → `.\venv\Scripts\python.exe` | the editor uses the venv, and new terminals may activate it automatically |

**A venv can't be moved or copied** (it contains absolute paths). Delete it and recreate it from `requirements.txt` instead. [HISTORY]

### 3. Packages
| Command | What it does |
|---|---|
| `pip install -r requirements.txt` | install the exact versions |
| `pip list` | show installed packages |
| `pip freeze > requirements.txt` | overwrite the list with what's installed now (after you add a package) |
| `pip uninstall itsdangerous` | remove the unused leftover package, then re-run `pip freeze > requirements.txt` |

### 4. PostgreSQL service
| Command | What it does |
|---|---|
| `sc query state= all \| findstr /i postgres` | find the service and its state |
| `net start <service-name>` / `net stop <service-name>` | start/stop (administrator terminal) |
| `services.msc` | the graphical Services window |

### 5. Database creation (only if ever needed)
See Runbook §4 (`CREATE USER`, `CREATE DATABASE`). This project doesn't need it.

### 6. Database inspection (inside `psql`)
Connect: `psql -h localhost -U aiden_user -d aiden`

| Command | What it does |
|---|---|
| `\conninfo` | which database / user / host / port you're connected to |
| `\dt nav_*` | list this project's tables |
| `\d nav_records` / `\d nav_sessions` | columns, defaults, keys, foreign key |
| `\pset null '(null)'` | show NULL as `(null)` |
| `SELECT id, name, email, preference, created_at FROM nav_records ORDER BY id DESC LIMIT 10;` | newest registrations |
| `SELECT token, record_id, expires_at, expires_at < now() AS expired FROM nav_sessions ORDER BY created_at DESC;` | sessions and whether they're expired |
| `\df nav_*` | is the cleanup procedure loaded? |
| `CALL nav_delete_expired_sessions();` | delete expired sessions |
| `\q` | quit |

`\…` commands are psql's own (no semicolon). SQL statements end with `;`.
**Be careful:** `aiden` also holds your earlier project's tables. Only touch tables starting with `nav_`.

### 7. Application start-up (Uvicorn)
| Command | When |
|---|---|
| `uvicorn backend.main:app --reload --reload-dir backend` | normal development |
| `python -m uvicorn backend.main:app --reload --reload-dir backend` | same, without needing `uvicorn.exe` on PATH (works in PowerShell via `.\venv\Scripts\python.exe -m uvicorn …`) |
| `uvicorn backend.main:app --reload --reload-dir backend --port 8001` | if port 8000 is busy. Then open `http://127.0.0.1:8001/` |

### 8. API testing from the terminal
**Command Prompt (`curl`), Methods 1–3:**
```
curl -i -X POST http://127.0.0.1:8000/api/records -H "Content-Type: application/json" -d "{\"name\":\"Rana\",\"email\":\"rana@example.com\"}"
curl -i http://127.0.0.1:8000/api/records/1
curl -i -X PATCH http://127.0.0.1:8000/api/records/1/preference -H "Content-Type: application/json" -d "{\"preference\":\"weekly\"}"
curl -i http://127.0.0.1:8000/api/records/1/review
```
- `-i` shows status and headers. `-X` sets the method. `-H` adds a header. `-d` sends a body.
- In Command Prompt, double quotes inside the JSON are escaped as `\"`.
- Replace `1` with an id that exists.

**Method 4 with a cookie file:**
```
curl -i -c cookies.txt -X POST http://127.0.0.1:8000/api/session/record -H "Content-Type: application/json" -d "{\"name\":\"Cookie\",\"email\":\"cookie@example.com\"}"
curl -i -b cookies.txt http://127.0.0.1:8000/api/session/record
curl -i -b cookies.txt -X PATCH http://127.0.0.1:8000/api/session/record/preference -H "Content-Type: application/json" -d "{\"preference\":\"daily\"}"
curl -i -b cookies.txt http://127.0.0.1:8000/api/session/record/review
curl -i -b cookies.txt -c cookies.txt -X POST http://127.0.0.1:8000/api/session/logout
curl -i -b cookies.txt http://127.0.0.1:8000/api/session/record
```
- `-c cookies.txt` **saves** cookies from the response. `-b cookies.txt` **sends** them.
- The last line, after logout, should return **401**. Delete `cookies.txt` afterwards (it contains a token).

**PowerShell alternative (no quoting headaches):**
```powershell
Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8000/api/records -ContentType 'application/json' -Body '{"name":"Rana","email":"rana@example.com"}'
Invoke-RestMethod -Uri http://127.0.0.1:8000/api/records/1
```

**405 check (route exists, wrong method):**
```
curl -i -X DELETE http://127.0.0.1:8000/api/records/1
```
Expected: `405 Method Not Allowed`. [INFERRED] Because the `StaticFiles` mount at `/` catches requests that no API route fully matches, this 405 may come from the static-file server (which only accepts GET/HEAD) rather than from the router. Treat the exact headers as something to observe, not something guaranteed.

### 9. Browser testing
| Action | How |
|---|---|
| Open DevTools | **F12** |
| Disable cache | DevTools → Network → tick **Disable cache** (keep DevTools open) |
| See requests | Network tab → click a request → Headers / Payload / Response |
| See storage and cookies | Application tab → Storage → Session Storage / Local Storage / Cookies → `http://127.0.0.1:8000` |
| Clear everything for the site | Application → Storage → **Clear site data** |
| Hard reload | **Ctrl+F5** |
| Run JS by hand | Console tab, e.g. `await apiRequest("/api/records/1")` on any step page |

### 10. Pytest (no tests exist yet)
**There are no automated tests in this project, and `pytest` / `httpx` are not installed.** [CODE] To start adding tests:
```
pip install pytest httpx
pip freeze > requirements.txt
```
*Example only, not part of the project.* A file like `tests/test_validation.py`:
```python
from fastapi.testclient import TestClient
from backend.main import app

client = TestClient(app)

def test_invalid_email_is_rejected():
    response = client.post("/api/records", json={"name": "A", "email": "not-an-email"})
    assert response.status_code == 422

def test_non_numeric_id_is_rejected():
    assert client.get("/api/records/abc").status_code == 422
```
Run with `python -m pytest`. **Warning:** importing `backend.main` connects to the **real** `aiden` database (`create_all`). These two tests write nothing, but tests that create records would add rows to your real database. A separate test database is the proper solution.

### 11. Debugging
- SQL in the log: already on (`echo=True` in `backend/database.py`). [CODE]
- VS Code debugger (breakpoints in routers and services): the `launch.json` is in [TESTING_AND_TROUBLESHOOTING.md §2](TESTING_AND_TROUBLESHOOTING.md#2-vs-code-debugger).

### 12. Git
| Command | What it does |
|---|---|
| `git status` | what changed / what's untracked. **Check that `.env` and `venv/` are not listed** |
| `git add .` | stage everything not ignored |
| `git commit -m "message"` | save a snapshot |
| `git log --oneline` | history, one line per commit |
| `git branch` | current branch (this repo uses **`master`** [CODE: `.git/HEAD`]) |
| `git check-ignore -v <path>` | which `.gitignore` rule ignores a path (no output = not ignored) |

**Current state [CODE: `.git/logs/HEAD`]:** only two commits exist ("First commit", "Backend"). Suggested next steps:
1. Delete the leftovers (`backend\routers\signed_flow.py`, `frontend\signed-cookie\`), and either delete `Claude outputs\` or add the line `Claude outputs/` to `.gitignore`.
2. Then:
```
git add .
git status
git commit -m "Frontend, four navigation methods, cookie sessions, docs"
```

### 13. Troubleshooting commands
| Problem | Command |
|---|---|
| What's using port 8000? | `netstat -ano \| findstr :8000` (last column = PID) |
| Stop that process | `taskkill /PID <pid> /F` |
| Is uvicorn installed in the venv? | `where uvicorn` (with the venv active) |
| Which pip installs where? | `pip -V` |
| Can I reach the database? | `psql -h localhost -U aiden_user -d aiden` |

The full troubleshooting guide is in [TESTING_AND_TROUBLESHOOTING.md](TESTING_AND_TROUBLESHOOTING.md).

### 14. Stopping
- Uvicorn: **Ctrl+C** in its terminal.
- Leave the venv: `deactivate`.
- PostgreSQL normally keeps running as a Windows service. Stopping it is rarely needed (`net stop <service-name>`).
