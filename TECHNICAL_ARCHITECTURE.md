# TimeTrack Rail — Technical Architecture (`TECHNICAL_ARCHITECTURE.md`)

## 1. Architectural Approach
Rather than rewriting the project in a new framework, TimeTrack Rail preserves its proven **Python + Flask + SQLite + Vanilla ES6+** stack (zero Node.js build step, instant Render/Vercel deployment) while upgrading from two monolith files into a clean, modular, layered architecture.

## 2. Directory Structure

```text
Timetrack-Rail-main/
├── app.py                          # Thin WSGI/CLI entrypoint (calls create_app())
├── timetrack/
│   ├── __init__.py                 # Flask app factory, headers, error handlers
│   ├── config.py                   # Env config, security & cookie flags, provider settings
│   ├── db.py                       # SQLite pool/helper (proper close, WAL, FK, indexes, schema)
│   ├── data/
│   │   ├── seed_trains.py          # Single source of truth Indian Railways timetable catalog
│   │   └── seed_stations.py        # Synchronized station metadata directory
│   ├── providers/
│   │   ├── base.py                 # Abstract provider interfaces & DataTrustLevel enum
│   │   └── local_provider.py       # Scheduled timetable + honest demo/unavailable providers
│   ├── services/
│   │   ├── planner.py              # Deadline-first backward engine, smart search, delay matrix
│   │   ├── ai_service.py           # Modular AI layer (Gemini 2.5 Flash + fallback + Adaption stub)
│   │   └── security.py             # Rate limiter, auth decorator, origin check, PII scrubber
│   └── routes/
│       ├── auth_routes.py          # /api/auth/* & user preferences
│       ├── train_routes.py         # /api/stations, /api/trains/*, /api/pnr/*, /api/delay/*
│       ├── journey_routes.py       # /api/searches, /api/journeys, /api/bookings, /api/expenses, /api/notifications
│       ├── community_routes.py     # /api/groups, /api/community/posts
│       └── ai_routes.py            # /api/assistant
├── templates/
│   └── index.html                  # Clean semantic shell for the responsive SPA
├── static/
│   ├── css/app.css                 # Design tokens, light/dark themes, responsive layouts
│   └── js/
│       ├── core.js                 # API client, escaping, state, toast, theme, router
│       ├── planner.js              # Home, Smart Search, Deadline Planner, Delay Intel
│       └── modules.js              # Live Status, PNR, Stations, AI, My Journeys, Budget, Group, Community, Profile
├── tests/
│   └── test_timetrack.py           # Automated unittest suite
├── PROJECT_AUDIT.md
├── PRODUCT_ROADMAP.md
├── TECHNICAL_ARCHITECTURE.md
└── IMPLEMENTATION_PROGRESS.md
```

## 3. Database Schema (SQLite)
All tables use parameterized queries, proper `FOREIGN KEY` constraints (`PRAGMA foreign_keys = ON`), explicit indexes, and `close()`-safe connection handling:

- `users`: account credentials (`password_hash` via Werkzeug scrypt/pbkdf2), `default_persona`, `default_buffer_mins`, `home_station`, `theme`, `notifications_enabled`, `created_at`
- `trains`: single-source-of-truth timetable catalog with `train_type`, `distance_km`, `stops_json`, `classes_json`
- `stations`: station metadata with explicit `data_status`
- `searches`: saved deadline-first search history (`user_id` FK)
- `demo_bookings`: clearly labelled demo reservations (`user_id` FK)
- `saved_journeys`: full personal journey records with lifecycle `status`, `purpose`, `venue_name`, `deadline`, `spare_minutes`, `risk_tag`, `notes`, `pnr_number`, `reminder_enabled`
- `travel_expenses`: journey budget records separating `estimated` vs `actual` expenses by category
- `group_journeys` & `group_members`: shared group trips with invite code & participant notes/preferences
- `community_posts`: passenger tips/reviews/Q&A with PII scrubbing and moderation report count
- `notifications`: reminders & journey status alerts per user

## 4. Data Trust & Provider Strategy
Every railway API response includes a `data_status` field matching one of:
- `live` — Real-time feed from an authorized partner API
- `provider_reported` — Third-party API response
- `scheduled` — Static timetable schedule data (no live GPS)
- `estimated` — Derived calculation (e.g., venue arrival, spare buffer)
- `simulated` — Scenario-based demo/stress-test output (e.g., delay slider, demo PNR)
- `unavailable` — Live external source not configured

### External Railway API Research Summary (2026)
- **Official CRIS / IRCTC:** No open public free REST API for individuals. Production live status/PNR requires enterprise/B2B authorization with CRIS/IRCTC.
- **Third-Party Aggregators (RapidAPI, RailRadar, etc.):** Provide JSON endpoints for schedules, live status, PNR, and seat availability, typically under tiered quotas and independent terms of service. Not officially affiliated with Indian Railways. **No paid API calls or subscriptions are enabled without explicit user approval.**
- **Policy:** No scraping or anti-bot bypassing. Provider adapters in `timetrack/providers/` allow plugging in an authorized key later without rewriting app code.

## 5. AI Architecture & Adaption AI Evaluation
- **Active Default:** Google Gemini (`gemini-2.5-flash` via `google-genai` SDK) on the backend only (`GEMINI_API_KEY` never exposed to frontend), paired with a rich deterministic fallback when unconfigured or unreachable.
- **Adaption AI / Adaption Labs Assessment:** Public documentation describes an OpenAI-compatible Responses API (`https://api.prod.adaptionlabs.ai/api/v1`) offering hosted open/frontier models (e.g., DeepSeek V4 Flash, Qwen, Gemma) plus automated data optimization/AutoScientist fine-tuning pipelines.
  - **Recommendation:** Keep Gemini 2.5 Flash as primary for immediate general travel reasoning and zero migration risk. Only evaluate Adaption AI later for domain-specific fine-tuning or cost/latency benchmarking **after checking account credit limits and obtaining explicit user approval**. A clean provider seam is kept in `timetrack/services/ai_service.py` so switching or A/B testing requires no route changes.

## 6. Security Controls
- Environment-driven `SECRET_KEY` (random CSPRNG ephemeral key with warning if unset, never a hardcoded guessable secret in production)
- `SESSION_COOKIE_HTTPONLY = True`, `SESSION_COOKIE_SAMESITE = 'Lax'`, `SESSION_COOKIE_SECURE` controlled by `COOKIE_SECURE=1`
- Scoped CORS (same-origin by default; configurable `ALLOWED_ORIGINS`)
- Sliding-window rate limiting on auth & AI endpoints
- Security headers (`X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`)
- Strict `escapeHtml()` on all dynamic DOM output (no raw `innerHTML` injection)
- Automated PII blocker on Community submissions (rejects 10-digit PNRs, phone numbers, email addresses)
- Ownership checks (`user_id = ?`) on every user-owned resource with proper `404` on miss
