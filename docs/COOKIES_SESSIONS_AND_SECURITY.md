# Cookies, Sessions and Security: Navigation POC

Browser storage, cookies, the server-side session in Method 4, and the security ideas behind them, each explained with the real code of this project.

> Labels: **[CODE]** read in source · **[RUNTIME]** observed while running · **[INFERRED]** documented library/browser behaviour, not observed here · **[UNKNOWN]** not determinable from the files · **[HISTORY]** from the development conversation.

## Contents
1. [Browser storage (Methods 2 and 3)](#1-browser-storage-methods-2-and-3)
2. [Cookies](#2-cookies)
3. [The server-side session, step by step](#3-the-server-side-session-step-by-step)
4. [Cookie attributes used here](#4-cookie-attributes-used-here)
5. [Cookie expiry vs. server-side expiry](#5-cookie-expiry-vs-server-side-expiry)
6. [Cookie and session lifecycle diagram](#6-cookie-and-session-lifecycle-diagram)
7. [IDOR: why hiding an id is not protection](#7-idor-why-hiding-an-id-is-not-protection)
8. [Client-side guards vs. server-side guards](#8-client-side-guards-vs-server-side-guards)
9. [CSRF](#9-csrf)
10. [Origin, site and CORS](#10-origin-site-and-cors)
11. [The Back button, location.replace and the back/forward cache](#11-the-back-button-locationreplace-and-the-backforward-cache)
12. [What the browser controls vs. what the server must enforce](#12-what-the-browser-controls-vs-what-the-server-must-enforce)
13. [Intended vs. verified protections](#13-intended-vs-verified-protections)
14. [Before anything like this goes to production](#14-before-anything-like-this-goes-to-production)

---

## 1. Browser storage (Methods 2 and 3)

**What:** the Web Storage API gives every **origin** two key/value stores. Values are always **strings**.

| | `sessionStorage` (Method 2) | `localStorage` (Method 3) |
|---|---|---|
| Scope | one origin **and one tab** | one origin, **all tabs** |
| Lifetime | until the tab closes | until code or the user clears it (no expiry) |
| Sent to the server automatically? | **no** | **no** |
| Readable by any JavaScript on the page? | **yes** | **yes** |
| Code in this POC [CODE] | `sessionStorage.setItem("recordId", record.id)` / `getItem` | `localStorage.setItem("recordId", record.id)` / `getItem` |
| Ever removed by code? | no (`removeItem` appears nowhere) [CODE] | no [CODE] |

**Security consequences:**
- **Anyone at the keyboard can change it.** DevTools → Application → Storage → double-click the value. The pages then request another record, and the server serves it (see IDOR). [CODE] + [INFERRED]
- **Any script running on the page can read it.** If an attacker ever injected JavaScript into the page (XSS), storage would be readable. The POC reduces XSS risk by always writing data with `textContent`, never `innerHTML`. [CODE]
- **Storage is per origin.** `http://127.0.0.1:8000` and `http://localhost:8000` have **separate** storage. [INFERRED]

---

## 2. Cookies

**What:** a cookie is a small `name=value` that a **server** asks the browser to keep, using a **response header**:
```
Set-Cookie: nav_session=<random token>; HttpOnly; Max-Age=1800; Path=/; SameSite=lax
```
After that, the browser **automatically** adds a **request header** to every matching request:
```
Cookie: nav_session=<random token>
```
Your JavaScript does nothing. That automatic sending is both the convenience and the risk (see CSRF).

**Scope:** cookies belong to a **host** (`127.0.0.1`) and **ignore the port**. A cookie set by `:8000` would also be sent to `:5500` on the same host. [INFERRED: RFC 6265] Storage is the opposite: it's separated by port, because origins include the port.

**In this POC [CODE]:**

| Where | Code |
|---|---|
| Issued | `session_flow.start_flow` → `response.set_cookie(key=COOKIE_NAME, value=user_session.token, max_age=…, httponly=True, samesite="lax", secure=False)` |
| Read | `session_flow.current_session` and `session_flow.logout` → `token: str \| None = Cookie(default=None, alias=COOKIE_NAME)` |
| Deleted | `session_flow.logout` → `response.delete_cookie(COOKIE_NAME)` |
| Name | `COOKIE_NAME = "nav_session"` |

---

## 3. The server-side session, step by step

**Why a random token instead of the record id?** A record id is **sequential** (1, 2, 3…), so anyone can guess another one. `secrets.token_urlsafe(32)` produces about 43 random characters (256 bits of randomness), which nobody can guess. The token means nothing by itself. Only the server's table connects it to a record (the coat-check ticket). [CODE]

| Stage | What happens | Code [CODE] |
|---|---|---|
| **Create** | new row: random token, the record's id, expiry = now (UTC) + 30 min | `services.create_session(db, record_id)` → `NavSession(token=secrets.token_urlsafe(32), record_id=record_id, expires_at=datetime.now(timezone.utc) + SESSION_LIFETIME)` → `db.add` → `db.commit` |
| **Store** | table `nav_sessions` (`token` PK, `record_id` FK → `nav_records.id`, `created_at`, `expires_at`) | `models.NavSession` |
| **Issue** | `Set-Cookie: nav_session=<token>` on the 201 response | `session_flow.start_flow` → `response.set_cookie(...)` |
| **Send** | the browser adds `Cookie: nav_session=<token>` to every request to `127.0.0.1` | browser [INFERRED] |
| **Read** | FastAPI extracts the cookie value into `token` (`None` if absent) | `current_session(token = Cookie(default=None, alias=COOKIE_NAME), …)` |
| **Look up** | primary-key lookup by token | `services.get_valid_session` → `db.get(NavSession, token)` |
| **Validate** | refuse if no token, no row, or `expires_at <= now` → `SessionNotFound` → **401** | `get_valid_session` + `main.session_not_found` |
| **Find the record** | `user_session.record_id` → `services.get_record` / `get_review` / `set_preference` | `read_my_record`, `review_my_record`, `update_my_preference` |
| **Step access** | Step 2: record exists (404). Step 3: preference set (409) | `services.get_record`, `services.get_review` |
| **Logout** | delete the row, expire the cookie | `logout` → `services.delete_session` (`db.delete` + `db.commit`) + `response.delete_cookie(COOKIE_NAME)` |
| **Invalidation** | once the row is gone, the same token gets 401 **everywhere**, even if someone copied it | `get_valid_session` finds no row |

**Signed-cookie sessions (not used):** an alternative design stores the data itself in a signed cookie, with no table (Starlette's `SessionMiddleware`). It was started during development and then dropped for simplicity [HISTORY]. Its leftover files aren't wired in [CODE]. The table design used here has one big advantage: **the server can end a session immediately** by deleting the row.

---

## 4. Cookie attributes used here

| Attribute | Value in this POC | What it means | Source |
|---|---|---|---|
| **HttpOnly** | set (`httponly=True`) | JavaScript can't read the cookie (`document.cookie` doesn't show it). An injected script can't steal the token. The debug panel's "Cookies visible to JS" row stays `(none)` | [CODE] |
| **Secure** | **not set** (`secure=False`) | the cookie is also sent over plain `http://`. Needed for local `http://127.0.0.1`. **Must be `True` in production** (HTTPS only), as the code comment says | [CODE] |
| **SameSite** | `lax` | the cookie is **not** sent on cross-site background requests (`fetch`, form POSTs from another site), but **is** sent when the user follows a link to the site | [CODE] + [INFERRED: browser rules] |
| **Path** | not set in code. Starlette's default is `/` | sent for every path on the host | [INFERRED: Starlette default; check in DevTools → Application → Cookies] |
| **Max-Age** | `1800` (`int(SESSION_LIFETIME.total_seconds())`) | the browser deletes the cookie 30 minutes after receiving it. Because it has a Max-Age, it's a **persistent** cookie, so it survives a browser restart | [CODE] |
| **Expires** | not set in code | Max-Age is used instead. DevTools still shows a computed expiry time | [CODE] / [INFERRED] |
| **Domain** | not set | a *host-only* cookie for `127.0.0.1` | [CODE] / [INFERRED] |

**On logout,** `response.delete_cookie("nav_session")` sends a `Set-Cookie` for the same name that has already expired, so the browser removes it. [INFERRED: Starlette behaviour; you can see the header in DevTools → Network → logout → Response Headers]

---

## 5. Cookie expiry vs. server-side expiry

| | Cookie `Max-Age` | Row `expires_at` |
|---|---|---|
| Who enforces it | the **browser** | the **server** (`get_valid_session`) |
| Can the user change it? | **yes**: anyone can keep or recreate a cookie | **no** |
| What happens when it passes | the browser stops sending the cookie → `token=None` → 401 | the server refuses the token → 401 |
| Set in | `start_flow` (`max_age=1800`) | `create_session` (`now + SESSION_LIFETIME`) |

Both use `SESSION_LIFETIME = timedelta(minutes=30)`, so they normally agree. **Only the server's check is security.** A copied token sent with `curl` after the cookie's Max-Age is still accepted until `expires_at`, and refused after it. [CODE] + [INFERRED]

The row is **not deleted** when it expires. It's only refused. Cleanup is `CALL nav_delete_expired_sessions();` (`backend/sql/procedures.sql`). [CODE]

---

## 6. Cookie and session lifecycle diagram

```mermaid
sequenceDiagram
    autonumber
    participant B as Browser (cookie jar)
    participant F as FastAPI session_flow.py
    participant S as services.py
    participant DB as nav_sessions
    Note over B,DB: Create and issue
    B->>F: POST /api/session/record (no cookie yet)
    F->>S: create_record then create_session(db, record.id)
    S->>DB: new row with token, record_id, expires_at (db.add + db.commit)
    F-->>B: 201 + Set-Cookie nav_session=token, HttpOnly, SameSite=lax, Max-Age=1800
    Note over B,DB: Every later request
    B->>F: GET /api/session/record with Cookie nav_session=token
    F->>S: current_session calls get_valid_session(db, token)
    S->>DB: db.get(NavSession, token)
    alt valid and not expired
        S-->>F: NavSession (record_id)
        F-->>B: 200 RecordOut
    else missing, unknown or expired
        S-->>F: SessionNotFound
        F-->>B: 401 (page goes to step1.html)
    end
    Note over B,DB: Logout
    B->>F: POST /api/session/logout with Cookie
    F->>S: delete_session(db, token)
    S->>DB: db.delete + db.commit
    F-->>B: 204 + Set-Cookie expiring nav_session
    Note over B: cookie removed. After Max-Age the browser also drops it on its own
```

---

## 7. IDOR: why hiding an id is not protection

**IDOR** (Insecure Direct Object Reference): the server gives out an object just because the request **names** it, without checking that the requester is **allowed** to see it.

**The real example in this POC [CODE]:** `GET /api/records/{record_id}` → `records.read_record` → `services.get_record` → `db.get(NavRecord, record_id)`. Nothing checks *who* is asking. So opening `http://127.0.0.1:8000/api/records/1` in any browser, or `curl.exe http://127.0.0.1:8000/api/records/1`, returns that person's name and email. The same applies to `PATCH …/preference`, so **anyone can change anyone's preference**. [CODE] + [INFERRED]

**Why Methods 2 and 3 don't fix it:** they only move the id out of the address bar. The **same API** still accepts any id from anyone. Hiding a key is not locking the door.

**What actually protects data:**
1. **Authentication:** the server knows *who* you are (a login, which creates a session).
2. **Authorization / ownership check:** for every request, the server checks that *this* user may access *this* object.

**Method 4 in this POC is a simple form of both.** The client never sends an id. The record comes from `user_session.record_id`, so the only record a browser can reach is the one its own session points to. That's why tampering with the cookie gives 401. [CODE]

**What remains open:** `/api/records/...` is still reachable by anyone, deliberately, so Methods 1–3 stay comparable. A real application would not expose such routes without authentication and ownership checks. Authentication and authorization are planned for the next POC. [HISTORY]

---

## 8. Client-side guards vs. server-side guards

| | Client-side guard | Server-side guard |
|---|---|---|
| Where | page scripts | `services.py` |
| Code [CODE] | `if (!/^\d+$/.test(id ?? "")) location.replace("step1.html")`; on errors: `404/401 → step1`, `409 → step2` | `get_record` → `RecordNotFound` (404), `get_review` → `StepNotAllowed` (409), `get_valid_session` → `SessionNotFound` (401) |
| Purpose | smooth experience: no pointless request, friendly redirect | **enforcement** |
| Can it be bypassed? | **yes**: edit the page, change storage, or call the API with `curl` or `/docs` | **no**: every request passes through it |

**URL parameter tampering (Method 1):**
- `?id=abc` → stopped by the client regex (no request is sent). A direct API call → 422.
- `?id=99999` → the server answers 404 → Step 1.
- `?id=<another existing id>` → **served** (IDOR). The server checks existence, not ownership.

**Rule:** the server must make the final decision. Client checks are a convenience, never a security boundary.

---

## 9. CSRF

**What it is:** Cross-Site Request Forgery. A malicious website makes **your browser** send a request to *our* site. If the browser attaches our cookie automatically, the request runs **as you**.

**Why only Method 4 is affected:** Methods 1–3 send no cookie, so a forged request carries nothing of yours.

**Protections in this POC:**

| Protection | Present? | Effect | Label |
|---|---|---|---|
| `SameSite=lax` on `nav_session` | **yes** | browsers don't attach the cookie to cross-site `fetch` calls or cross-site form POSTs, so a forged POST arrives **without** a session → 401 (or nothing to delete, for logout) | [CODE] + [INFERRED] |
| State changes only via POST/PATCH, never GET | **yes** | Lax cookies *are* sent on cross-site top-level GET navigations, but no GET here changes anything | [CODE] |
| JSON bodies | **yes** | `PATCH …/preference` and `POST …/record` need `Content-Type: application/json`. A plain HTML form on another site can't send JSON, so FastAPI would answer 422 | [CODE] + [INFERRED] |
| No CORS configuration | **yes** | another origin's JavaScript can't read API responses, and its JSON/PATCH requests fail the browser's preflight | [CODE] + [INFERRED] |
| CSRF tokens | **no** | not implemented | [CODE] |

**Caveat:** SameSite looks at the **site**, which ignores ports. Another program on `http://127.0.0.1:<other port>` is *same-site* and wouldn't be blocked by SameSite. That's acceptable on a developer machine, but it's one reason real apps add CSRF tokens. [INFERRED]

**The logout endpoint:** `POST /api/session/logout` with no body is a "simple request" (no preflight). A cross-site form *could* send it, but under SameSite=lax the cookie isn't attached, so nothing is deleted. [INFERRED]

---

## 10. Origin, site and CORS

| Term | Definition | Example |
|---|---|---|
| **Origin** | scheme + host + **port** | `http://127.0.0.1:8000` |
| **Site** | scheme + registrable domain (or IP), **ignoring the port** | `http://127.0.0.1` |
| **Same-origin policy** | page scripts may *send* requests anywhere, but may only *read* responses from their own origin, unless the other server allows it | — |
| **CORS** | headers like `Access-Control-Allow-Origin` with which a server allows another origin to read its responses. Requests with JSON bodies or methods like PATCH first send an `OPTIONS` **preflight** | — |

**Which rules use which [INFERRED: web standards]:**

| Thing | Separated by |
|---|---|
| `sessionStorage`, `localStorage` | **origin** (port matters) |
| CORS / same-origin policy | **origin** |
| Cookies (which are sent) | **host** (port ignored) |
| SameSite | **site** (port ignored) |

**In this POC now [CODE]:** pages and API are both served by Uvicorn at `http://127.0.0.1:8000`, so everything is same-origin. `api.js` uses relative paths, and `main.py` has **no CORS middleware** because none is needed.

**History [HISTORY]:**
1. Pages first ran on `http://127.0.0.1:5500` (a second server). The first `fetch` to `:8000` showed a CORS error, **while Uvicorn logged `200 OK`**: the server answered, and the *browser* refused to hand the response to the page.
2. `CORSMiddleware` with an explicit `allow_origins=["http://127.0.0.1:5500"]` fixed that. Cookies across origins then needed `credentials: "include"` in `fetch` plus `allow_credentials=True`. With credentials, `allow_origins` may **not** be `"*"`, otherwise any website could make requests with your cookie and read the results.
3. Serving the pages from FastAPI removed the cross-origin setup entirely.

**Common trap:** `http://localhost:8000` and `http://127.0.0.1:8000` are **different origins** with separate storage. Always use `127.0.0.1`.

---

## 11. The Back button, location.replace and the back/forward cache

| Concept | Meaning | In the POC [CODE] |
|---|---|---|
| `location.assign(url)` | go to `url` and **add** a history entry (Back returns here) | forward navigation after successful API calls |
| `location.replace(url)` | go to `url` and **replace** the current entry | every guard redirect, and the redirect after logout, so Back can't return to the refused page (no "Back trap") |
| **Back/forward cache (bfcache)** | the browser may keep a whole page in memory and show it again on Back **without running its scripts** | the debug panel shows "back_forward (restored from page cache)" when this happens |
| `pageshow` event | fires on every display of a page. `event.persisted === true` means "restored from the bfcache" | `debug.js` re-renders the panel. `cookie-session/step2.html` and `step3.html` call `location.reload()` |

**The bug that was found and fixed [HISTORY]:** after logging out, pressing **Back** showed the review page again, name and email included. The page came from the bfcache, so its guard never asked the server. The fix in `cookie-session/step2.html` and `step3.html`:
```js
window.addEventListener("pageshow", (event) => {
  if (event.persisted) location.reload();
});
```
A real reload runs the guard, the server answers 401, and you land on Step 1. [CODE]

Whether a particular navigation uses the bfcache depends on the browser. [INFERRED]

---

## 12. What the browser controls vs. what the server must enforce

| The browser controls (the user can change these) | The server must enforce |
|---|---|
| the URL and its `?id=` | that the record exists (`get_record`) |
| `sessionStorage` / `localStorage` contents | that the previous step is done (`get_review`) |
| whether to keep or send a cookie | that the session token is real and unexpired (`get_valid_session`) |
| `required` / `maxlength` / `type="email"` on inputs | input rules (`schemas.py`: lengths, email, allowed preferences) |
| which page to show next | **who may access which record** (not implemented for Methods 1–3; that's next POC's authentication + authorization) |
| JavaScript on the page | that state changes need POST/PATCH and the right content type |

---

## 13. Intended vs. verified protections

| Protection | Intended | Verified in code? | Verified at runtime? |
|---|---|---|---|
| Input validation (422) | yes | **yes**: `schemas.py` + type hints | not recorded |
| Step 2 guard (404) | yes | **yes**: `get_record` + handler | not recorded |
| Step 3 guard (409) | yes | **yes**: `get_review` + handler | not recorded |
| Session validation (401) | yes | **yes**: `get_valid_session` + handler | not recorded |
| Token unguessable | yes | **yes**: `secrets.token_urlsafe(32)` | — |
| HttpOnly cookie | yes | **yes** | not recorded |
| SameSite=lax | yes | **yes** | not recorded |
| Secure cookie | production only | **no** (`secure=False`, intended for local HTTP) | — |
| Server-side expiry | yes | **yes**: `expires_at <= now` | not recorded |
| Logout invalidation | yes | **yes**: row deleted + cookie deleted | not recorded |
| Back-after-logout fix | yes | **yes**: `pageshow` handler | found by experiment [HISTORY] |
| Ownership checks (anti-IDOR) for Methods 1–3 | **no** (out of scope) | absent | — |
| CSRF tokens | **no** | absent | — |
| Rate limiting, account lockout | **no** | absent | — |

"Not recorded" means the behaviour follows from the code, but no test results were recorded during development. TESTING_AND_TROUBLESHOOTING.md contains tests for each one.

---

## 14. Before anything like this goes to production

Recommendations, not part of the current code:
- HTTPS everywhere, and `secure=True` on the cookie.
- Authentication plus ownership checks on **every** route. Remove or protect `/api/records/{id}`.
- CSRF tokens (or another explicit CSRF defence) for cookie-authenticated state changes.
- Store a **hash** of the session token instead of the token itself, so a database leak doesn't expose live sessions.
- Schedule `nav_delete_expired_sessions()` (or equivalent) to run regularly.
- `echo=False`, so SQL and parameters aren't printed in logs.
- One transaction for "create record + session".
