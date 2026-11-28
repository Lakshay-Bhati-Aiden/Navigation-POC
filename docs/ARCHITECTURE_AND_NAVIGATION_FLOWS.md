# Architecture and Navigation Flows: Navigation POC

How the parts fit together, and exactly how each of the four methods carries the record id from Step 1 to Step 3.

> Labels: **[CODE]** read in source · **[RUNTIME]** observed while running · **[INFERRED]** documented library/browser behaviour, not observed here · **[UNKNOWN]** not determinable from the files · **[HISTORY]** from the development conversation.
> Diagrams are Mermaid: they render on GitHub, or in VS Code with the "Markdown Preview Mermaid Support" extension (Ctrl+Shift+V).

## Contents
1. [System architecture](#1-system-architecture)
2. [Layer responsibilities and design decisions](#2-layer-responsibilities-and-design-decisions)
3. [Backend dependency diagram](#3-backend-dependency-diagram)
4. [Frontend file dependency diagram](#4-frontend-file-dependency-diagram)
5. [Overall three-step flow](#5-overall-three-step-flow)
6. [Method 1: query parameter](#6-method-1-query-parameter)
7. [Method 2: sessionStorage](#7-method-2-sessionstorage)
8. [Method 3: localStorage](#8-method-3-localstorage)
9. [Method 4: cookie + server session](#9-method-4-cookie--server-session)
10. [Client guards and server guards](#10-client-guards-and-server-guards)
11. [Side-by-side comparison](#11-side-by-side-comparison)

---

## 1. System architecture

```mermaid
flowchart LR
    U(["User"]) --> B["Browser (Chrome / Edge)"]
    B --> P["HTML + inline JS<br/>frontend/*/step1-3.html"]
    P --> A["shared/api.js<br/>apiRequest()"]
    A -- "HTTP request<br/>same origin 127.0.0.1:8000" --> UV["Uvicorn"]
    UV --> APP["FastAPI app<br/>backend/main.py"]
    APP -- "/api/records/..." --> R1["routers/records.py"]
    APP -- "/api/session/..." --> R2["routers/session_flow.py"]
    APP -- "any other path" --> SF["StaticFiles mount<br/>serves frontend/"]
    SF -. "HTML, JS, CSS files" .-> B
    R1 --> SC["schemas.py<br/>RecordCreate / PreferenceUpdate / RecordOut"]
    R2 --> SC
    R1 --> SV["services.py"]
    R2 --> SV
    SV --> M["models.py<br/>NavRecord / NavSession"]
    SV --> DBS["SQLAlchemy Session db<br/>database.get_db()"]
    DBS --> PG[("PostgreSQL database aiden<br/>nav_records, nav_sessions")]
    SV -. "RecordNotFound / StepNotAllowed / SessionNotFound" .-> EH["main.py exception handlers<br/>404 / 409 / 401"]
```

**Every arrow explained:**

| Arrow | Meaning |
|---|---|
| User → Browser → page | you type, click and submit in a page loaded in the browser |
| page → `api.js` | every API call in every page goes through `apiRequest()` [CODE] |
| `api.js` → Uvicorn | `fetch` sends an HTTP request to the **same origin** that served the page (relative path) [CODE] |
| Uvicorn → FastAPI app | Uvicorn runs `backend.main:app` and hands each request to it |
| app → routers | `app.include_router(...)` attached the `/api/records` and `/api/session` routes [CODE] |
| app → StaticFiles | any path that isn't an API route is served from `frontend/` (the mount is last in `main.py`) [CODE] |
| StaticFiles ⇢ Browser | the HTML/CSS/JS files themselves travel this way |
| routers → schemas | FastAPI validates request bodies and shapes responses with these Pydantic models |
| routers → services | each route function calls one service function |
| services → models / DB session | services create or load model objects through the `db` session |
| DB session → PostgreSQL | SQLAlchemy turns operations into SQL, sent by psycopg |
| services ⇢ exception handlers | business errors are translated into HTTP status codes in `main.py` |

---

## 2. Layer responsibilities and design decisions

### 2.1 What each layer does

| Layer | File | Responsibility | MVC role |
|---|---|---|---|
| Pages | `frontend/*/step*.html` | collect input, read/keep the id (Methods 1–3), navigate, display | **View**, with a little **Controller** logic and, in Methods 1–3, a piece of **Model** (the id) |
| HTTP helper | `frontend/shared/api.js` | one consistent way to call the API and handle errors | plumbing |
| Routers | `backend/routers/records.py`, `session_flow.py` | method + path → function, parameter sources, status codes | **Controller** |
| Schemas | `backend/schemas.py` | input validation and response shape | the backend **View** (shape of the JSON) |
| Services | `backend/services.py` | step guards, session rules, every read/write | **Model** (rules) |
| Models | `backend/models.py` | table definitions | **Model** (data shape) |
| Database plumbing | `backend/database.py` | engine, DB sessions, `Base` | infrastructure |
| Wiring | `backend/main.py` | create tables, exception → status mapping, attach routers, serve pages | composition root (not M, V or C) |

### 2.2 Why routers stay thin
Each route function in this project is **one line** that calls a service [CODE]. A router's job is HTTP: which method, which path, where parameters come from, which status code. If rules lived in routers ("a fat controller"):
- the same rule would be copied into `records.py` **and** `session_flow.py` (both use `get_review`'s Step 3 rule today, written once);
- rules couldn't be used or tested without HTTP.

A quick test: if a router function contains an `if` about **what is allowed** (not about HTTP), it belongs in `services.py`.

### 2.3 Why business rules belong in services
`services.py` raises `RecordNotFound`, `StepNotAllowed` and `SessionNotFound`, and never mentions HTTP [CODE]. `main.py` decides that these mean 404, 409 and 401. The same functions could therefore be called from a script, a scheduled job or a test.

### 2.4 Why schemas are separate from models
A **model** describes a **table row**: `NavRecord` has `id` and `created_at`, generated by the database. A **schema** describes **one message**: `RecordCreate` (what the browser may send: no `id`), `RecordOut` (what may leave the server). Keeping them separate means:
- the client can never set `id`;
- adding an internal column to a table won't leak it, unless you add it to `RecordOut`.

### 2.5 How models interact with PostgreSQL
`models.py` classes inherit `Base` (`database.py`), which registers their tables in `Base.metadata`. At start-up, `main.py` runs `Base.metadata.create_all(bind=engine)`, which creates missing tables. At request time, services use `db` (a SQLAlchemy `Session`) to `add`, `get`, `delete` and `commit` model objects. SQLAlchemy generates the SQL, and psycopg sends it to PostgreSQL. [CODE] [INFERRED for SQL generation]

### 2.6 How `main.py` initialises the application
Import `models` (register tables) → `create_all` (first DB connection) → `FastAPI(...)` → 3 exception handlers → 2 routers → `StaticFiles` mount (last). See COMPLETE_PROJECT_WALKTHROUGH.md §6.7.

### 2.7 How frontend pages are served
`app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")` [CODE]. URL path = file path under `frontend/`, and `/` serves `index.html`. Static files are read from disk on each request, so editing an HTML file needs **no server restart**: press F5. [INFERRED]

### 2.8 Same-origin communication
Pages and API share the origin `http://127.0.0.1:8000`, so:
- `api.js` can use relative paths like `/api/records`;
- the browser applies **no CORS** restrictions (CORS only applies across origins);
- cookies set by the API (`nav_session`) are sent automatically on later `fetch` calls (the default `credentials: "same-origin"` mode). [INFERRED: Fetch standard]

During development, pages were first served from port 5500 (a different origin), which required `CORSMiddleware` and `credentials: "include"`. Both were removed when FastAPI started serving the pages. [HISTORY]

---

## 3. Backend dependency diagram

```mermaid
flowchart TB
    UV["uvicorn backend.main:app"] --> MAIN["main.py"]
    MAIN -->|"include_router"| REC["routers/records.py"]
    MAIN -->|"include_router"| SES["routers/session_flow.py"]
    MAIN -->|"exception handlers use"| SVC["services.py"]
    MAIN -->|"create_all uses Base, engine"| DB["database.py"]
    MAIN -->|"import registers tables"| MOD["models.py"]
    REC -->|"Depends(get_db)"| DB
    SES -->|"Depends(get_db)"| DB
    REC -->|"body + response_model"| SCH["schemas.py"]
    SES -->|"body + response_model"| SCH
    REC -->|"calls"| SVC
    SES -->|"calls"| SVC
    SES -->|"type hint NavSession"| MOD
    SVC -->|"creates / loads"| MOD
    SVC -->|"type hint RecordCreate"| SCH
    MOD -->|"inherits Base"| DB
    DB -->|"load_dotenv"| ENV[".env DATABASE_URL"]
    DB -->|"create_engine + psycopg"| PG[("PostgreSQL")]
```

Arrow meanings: **"include_router"** = attaches the router's routes to the app · **"Depends(get_db)"** = FastAPI injects a DB session · **"body + response_model"** = Pydantic validates input and shapes output · **"calls"** = a router function calls a service function · **"creates / loads"** = services instantiate or query model classes · **"inherits Base"** = models register in `Base.metadata` · **"load_dotenv"** = reads `.env` · **"create_engine + psycopg"** = the actual database connection.

---

## 4. Frontend file dependency diagram

```mermaid
flowchart LR
    IDX["index.html"] -->|"link"| Q1["query-param/step1.html"]
    IDX -->|"link"| S1["session-storage/step1.html"]
    IDX -->|"link"| L1["local-storage/step1.html"]
    IDX -->|"link"| C1["cookie-session/step1.html"]
    Q1 -->|"location.assign with ?id"| Q2["query-param/step2.html"] -->|"location.assign with ?id"| Q3["query-param/step3.html"]
    S1 -->|"location.assign"| S2["session-storage/step2.html"] -->|"location.assign"| S3["session-storage/step3.html"]
    L1 -->|"location.assign"| L2["local-storage/step2.html"] -->|"location.assign"| L3["local-storage/step3.html"]
    C1 -->|"location.assign"| C2["cookie-session/step2.html"] -->|"location.assign"| C3["cookie-session/step3.html"]
    PAGES(["all 12 step pages"]) -->|"script src"| API["shared/api.js"]
    PAGES -->|"script src"| DBG["shared/debug.js"]
    PAGES -->|"link rel=stylesheet"| CSS["shared/style.css"]
    IDX -->|"script src / stylesheet"| DBG
```

**Arrows:** **link** = an `<a href>` in `index.html` · **location.assign** = forward navigation after a successful API call (adds a history entry) · **script src / stylesheet** = files each page loads. Not drawn, to keep the picture readable: guard redirects with `location.replace` back to `step1.html` / `step2.html`, and the "Start again" / "Change preference" links. [CODE]

---

## 5. Overall three-step flow

```mermaid
flowchart TD
    A["Step 1 page: enter name + email"] -->|"submit"| B{"Server: valid input?<br/>RecordCreate"}
    B -- "no: 422" --> A
    B -- "yes" --> C["services.create_record<br/>new nav_records row (db.add + db.commit)"]
    C --> D["Keep the id<br/>M1 URL / M2 sessionStorage / M3 localStorage / M4 session row + cookie"]
    D --> E["Step 2 page loads"]
    E --> F{"Record found?<br/>M4: valid session?"}
    F -- "no: 404 or 401" --> A
    F -- "yes" --> G["Choose daily / weekly / monthly"]
    G -->|"submit"| H{"Valid preference?<br/>PreferenceUpdate"}
    H -- "no: 422" --> G
    H -- "yes" --> I["services.set_preference<br/>preference saved (db.commit)"]
    I --> J["Step 3 page loads"]
    J --> K{"services.get_review<br/>preference set?"}
    K -- "no: 409" --> E
    K -- "yes" --> L["Show name, email, preference, created"]
    L -->|"Method 4 only: Log out"| M["services.delete_session<br/>cookie deleted"] --> A
```

---

## 6. Method 1: query parameter

**Idea:** the id is part of the page address. Every navigation writes it into the next URL, and every page reads it from its own URL.

### 6.1 Exact components per action [CODE]

| Action | HTML element | Listener | JS function | URL / storage operation | Helper | HTTP | Endpoint | Router | Service | DB operation | Response | Navigation |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| Step 1 submit | `form#details-form` | `submit` | unnamed async handler | builds `step2.html?id=${record.id}` | `apiRequest` | POST | `/api/records` | `create_record` | `create_record` | `db.add` → `commit` → `refresh` | 201 `RecordOut` | `location.assign(\`step2.html?id=${record.id}\`)` |
| Step 2 load | — | (script runs on load) | guard + `loadRecord()` | `new URLSearchParams(location.search).get("id")` | `apiRequest` | GET | `/api/records/{record_id}` | `read_record` | `get_record` | `db.get(NavRecord, id)` | 200 / 404 | 404 → `location.replace("step1.html")` |
| Step 2 submit | `form#preference-form` | `submit` | unnamed async handler | reuses `id` | `apiRequest` | PATCH | `/api/records/{record_id}/preference` | `update_preference` | `set_preference` | get → set → `commit` → `refresh` | 200 / 404 / 422 | `location.assign(\`step3.html?id=${id}\`)` |
| Step 3 load | `a#change-link` (href rebuilt) | (script runs on load) | guard + `loadReview()` | `URLSearchParams…get("id")` | `apiRequest` | GET | `/api/records/{record_id}/review` | `review_record` | `get_review` | `db.get(NavRecord, id)` | 200 / 404 / 409 | 404 → step1, 409 → `replace(\`step2.html?id=${id}\`)` |

### 6.2 The 20 questions

| # | Question | Answer | Label |
|---|---|---|---|
| 1 | How is the record created? | Step 1 submit → `POST /api/records` → `records.create_record` → `services.create_record` → new `NavRecord`, `db.add`, `db.commit`, `db.refresh` | [CODE] |
| 2 | How is the id received? | in the 201 JSON body (`RecordOut.id`). `apiRequest` returns the parsed object | [CODE] |
| 3 | Which function obtains it? | the unnamed submit handler in `query-param/step1.html` (`const record = await apiRequest(...)`) | [CODE] |
| 4 | Where is it stored/transported? | **in the URL query string** `?id=…`. Nowhere else | [CODE] |
| 5 | What navigates to Step 2? | `location.assign(\`step2.html?id=${record.id}\`)` in the same handler | [CODE] |
| 6 | What retrieves it on Step 2? | top-level statement `new URLSearchParams(location.search).get("id")` | [CODE] |
| 7 | How does it reach FastAPI? | JS inserts it into the **path**: `/api/records/${id}`. FastAPI reads `record_id: int` | [CODE] |
| 8 | How does the backend validate it? | int conversion (non-number → 422) [INFERRED: FastAPI]; existence via `get_record` → 404. **No ownership check** | [CODE] |
| 9 | How does Step 3 retrieve it? | the same `URLSearchParams` line in `query-param/step3.html` | [CODE] |
| 10 | How does the server identify the record? | `db.get(NavRecord, record_id)`, using the id from the path | [CODE] |
| 11 | Missing id? | the client guard regex fails → `location.replace("step1.html")`. No API call is made | [CODE] |
| 12 | Invalid id (`abc`)? | the client guard → Step 1. Calling the API directly with `abc` → 422 | [CODE] / [INFERRED] |
| 13 | User modifies the id? | to another **existing** id: that person's record is shown (**IDOR**). To a non-existent id: 404 → Step 1 | [CODE] |
| 14 | Record doesn't exist? | 404 `{"detail":"Record not found"}` → `location.replace("step1.html")` | [CODE] |
| 15 | Page refresh? | the URL still contains the id: the script runs again and refetches. Works | [CODE] + [INFERRED] |
| 16 | New tab? | works if the link carries `?id` (`change-link` on Step 3 does). "Start again" deliberately has no id | [CODE] |
| 17 | Browser restart? | works if you reopen the URL (history or bookmark): the id is in the URL, the record is in PostgreSQL | [INFERRED] |
| 18 | Back button? | each history entry has its **own** URL and id. The page may be restored from the back/forward cache without rerunning scripts; otherwise it reloads and refetches | [INFERRED: browser] |
| 19 | After logout? | **no logout exists** in Method 1 | [CODE] |
| 20 | After session expiry? | **no session exists.** The id never expires | [CODE] |

### 6.3 Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant S1 as query-param/step1.html
    participant S2 as query-param/step2.html
    participant S3 as query-param/step3.html
    participant A as shared/api.js apiRequest()
    participant R as routers/records.py
    participant M as main.py exception handlers
    participant SV as services.py
    participant DB as PostgreSQL nav_records

    U->>S1: submit details-form
    S1->>A: apiRequest("/api/records", "POST", {name, email})
    A->>R: POST /api/records
    R->>SV: create_record() calls services.create_record(db, data)
    SV->>DB: db.add(NavRecord) then db.commit() then db.refresh(record)
    DB-->>SV: row incl. generated id
    R-->>A: 201 RecordOut JSON {id, name, email, preference, created_at}
    A-->>S1: record
    S1->>S2: location.assign(`step2.html?id=${record.id}`)
    Note over S2: id = new URLSearchParams(location.search).get("id")<br/>client guard: /^\d+$/ fails gives location.replace("step1.html")
    S2->>A: loadRecord() calls apiRequest(`/api/records/${id}`)
    A->>R: GET /api/records/{record_id}
    R->>SV: read_record() calls get_record(db, record_id)
    SV->>DB: db.get(NavRecord, record_id)
    alt no row
        SV--xM: raise RecordNotFound
        M-->>A: 404 {"detail": "Record not found"}
        A-->>S2: error.status 404 gives location.replace("step1.html")
    else row found
        R-->>A: 200 RecordOut
        A-->>S2: show greeting, preselect preference
    end
    U->>S2: submit preference-form
    S2->>A: apiRequest(`/api/records/${id}/preference`, "PATCH", {preference})
    A->>R: PATCH /api/records/{record_id}/preference
    R->>SV: update_preference() calls set_preference()
    SV->>DB: get_record() then record.preference = value then db.commit() then db.refresh()
    R-->>A: 200 RecordOut
    S2->>S3: location.assign(`step3.html?id=${id}`)
    Note over S3: id read again from URLSearchParams + same regex guard
    S3->>A: loadReview() calls apiRequest(`/api/records/${id}/review`)
    A->>R: GET /api/records/{record_id}/review
    R->>SV: review_record() calls get_review()
    SV->>DB: get_record() uses db.get(NavRecord, record_id)
    alt preference is None
        SV--xM: raise StepNotAllowed
        M-->>A: 409 {"detail": "Choose a preference before reviewing."}
        A-->>S3: location.replace(`step2.html?id=${id}`)
    else preference set
        R-->>A: 200 RecordOut
        A-->>S3: render summary
    end
```

---

## 7. Method 2: sessionStorage

**Idea:** the id is kept in the browser's **per-tab** storage under the key `recordId`. URLs are clean (`step2.html`).

### 7.1 Exact components per action [CODE]

| Action | Element / listener | JS function | Storage operation | Endpoint | Router → Service | Navigation |
|---|---|---|---|---|---|---|
| Step 1 submit | `form#details-form` / `submit` | unnamed handler | `sessionStorage.setItem("recordId", record.id)` | `POST /api/records` | `create_record` → `create_record` | `location.assign("step2.html")` |
| Step 2 load | (on load) | guard + `loadRecord()` | `sessionStorage.getItem("recordId")` | `GET /api/records/{record_id}` | `read_record` → `get_record` | 404 → `replace("step1.html")` |
| Step 2 submit | `form#preference-form` / `submit` | unnamed handler | (uses `id`) | `PATCH /api/records/{record_id}/preference` | `update_preference` → `set_preference` | `location.assign("step3.html")` |
| Step 3 load | (on load) | guard + `loadReview()` | `sessionStorage.getItem("recordId")` | `GET /api/records/{record_id}/review` | `review_record` → `get_review` | 404 → step1, 409 → `replace("step2.html")` |

The helper (`apiRequest`), HTTP methods, DB operations and responses are identical to Method 1.

### 7.2 The 20 questions (answers that differ from Method 1 are in **bold**)

| # | Answer | Label |
|---|---|---|
| 1–3 | same as Method 1 (`POST /api/records`, 201 JSON, the unnamed submit handler) | [CODE] |
| 4 | **`sessionStorage`, key `"recordId"`, stored as a string** | [CODE] |
| 5 | **`location.assign("step2.html")`**, right after `setItem` | [CODE] |
| 6 | **`sessionStorage.getItem("recordId")`** | [CODE] |
| 7–8 | same as Method 1: JS puts it into the path; FastAPI int check; `get_record` existence; no ownership check | [CODE] |
| 9 | **`sessionStorage.getItem("recordId")` in step3** | [CODE] |
| 10 | `db.get(NavRecord, record_id)` | [CODE] |
| 11 | missing (`null`) → regex fails → `replace("step1.html")` | [CODE] |
| 12 | invalid → regex fails → Step 1 | [CODE] |
| 13 | **editing the value in DevTools → Application → Session Storage** shows another person's record (IDOR). Less visible than a URL, **not more secure** | [CODE] + [INFERRED] |
| 14 | 404 → Step 1 | [CODE] |
| 15 | refresh: sessionStorage survives reloads in the same tab → works | [INFERRED: Web Storage behaviour] |
| 16 | **new tab: usually starts with empty sessionStorage → Step 1.** "Duplicate tab" copies it. Exact behaviour is browser-dependent | [INFERRED] |
| 17 | **browser restart: storage gone → Step 1** (unless the browser restores the session) | [INFERRED] |
| 18 | Back: the tab has **one** current value, shared by all its history entries | [CODE] + [INFERRED] |
| 19 | no logout exists. The value is never removed by code (`removeItem` appears nowhere) | [CODE] |
| 20 | no expiry. It's cleared only when the tab closes | [INFERRED] |

### 7.3 Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant S1 as session-storage/step1.html
    participant ST as sessionStorage (browser)
    participant S2 as session-storage/step2.html
    participant S3 as session-storage/step3.html
    participant A as shared/api.js apiRequest()
    participant R as routers/records.py
    participant M as main.py exception handlers
    participant SV as services.py
    participant DB as PostgreSQL nav_records

    U->>S1: submit details-form
    S1->>A: apiRequest("/api/records", "POST", {name, email})
    A->>R: POST /api/records
    R->>SV: create_record() calls services.create_record(db, data)
    SV->>DB: db.add(NavRecord) then db.commit() then db.refresh(record)
    DB-->>SV: row incl. generated id
    R-->>A: 201 RecordOut JSON {id, ...}
    A-->>S1: record
    S1->>ST: sessionStorage.setItem("recordId", record.id)
    S1->>S2: location.assign("step2.html")
    S2->>ST: id = sessionStorage.getItem("recordId")
    Note over S2: client guard: /^\d+$/ fails gives location.replace("step1.html")
    S2->>A: loadRecord() calls apiRequest(`/api/records/${id}`)
    A->>R: GET /api/records/{record_id}
    R->>SV: read_record() calls get_record(db, record_id)
    SV->>DB: db.get(NavRecord, record_id)
    alt no row
        SV--xM: raise RecordNotFound
        M-->>A: 404
        A-->>S2: location.replace("step1.html")
    else row found
        R-->>A: 200 RecordOut
        A-->>S2: show greeting, preselect preference
    end
    U->>S2: submit preference-form
    S2->>A: apiRequest(`/api/records/${id}/preference`, "PATCH", {preference})
    A->>R: PATCH /api/records/{record_id}/preference
    R->>SV: update_preference() calls set_preference()
    SV->>DB: get_record() then record.preference = value then db.commit() then db.refresh()
    R-->>A: 200 RecordOut
    S2->>S3: location.assign("step3.html")
    S3->>ST: id = sessionStorage.getItem("recordId")
    S3->>A: loadReview() calls apiRequest(`/api/records/${id}/review`)
    A->>R: GET /api/records/{record_id}/review
    R->>SV: review_record() calls get_review()
    SV->>DB: get_record() uses db.get(NavRecord, record_id)
    alt preference is None
        SV--xM: raise StepNotAllowed
        M-->>A: 409
        A-->>S3: location.replace("step2.html")
    else preference set
        R-->>A: 200 RecordOut
        A-->>S3: render summary
    end
```

---

## 8. Method 3: localStorage

**Idea:** like Method 2, but the storage is shared by **all tabs** of the origin and **never expires**.

### 8.1 Exact components per action [CODE]
Identical to section 7.1, with **`localStorage.setItem("recordId", record.id)`** in Step 1 and **`localStorage.getItem("recordId")`** in Steps 2 and 3.

### 8.2 The 20 questions (differences from Method 2 in **bold**)

| # | Answer | Label |
|---|---|---|
| 1–3, 5, 7–12, 14 | same as Method 2 | [CODE] |
| 4 | **`localStorage`, key `"recordId"`** | [CODE] |
| 6, 9 | **`localStorage.getItem("recordId")`** | [CODE] |
| 13 | editing it in DevTools → Application → **Local Storage** shows another record (IDOR) | [CODE] + [INFERRED] |
| 15 | refresh: works | [INFERRED] |
| 16 | **new tab: works.** Every tab sees the same value | [INFERRED] |
| 17 | **browser restart: still works.** localStorage persists | [INFERRED] |
| 18 | Back: one value for the **whole site**. If another tab started a new flow, Back shows that newer record | [CODE] + [INFERRED] |
| 19 | no logout. Never removed by code | [CODE] |
| 20 | **never expires.** Stale ids stay until overwritten or the site data is cleared | [CODE] + [INFERRED] |
| extra | **two flows in two tabs conflict: "last writer wins."** Tab 2's Step 1 overwrites `recordId`, and tab 1 then shows tab 2's record after a reload or on Step 3 | [CODE] + [INFERRED] |

### 8.3 Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant S1 as local-storage/step1.html
    participant ST as localStorage (browser)
    participant S2 as local-storage/step2.html
    participant S3 as local-storage/step3.html
    participant A as shared/api.js apiRequest()
    participant R as routers/records.py
    participant M as main.py exception handlers
    participant SV as services.py
    participant DB as PostgreSQL nav_records

    U->>S1: submit details-form
    S1->>A: apiRequest("/api/records", "POST", {name, email})
    A->>R: POST /api/records
    R->>SV: create_record() calls services.create_record(db, data)
    SV->>DB: db.add(NavRecord) then db.commit() then db.refresh(record)
    DB-->>SV: row incl. generated id
    R-->>A: 201 RecordOut JSON {id, ...}
    A-->>S1: record
    S1->>ST: localStorage.setItem("recordId", record.id)
    S1->>S2: location.assign("step2.html")
    S2->>ST: id = localStorage.getItem("recordId")
    Note over S2: client guard: /^\d+$/ fails gives location.replace("step1.html")
    S2->>A: loadRecord() calls apiRequest(`/api/records/${id}`)
    A->>R: GET /api/records/{record_id}
    R->>SV: read_record() calls get_record(db, record_id)
    SV->>DB: db.get(NavRecord, record_id)
    alt no row
        SV--xM: raise RecordNotFound
        M-->>A: 404
        A-->>S2: location.replace("step1.html")
    else row found
        R-->>A: 200 RecordOut
        A-->>S2: show greeting, preselect preference
    end
    U->>S2: submit preference-form
    S2->>A: apiRequest(`/api/records/${id}/preference`, "PATCH", {preference})
    A->>R: PATCH /api/records/{record_id}/preference
    R->>SV: update_preference() calls set_preference()
    SV->>DB: get_record() then record.preference = value then db.commit() then db.refresh()
    R-->>A: 200 RecordOut
    S2->>S3: location.assign("step3.html")
    S3->>ST: id = localStorage.getItem("recordId")
    S3->>A: loadReview() calls apiRequest(`/api/records/${id}/review`)
    A->>R: GET /api/records/{record_id}/review
    R->>SV: review_record() calls get_review()
    SV->>DB: get_record() uses db.get(NavRecord, record_id)
    alt preference is None
        SV--xM: raise StepNotAllowed
        M-->>A: 409
        A-->>S3: location.replace("step2.html")
    else preference set
        R-->>A: 200 RecordOut
        A-->>S3: render summary
    end
```

---

## 9. Method 4: cookie + server session

**Idea:** the pages hold **no id at all**. The server creates a row in `nav_sessions` (random `token` → `record_id`) and gives the browser a cookie containing only the token. The browser sends that cookie automatically, and the server looks up the record itself.

### 9.1 Exact components per action [CODE]

| Action | Element / listener | JS function | Cookie / storage | Endpoint | Router (+ dependency) | Service(s) | DB operations | Response | Navigation |
|---|---|---|---|---|---|---|---|---|---|
| Step 1 submit | `form#details-form` / `submit` | unnamed handler | **response sets** `nav_session` | `POST /api/session/record` | `start_flow` | `create_record`, `create_session` | `NavRecord` add/commit/refresh, `NavSession` add/commit | 201 + `Set-Cookie` | `location.assign("step2.html")` |
| Step 2 load | (on load) | `loadRecord()` | browser **sends** `Cookie: nav_session=…` | `GET /api/session/record` | `read_my_record` (+ `current_session`) | `get_valid_session`, `get_record` | `db.get(NavSession, token)`, `db.get(NavRecord, id)` | 200 / 401 | 401 → `replace("step1.html")` |
| Step 2 submit | `form#preference-form` / `submit` | unnamed handler | sends cookie | `PATCH /api/session/record/preference` | `update_my_preference` (+ `current_session`) | `get_valid_session`, `set_preference` | gets, set, commit, refresh | 200 / 401 / 422 | `location.assign("step3.html")` |
| Step 3 load | (on load) | `loadReview()` | sends cookie | `GET /api/session/record/review` | `review_my_record` (+ `current_session`) | `get_valid_session`, `get_review` | `db.get` × 2 | 200 / 401 / 409 | 401 → step1, 409 → step2 |
| Logout | `button#logout` / `click` | unnamed handler | **response deletes** cookie | `POST /api/session/logout` | `logout` | `delete_session` | `db.get`, `db.delete`, `commit` | 204 | `location.replace("step1.html")` |
| Back (page cache) | `window` / `pageshow` | unnamed handler | — | — | — | — | — | — | `location.reload()` if `event.persisted` |

### 9.2 The 20 questions

| # | Answer | Label |
|---|---|---|
| 1 | `start_flow` → `services.create_record` (record) → `services.create_session(db, record.id)` (session row) → `response.set_cookie(...)` | [CODE] |
| 2 | the record id is in the JSON body, **but the page ignores it**. What matters is the `Set-Cookie: nav_session=<token>` header | [CODE] |
| 3 | **no JavaScript obtains anything.** The browser stores the cookie automatically | [CODE] + [INFERRED] |
| 4 | browser: cookie `nav_session` = random token (HttpOnly). Server: row in `nav_sessions` (`token`, `record_id`, `expires_at`) | [CODE] |
| 5 | `location.assign("step2.html")` in the Step 1 handler | [CODE] |
| 6 | **nothing on the page retrieves an id.** On the server, `current_session()` reads the cookie with `Cookie(alias="nav_session")` | [CODE] |
| 7 | the browser adds `Cookie: nav_session=…` to same-origin requests automatically. No id in the URL or body | [INFERRED: browser] |
| 8 | `get_valid_session`: a token was sent, the row exists, and `expires_at` is in the future (else 401). Then `get_record` (404) and `get_review` (409) | [CODE] |
| 9 | same as Step 2: the server reads the cookie | [CODE] |
| 10 | `user_session.record_id` (from the session row) → `db.get(NavRecord, record_id)` | [CODE] |
| 11 | missing cookie → `token=None` → `SessionNotFound` → 401 → `replace("step1.html")` | [CODE] |
| 12 | invalid token → no matching row → 401 → Step 1 | [CODE] |
| 13 | **modified token → 401.** The user cannot choose another record. (A **stolen valid** token would still work, which is why HttpOnly and expiry matter) | [CODE] |
| 14 | if a record is deleted (by hand), `ON DELETE CASCADE` also deletes its sessions → 401 → Step 1 [INFERRED: PostgreSQL FK]. A 404 can only occur if a session somehow points to a missing record; the page then shows "Record not found" (only 401 redirects on Step 2) | [CODE] + [INFERRED] |
| 15 | refresh: the cookie is sent again → works | [INFERRED] |
| 16 | new tab: the cookie is shared by all tabs → works | [INFERRED] |
| 17 | browser restart: the cookie has `Max-Age=1800`, so it survives within 30 minutes, **and** the server row must still be unexpired | [CODE] + [INFERRED] |
| 18 | Back: on a page-cache restore, the `pageshow` handler calls `location.reload()` and the guard asks the server again. Otherwise it's a normal load with the guard | [CODE] |
| 19 | logout: the session row is deleted and the cookie is deleted. Any later request → 401 → Step 1. **The record itself is kept** | [CODE] |
| 20 | expiry: server side, `expires_at <= now` → 401, even if the cookie still exists. Browser side, after `Max-Age` the cookie is dropped and not sent → 401 | [CODE] + [INFERRED] |
| extra | two flows in two tabs: the second Step 1 **replaces** the cookie, so both tabs now belong to the second record. The first session row remains in the database until it expires | [INFERRED] |

### 9.3 Sequence diagram

```mermaid
sequenceDiagram
    autonumber
    actor U as User
    participant S1 as cookie-session/step1.html
    participant S2 as cookie-session/step2.html
    participant S3 as cookie-session/step3.html
    participant A as shared/api.js apiRequest()
    participant R as routers/session_flow.py
    participant M as main.py exception handlers
    participant SV as services.py
    participant DB as PostgreSQL nav_records + nav_sessions

    U->>S1: submit details-form
    S1->>A: apiRequest("/api/session/record", "POST", {name, email})
    A->>R: POST /api/session/record
    R->>SV: start_flow() calls services.create_record(db, data)
    SV->>DB: db.add(NavRecord) then db.commit() then db.refresh(record)
    R->>SV: services.create_session(db, record.id)
    SV->>DB: db.add(NavSession token, record_id, expires_at) then db.commit()
    R-->>A: 201 RecordOut + Set-Cookie nav_session=token (HttpOnly, SameSite=lax, Max-Age=1800)
    A-->>S1: record (not used by the page)
    S1->>S2: location.assign("step2.html")
    Note over S2: no id anywhere in the page. Browser adds Cookie nav_session automatically
    S2->>A: loadRecord() calls apiRequest("/api/session/record")
    A->>R: GET /api/session/record + Cookie header
    R->>SV: current_session() dependency calls get_valid_session(db, token)
    SV->>DB: db.get(NavSession, token) + expires_at check in Python
    alt no cookie, unknown token or expired
        SV--xM: raise SessionNotFound
        M-->>A: 401 {"detail": "No valid session. Please start again."}
        A-->>S2: location.replace("step1.html")
    else valid session
        R->>SV: read_my_record() calls get_record(db, user_session.record_id)
        SV->>DB: db.get(NavRecord, record_id)
        R-->>A: 200 RecordOut
        A-->>S2: show greeting, preselect preference
    end
    U->>S2: submit preference-form
    S2->>A: apiRequest("/api/session/record/preference", "PATCH", {preference})
    A->>R: PATCH /api/session/record/preference + Cookie
    R->>SV: current_session() then update_my_preference() calls set_preference()
    SV->>DB: db.get(NavSession), db.get(NavRecord), set preference, db.commit(), db.refresh()
    R-->>A: 200 RecordOut
    S2->>S3: location.assign("step3.html")
    S3->>A: loadReview() calls apiRequest("/api/session/record/review")
    A->>R: GET /api/session/record/review + Cookie
    R->>SV: current_session() then review_my_record() calls get_review()
    alt 401 (session) or 409 (no preference)
        SV--xM: raise SessionNotFound or StepNotAllowed
        M-->>A: 401 or 409
        A-->>S3: 401 gives replace("step1.html"), 409 gives replace("step2.html")
    else ok
        R-->>A: 200 RecordOut
        A-->>S3: render summary
    end
    U->>S3: click logout button
    S3->>A: apiRequest("/api/session/logout", "POST")
    A->>R: POST /api/session/logout + Cookie
    R->>SV: logout() calls delete_session(db, token)
    SV->>DB: db.get(NavSession, token) then db.delete() then db.commit()
    R-->>A: 204 + Set-Cookie that deletes nav_session (response.delete_cookie)
    A-->>S3: null
    S3->>S1: location.replace("step1.html")
    Note over S2,S3: pageshow with event.persisted (Back from page cache) gives location.reload()
```

---

## 10. Client guards and server guards

```mermaid
flowchart TD
    START["Step 2 or Step 3 page loads"] --> M4{"Method 4?"}
    M4 -- "no (Methods 1-3)" --> CG{"Client guard:<br/>id matches /^\d+$/ ?"}
    CG -- "no" --> R1["location.replace('step1.html')<br/>no request sent"]
    CG -- "yes" --> CALL13["apiRequest to /api/records/{id}..."]
    M4 -- "yes" --> CALL4["apiRequest to /api/session/record..."]
    CALL4 --> SG0{"Server: get_valid_session<br/>cookie + row + not expired?"}
    SG0 -- "no" --> E401["401"] --> R1
    SG0 -- "yes" --> SG1
    CALL13 --> SG1{"Server: get_record<br/>row exists?"}
    SG1 -- "no" --> E404["404"] --> R1b["Methods 1-3: replace('step1.html')<br/>Method 4: message shown"]
    SG1 -- "yes" --> STEP3{"Step 3 request?"}
    STEP3 -- "no" --> OK["200: page renders"]
    STEP3 -- "yes" --> SG2{"Server: get_review<br/>preference set?"}
    SG2 -- "no" --> E409["409"] --> R2["location.replace('step2.html')<br/>(M1 keeps ?id)"]
    SG2 -- "yes" --> OK
```

- **Client guards** (in the pages) give a smooth experience: no pointless request, and a friendly redirect. They **can be bypassed**, because anyone can call the API directly or edit the page.
- **Server guards** (in `services.py`) are the real rules. They run no matter who calls the API.
- In Methods 1–3 **the client** decides where to go next, and the server only says yes or no (client-driven navigation, server-enforced rules). [CODE]

---

## 11. Side-by-side comparison

| | 1. Query param | 2. sessionStorage | 3. localStorage | 4. Cookie + server session |
|---|---|---|---|---|
| Id kept in | URL | browser, per tab | browser, all tabs | PostgreSQL (`nav_sessions.record_id`) |
| Browser holds | the id (visible) | the id | the id | random token (HttpOnly cookie) |
| Who reads it | page JS | page JS | page JS | server (`current_session`) |
| How it reaches the API | JS puts it in the path | JS puts it in the path | JS puts it in the path | `Cookie` header, sent automatically |
| API router | `records.py` | `records.py` | `records.py` | `session_flow.py` |
| Refresh | works | works | works | works |
| New tab | works (if link has id) | usually Step 1 | works | works |
| Two flows at once | independent | independent | conflict | conflict |
| Browser restart | works via URL | lost | works | works within 30 min |
| Share link | shares access | doesn't work | doesn't work for others | doesn't share access |
| Tampering | any record (IDOR) | any record (IDOR) | any record (IDOR) | 401 |
| Server can end it | no | no | no | yes (expiry, logout) |
| Real-world use | search/filter/pagination links | per-tab wizards, form drafts | preferences, drafts, guest carts | logins, carts, anything that must not be faked |

The behaviour rows (refresh, new tab, …) are **[INFERRED]** from code + browser rules. During development these were taught as expected results; they weren't recorded as observed runs. Use TESTING_AND_TROUBLESHOOTING.md to verify them yourself.
