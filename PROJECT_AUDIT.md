# TimeTrack Rail — Technical & Product Audit (`PROJECT_AUDIT.md`)

**Audit Date:** 2026-12-21  
**Audited Codebase:** `Timetrack-Rail-main` (Snapshot without `.git` history)  
**Target Product:** TimeTrack Rail — India's All-in-One Intelligent Railway Companion

---

## 1. Repository Structure (Baseline)

| File | Size | Role |
| :--- | :--- | :--- |
| `app.py` | 44,160 B (857 lines) | Monolithic Flask backend, SQLite init, 20 seed trains, auth, deadline search, Gemini AI, demo bookings |
| `index.html` | 125,401 B (3,262 lines) | Monolithic SPA with inline CSS, HTML, duplicated JS seed data, and client fallbacks |
| `requirements.txt` | 91 B | `Flask`, `python-dotenv`, `Werkzeug`, `google-genai`, `gunicorn` |
| `.env.example` | 120 B | `SECRET_KEY`, `DATABASE_PATH`, `GEMINI_API_KEY`, `GEMINI_MODEL` |
| `render.yaml` | 270 B | Render deployment config (`gunicorn app:app`, sets `COOKIE_SECURE=1`) |
| `vercel.json` | 180 B | Vercel Python serverless config routing to `app.py` |
| `run_app.bat` | 579 B | Windows launcher (hardcoded broken local path `C:\Users\LENOVO\...`) |
| `README.md` | 5,262 B | Hackathon Grand Finale documentation |
| `README_SETUP.md` | 5,262 B | Exact duplicate of `README.md` |

**Git Status:** No `.git` directory is present in the workspace (downloaded archive). Therefore, changes are made safely in place without overwriting remote history or other contributors' work.

---

## 2. Baseline Verification Results

Tested with Python 3.14.10 in a fresh `.venv` using Flask test client:

| Check | Status | Actual Output |
| :--- | :--- | :--- |
| `GET /` | Working | HTTP 200 |
| `GET /api/health` | Working | `timetable-seeded-20-trains`, `ai_mode: rule-based-fallback` |
| `POST /api/trains/search` (PUNE→CSMT, 12:00, 45m) | Working | HTTP 200, 2 qualifying (`11010` +80m Safe, `12124` +50m Tight), 2 rejected |
| `GET /api/trains/live?train_number=12124` | Working | HTTP 200, `Deccan Queen SF Express` (scheduled timetable only) |
| `GET /api/pnr/1234567890` | Stub/Demo | Returns `mode: demo` message only |
| `POST /api/assistant` | Working (Fallback) | Uses deterministic keyword fallback when `GEMINI_API_KEY` is unset |
| Auth (`/api/auth/*`) | Working | Register/login/logout/me/profile with Werkzeug password hashing |
| Demo Bookings (`/api/bookings*`) | Working | Create/list/cancel saved to SQLite `demo_bookings` |

---

## 3. Existing Feature Status Matrix

| Feature | Status | Notes |
| :--- | :--- | :--- |
| Backward-chained Deadline-First Search | Working | Preserved as core USP |
| Destination venue deadline & station-to-venue transit | Working | Preserved & expanded |
| Persona-based reporting buffers | Partial | Had 4 (`standard`, `exam`, `interview`, `hospital`); missing `flight`, `meeting` |
| Safe / Tight / Risky / Missed classifications | Buggy | `Missed` CSS classes (`badge-Missed`, `status-Missed`, `fill-Missed`) missing in `index.html` |
| Delay Stress-Test Simulator (0→90m) | Working (UI Bug) | Logic works, but `Missed` styling broken |
| Intermediate station matching | Buggy | Substring matching causes false positives (verified: `AT` matches `Karjat (KJT)`) |
| Day-of-week validation | Buggy | Checks arrival date weekday instead of departure date weekday for overnight trains |
| Buffer timeline visualization | Working | Preserved & enhanced with resilience metric |
| Google Calendar integration | Buggy | Uses same date for dep & arr on overnight trains (invalid event where end < start) |
| WhatsApp / family journey sharing | Working | Preserved |
| Gemini AI journey intelligence | Partial | Works via `google-genai`, lacks journey context injection, rate limiting, and modular provider layer |
| Live Train Status | Scheduled Only | No live provider abstraction or progress view |
| PNR Assistant | Stub Only | Single-line API message, no interactive demo screen or journey saving |
| Smart Train Search (forward/filter/sort) | Missing | Only deadline-first mode existed |
| Station Intelligence | Missing | Not implemented |
| My Journeys Dashboard | Partial | Only flat list of saved search strings |
| Travel Budget | Missing | Not implemented |
| Delay Intelligence | Partial | Only slider inside results; no standalone resilience comparison view |
| Group Travel | Missing | Not implemented |
| Travel Community | Missing | Not implemented |
| Automated Tests | Missing | Zero test files existed |

