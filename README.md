# TimeTrack Rail — India's All-in-One Intelligent Railway Companion

> **One Platform. Every Railway Journey.**

TimeTrack Rail transforms traditional forward-only railway search into a complete passenger companion centered around its signature **Backward-Chained Deadline-First Train Discovery Engine**.

---

## Core Modules

1. **Home** — Unified launchpad with quick train search and deadline-first entry.
2. **Smart Train Search** — Filter & sort scheduled trains by class, train type, departure window, stops, and duration.
3. **Deadline-First Journey Planner (USP)** — Enter your destination venue deadline, station-to-venue transit, and purpose buffer (*Personal, Exam +30m, Interview +20m, Hospital +25m, Flight +60m, Meeting +15m*). Automatically filters late trains, ranks by spare buffer (`Safe`, `Tight`, `Risky`, `Missed Deadline`), stress-tests delays (0m → +120m), exports overnight-accurate Google Calendar events, and shares WhatsApp/SMS buffer plans.
4. **Delay Intelligence** — Scenario-based resilience matrix (+0m to +120m) across qualifying trains.
5. **Live Train Status** — Route progress & stop timeline with transparent `Scheduled / Demo Mode` labelling (no fabricated GPS).
6. **PNR Assistant** — Honest demo-mode PNR screen with labelled sample previews (`1234567890`, `9876543210`).
7. **Station Intelligence** — Synchronized directory of stations with facilities, transport links, accessibility, emergency contacts (`139`, `182`), and halting trains.
8. **AI Travel Assistant** — Context-aware Gemini 2.5 Flash assistant on the backend with deterministic offline fallback.
9. **My Journeys & Dashboard** — Saved journeys with lifecycle statuses, search history, demo bookings, and reminders.
10. **Travel Budget** — Estimated vs. actual expense tracker with category breakdown.
11. **Group Travel** — Create shared group trips with invite codes, preferences, and participant lists.
12. **Travel Community** — Passenger tips & station reviews with automated PII protection (blocks 10-digit PNRs, phone numbers, and emails) and moderation reporting.
13. **Profile & Settings** — Account auth, travel preferences, password management, light/dark themes, and live provider status.

---

## Data Transparency Policy

Every screen explicitly distinguishes between:
- **Scheduled** — Reference timetable schedules (`seed_trains.py`)
- **Estimated** — Derived arrival & buffer math
- **Simulated / Demo** — Delay stress-tests & sample PNR previews
- **Unavailable** — Live GPS / live PNR / live fares when no authorized CRIS/IRCTC partner API is connected

TimeTrack Rail **never** fabricates live railway positions, PNR results, ticket availability, or real-time platform numbers.

---

## Architecture

- **Backend:** Python 3, Flask 3 (Blueprints + app factory in `timetrack/`), SQLite with FK constraints & indexes
- **Frontend:** Responsive HTML5/CSS3/Vanilla ES6+ (`templates/index.html`, `static/css/app.css`, `static/js/`)
- **AI:** Google Gemini 2.5 Flash (`google-genai`) backend-only with deterministic fallback
- **Tests:** Standard library `unittest` (`tests/test_timetrack.py`)

See [PROJECT_AUDIT.md](PROJECT_AUDIT.md), [PRODUCT_ROADMAP.md](PRODUCT_ROADMAP.md), [TECHNICAL_ARCHITECTURE.md](TECHNICAL_ARCHITECTURE.md), and [IMPLEMENTATION_PROGRESS.md](IMPLEMENTATION_PROGRESS.md) for full details.

---

## Run Locally

```bash
cd Timetrack-Rail-main
python -m venv .venv
.venv\Scripts\activate      # Windows (or source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
copy .env.example .env      # Optional: add SECRET_KEY and GEMINI_API_KEY
python app.py
```

On Windows, you can also double-click `run_app.bat`. Open `http://127.0.0.1:5002`.

## Run Tests

```bash
python -m unittest discover -s tests -v
```
