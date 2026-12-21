# TimeTrack Rail — Product Roadmap (`PRODUCT_ROADMAP.md`)

**Vision:** India's All-in-One Intelligent Railway Companion  
**Tagline:** *One Platform. Every Railway Journey.*

---

## Phase 0 — Repository Audit (Complete)
- Inspect all source files, configs, routes, schema, and frontend.
- Run baseline application checks and verify core engine.
- Document real bugs, security risks, and preservation targets in `PROJECT_AUDIT.md`.

## Phase 1 — Foundation, Security & Visual Identity (In Progress)
- Refactor monolithic `app.py` into clean modular Flask package (`timetrack/`).
- Harden security: cookie flags (`HttpOnly`, `SameSite=Lax`, `COOKIE_SECURE`), secret key handling, scoped CORS, rate limiting, proper DB connection closing, FK constraints & indexes, XSS-free DOM rendering.
- Redesign UI with modern railway product identity (deep navy, railway blue, teal, crisp neutral surfaces, semantic Safe/Tight/Risky/Missed colors, light/dark themes).
- Responsive shell with unified navigation across all 13 sections (desktop sidebar/nav + mobile drawer/nav).
- Replace sticky hackathon evaluator bar with clean Quick Scenarios inside the planner.

## Phase 2 — Core Railway Experience (In Progress)
- **Smart Train Search:** Forward/general search with class, passenger count, filters (train type, stops, departure window), and sorting (departure, arrival, duration, stops).
- **Deadline-First Journey Planner (Signature USP):** 6 journey categories (Standard, Exam, Interview, Hospital OPD, Flight Connection, Business Meeting), venue name, fixed strict intermediate stop matching, fixed overnight weekday validation, max tolerable delay resilience score, delay stress-test slider (0→120m), fixed `Missed` styling, fixed overnight Google Calendar link, WhatsApp share, and 1-click Save to My Journeys.
- **Expanded Timetable Catalog:** Single source of truth in backend (`seed_trains.py` + `/api/stations`), removing duplicated frontend seed drift.

## Phase 3 — Personalized Companion & AI Assistant (In Progress)
- **AI Travel Assistant:** Modular AI provider layer (`GeminiProvider` + deterministic context-aware fallback). Injects actual planned journey context without hallucinating live status or PNRs.
- **My Journeys & Dashboard:** Saved journeys with statuses (`Planned`, `Upcoming`, `In Progress`, `Completed`, `Cancelled`), notes, deadlines, reminders, saved searches, and demo bookings.
- **User Profile & Settings:** Preferences (default persona, buffer, home station, notifications, theme), display name, password change.

## Phase 4 — Railway Data Provider Abstraction (In Progress)
- Define `RailwayDataProvider`, `TrainStatusProvider`, `PNRProvider`, `StationDataProvider` with explicit trust labels (`LIVE`, `PROVIDER_REPORTED`, `SCHEDULED`, `ESTIMATED`, `SIMULATED`, `UNAVAILABLE`).
- Research & document official CRIS/IRCTC constraints, RapidAPI aggregators, and RailRadar options (no unauthorized scraping, no paid API calls without approval).
- Document Adaption AI / Adaption Labs evaluation alongside Gemini 2.5 Flash (no credit spend without approval).

## Phase 5 — Expanded All-in-One Modules (In Progress)
- **Live Train Status:** Search by train number/name, visual stop timeline, progress view, explicit `SCHEDULED / DEMO MODE` banner.
- **PNR Assistant:** 10-digit PNR UI with explicit Demo Mode indicator, sample demo PNR selector, save-to-journey action.
- **Station Intelligence:** Searchable station directory with verified/indicative/unavailable labels for facilities, transport, and contacts.
- **Delay Intelligence:** Dedicated scenario-based delay resilience matrix (+0m to +120m) across corridor trains.
- **Travel Budget:** Estimated vs. actual expense tracker with category breakdown and budget remaining summary.
- **Group Travel:** Create group trip, shareable invite code, join flow, shared itinerary & group notes.
- **Travel Community:** Passenger tips, station notes & Q&A with automated PII scrubbing (blocks 10-digit PNRs & phone numbers) and reporting workflow.

## Phase 6 — Quality, Testing & Release Candidate
- Automated `unittest` suite covering auth, search, deadline math, overnight edge cases, buffer tagging, delay simulation, strict stop matching, AI fallback, PII guardrails, user isolation, and CRUD flows.
- Browser verification & responsive layout checks across desktop and mobile.
- Clean `README.md`, updated `.env.example`, cross-platform `run_app.bat`.
- Final verification report and release-candidate summary.