---

## 4. Verified Bugs & Security Issues

### Critical / High
1. **XSS via `innerHTML`:** `renderSearchResults`, `renderFilteredTrainsWithDelay`, and `trackTrain` insert unescaped strings (`query.source`, `query.destination`, `train.train_name`, station names) into `innerHTML`.
2. **Missing `Missed` CSS Styles:** `badge-Missed`, `status-Missed`, and `fill-Missed` classes were referenced in JS but never defined in CSS, leaving missed-deadline cards visually broken.
3. **Predictable Default Secret Key:** `app.secret_key = os.getenv('SECRET_KEY', 'timetrack-rail-finale-key')` — insecure if deployed without env var.
4. **Cookie & CORS Misconfiguration:** `render.yaml` sets `COOKIE_SECURE=1`, but `app.py` never reads it, never sets `HttpOnly`/`SameSite`, and sends `Access-Control-Allow-Origin: *` globally alongside session cookies.
5. **No Rate Limiting or CSRF Origin Guard:** `/api/auth/login`, `/api/auth/register`, and `/api/assistant` have no rate limits.
6. **Station Code False-Positive Bug:** Verified `match_segment_stops` matches `AT` → `Karjat (KJT)` because it checks substring `src_code in s_name`.
7. **Overnight Train Bugs:** (a) Day-of-week validation checks arrival day rather than departure day for overnight trains; (b) Google Calendar URL emits same date for departure and arrival on overnight trains.
8. **Data Drift Between Backend & Frontend:** `CLIENT_SEED_TRAINS` duplicates `SEED_TRAINS`; Train `12004` has `Tundla Jn (TDL)` in `app.py` but is missing it in `index.html`.
9. **SQLite Connection Leaks:** `with sqlite3.connect(...) as db:` commits/rolls back transactions but does **not** close connections; foreign keys and indexes are missing.

### Medium / Low
10. **Silent Error Masking:** Frontend `api()` catches HTTP 400 validation errors on `/api/trains/search` and falls back to `clientFallbackSearch`, hiding real validation feedback.
11. **Incomplete Autocomplete:** `RQ_STATIONS` contains stations with zero trains (`BXR`, `PNVL`, `NGP`, `LKO`) while missing actual intermediate stops (`TDL`, `ETW`, `PMP`, `CCH`, `KK`, `TGN`, `BWT`, `AJJ`, `PRYJ`, `KMT`).
12. **Broken `DELETE /api/searches/<id>` Status:** Returns 200 OK even when the search ID doesn't exist or belongs to another user.
13. **Broken `run_app.bat`:** Hardcodes another developer's absolute Python 3.13 path.
14. **Hackathon-Only Chrome:** Sticky "Grand Finale Evaluator Bar" undermines positioning as a real passenger product.
15. **Module-Import Side Effects:** `init_db()` runs immediately on importing `app.py`.

---

## 5. Preservation Commitments

The following existing assets and capabilities are preserved and upgraded:
- Backward-chained Deadline-First Train Discovery engine
- All 20 seeded Indian Railways trains (expanded with reverse directions and additional metadata)
- Persona-based reporting buffers (expanded from 4 to 6)
- Safe / Tight / Risky / Missed Deadline classifications
- Interactive Delay Stress-Test simulator
- Intermediate station matching (bug-fixed)
- Day-of-week validation (overnight-fixed)
- Visual buffer timeline bar & health meter
- Google Calendar export (overnight-fixed) & WhatsApp/SMS share plan
- Gemini 2.5 Flash integration with deterministic fallback
- Flask + SQLite session auth and demo booking system
- Render & Vercel deployment compatibility (`app:app` entrypoint)
