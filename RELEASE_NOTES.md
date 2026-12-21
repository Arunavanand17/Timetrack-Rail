# TimeTrack Rail — Release Notes (`v2.0.0`)

**Release Date:** 2026-12-21  
**Edition:** Public Beta / Release Candidate (`v2.0.0`)  
**Target Branch:** `feat/all-in-one-v2` (PR against `main` of `Arunavanand17/Timetrack-Rail`)

---

## Overview

TimeTrack Rail v2.0 evolves the original Round 3 Hackathon prototype (*Deadline-First Train Discovery Engine*) into a modular, secure, responsive **All-in-One Intelligent Railway Companion** covering all 13 core passenger workflows while preserving every original feature and API contract.

---

## What's New & Improved

### 13 Integrated Product Sections
1. **Home** — Modern launchpad with quick search, deadline planner entry, and transparent data status summary.
2. **Smart Train Search** — Filter & sort scheduled trains by class, train type, departure window, max stops, and duration.
3. **Deadline-First Journey Planner (Signature USP)** — Expanded from 4 to 6 personas (*Personal +0m, Exam +30m, Job Interview +20m, Hospital +25m, Flight +60m, Business Meeting +15m*), `0→120m` Delay Stress-Test Slider, buffer timeline bar, fixed `Missed Deadline` styling, overnight-accurate Google Calendar export, WhatsApp/SMS share plan, and 1-click Save to My Journeys.
4. **Delay Intelligence Matrix** — Dedicated scenario-based resilience table (`+0m` to `+120m`) showing max tolerable delay per train.
5. **Live Train Status** — Route progress & stop timeline with transparent `Scheduled / Demo Mode` labelling (no fabricated GPS).
6. **PNR Assistant** — Honest demo-mode PNR screen with clearly labelled sample previews (`1234567890`, `9876543210`).
7. **Station Intelligence** — Synchronized **47-station** directory with facilities, nearby transport, accessibility, verified emergency contacts (`139`, `182`), and halting trains.
8. **AI Travel Assistant** — Backend-only Gemini 2.5 Flash assistant with journey-context injection and deterministic offline fallback.
9. **My Journeys & Dashboard** — Lifecycle tracking (`Planned`, `Upcoming`, `In Progress`, `Completed`, `Cancelled`), KPI cards, search history, demo bookings, and reminders.
10. **Travel Budget** — Estimated vs. actual expense tracker with category breakdown bars.
11. **Group Travel** — Shared group trip creation, invite codes, join flow, seat preferences, and organizer controls.
12. **Travel Community** — Passenger tips & station reviews with automated PII protection and moderation reporting.
13. **Profile & Settings** — Auth, display name, travel preferences, password change, light/dark themes, and live provider status.

### Architecture Changes
- Refactored monolithic `app.py` (857 lines) into a clean Flask app-factory & Blueprint package under `timetrack/` (`config.py`, `db.py`, `data/`, `providers/`, `services/`, `routes/`).
- Separated frontend into `templates/index.html`, `static/css/app.css`, and `static/js/{core,planner,modules}.js` (zero Node.js build step).
- Single source of truth for **31 scheduled trains across 9 bidirectional corridors** and **47 stations** (0 missing station codes, 0 orphan stations, 0 timestamp issues).
- Abstract provider layer (`RailwayDataProvider`, `TrainStatusProvider`, `PNRProvider`, `StationDataProvider`) with explicit data-trust labels (`scheduled`, `estimated`, `simulated`, `unavailable`, `live`, `provider_reported`).
- Legacy root `index.html` is kept intact for history review and can be removed in the PR once approved.

### Security Improvements & Bug Fixes
- **XSS Prevention**: Strict `esc()` escaping across all dynamic DOM rendering.
- **Strict Stop Matching**: Fixed substring false positive (`AT` no longer matches `Karjat (KJT)`).
- **Overnight & Day-2 Weekday Fix**: Checks actual origin departure weekday (`board_dep_date - (stop.day - 1)`) and exports accurate `dep_date` / `arr_date` to Google Calendar.
- **CSRF & CORS Hardening**: Unlisted origins receive no `Access-Control-Allow-Origin` header, and foreign-origin `POST/PUT/PATCH/DELETE` requests return `403`.
- **Community PII Blocker**: Blocks plain, spaced, and hyphenated 10-digit PNRs/phone numbers plus email addresses while allowing train numbers, helplines (`139`, `182`), and ISO dates.
- **Session & Cookie Security**: Ephemeral CSPRNG fallback with warning (no hardcoded guessable secret), `HttpOnly`, `SameSite=Lax`, configurable `COOKIE_SECURE`, Werkzeug password hashing, security headers (`nosniff`, `DENY`, `Referrer-Policy`).
- **Database Hygiene**: `close()`-safe SQLite context manager, `PRAGMA foreign_keys = ON`, WAL mode, indexes, `404` on missing/foreign deletes.
- **Rate Limiting**: Sliding-window rate limits on auth, AI assistant, and community posting.
- **Mobile & Favicon Polish**: Inline SVG favicon, `/favicon.ico` → `204`, and eliminated mobile topbar title truncation.

---

## QA Verification Results
- **Automated Tests (`tests/test_timetrack.py`)**: `10/10 OK`
- **Data Integrity Audit**: `31 trains`, `47 stations`, `0 orphan stations`, `0 data issues`
- **JavaScript Syntax Check**: `node --check` passed on `core.js`, `planner.js`, `modules.js`
- **Headless Google Chrome E2E**:
  - All 13 sections verified at Desktop (`1440×900`), Tablet (`768×1024`), and Mobile (`390×844`)
  - `0` overflow views, `0` console errors, `0` JS exceptions, `0` failed requests
  - Restart persistence, CSRF `403`, rate limit `429`, overnight GCal URL, `+65m` Missed Deadline badge, and Dark Mode all verified.

---

## Known Limitations & External Requirements
- **Live Train GPS, Real PNR, Fares & Seat Availability**: Not connected; requires authorized CRIS/IRCTC/partner API credentials. All such screens clearly indicate Scheduled / Demo Mode.
- **Gemini AI**: Set `GEMINI_API_KEY` in `.env` to enable live `gemini-2.5-flash` responses.
- **Production Persistence**: Current default database is SQLite (suitable for local dev and demos). Use persistent disk or PostgreSQL for public multi-user production.
- **Distributed Rate Limiting**: In-memory per-process limiter should be replaced with Redis-backed `Flask-Limiter` for multi-worker deployments.
- **Adaption Labs Seam**: Kept inactive (`ADAPTION_API_KEY` / `ADAPTION_MODEL`) until credits and benchmarks are approved.

---

## Deployment
See [README_SETUP.md](README_SETUP.md) for local setup, environment variables, Render (`render.yaml`), and Vercel (`vercel.json`) instructions.
