# TimeTrack Rail v2.0 — Setup & Deployment Guide

> **One Platform. Every Railway Journey.**

---

## 1. Local Development Setup

### Prerequisites
- Python **3.10+** (tested on Python 3.14.10)
- `pip`

### Quick Start (Windows / macOS / Linux)

```bash
# 1. Create and activate a virtual environment
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment variables (optional for local mode)
copy .env.example .env      # Windows
# cp .env.example .env      # macOS / Linux

# 4. Run the application
python app.py
```

On Windows, you can also double-click `run_app.bat`.

Open **http://127.0.0.1:5002** in your browser.

---

## 2. Environment Variables

All configuration is environment-driven via `.env` (never commit `.env`):

| Variable | Default | Purpose |
| :--- | :--- | :--- |
| `SECRET_KEY` | Ephemeral random (local) | **Required in production** for persistent sessions |
| `COOKIE_SECURE` | `0` | Set to `1` in HTTPS production deployments |
| `ALLOWED_ORIGINS` | *(empty — same-origin)* | Comma-separated origins allowed for CORS/CSRF |
| `DATABASE_PATH` | `timetrack_rail.db` (`/tmp/timetrack_rail.db` on Vercel) | SQLite database file path |
| `DATABASE_URL` | *(empty)* | Future PostgreSQL connection URL (see `DATABASE_MIGRATION.md`) |
| `GEMINI_API_KEY` | *(empty)* | Google Gemini API key for live AI responses |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model ID |
| `RATE_LIMIT_ENABLED` | `1` | Toggle sliding-window rate limiting |
| `RATE_LIMIT_BACKEND` | `memory` | `memory` (default, free) or `redis` (optional multi-worker) |
| `REDIS_URL` | *(empty)* | Optional Redis URL when `RATE_LIMIT_BACKEND=redis` |
| `TRUST_PROXY_HOPS` | `0` | Trusted reverse-proxy hops for `X-Forwarded-For` (`1` on Render) |
| `RAILWAY_PROVIDER` | `local` | Railway data provider adapter (`local` scheduled/demo) |
| `RAILWAY_API_KEY` | *(empty)* | Future authorized railway partner API key |
| `RAILWAY_API_BASE_URL` | *(empty)* | Future authorized railway partner base URL |
| `ADAPTION_API_KEY` | *(empty)* | Optional inactive seam for Adaption Labs |
| `ADAPTION_MODEL` | *(empty)* | Optional inactive seam for Adaption Labs |

---

## 3. Running Automated Tests

```bash
python -m unittest discover -s tests -v
```

Expected result: **12/12 tests passing** (`OK`).

---

## 4. Deployment Notes

### Render (`render.yaml`)
- Uses `gunicorn app:app --workers 2 --threads 4 --timeout 60`
- Health check endpoint: `/api/health`
- Sets `COOKIE_SECURE=1` and generates `SECRET_KEY` automatically.
- **Note on persistence:** Free Render instances use ephemeral storage (`/tmp/timetrack_rail.db`). For persistent user data in public production, attach a persistent disk or migrate to managed PostgreSQL.

### Vercel (`vercel.json`)
- Routes all requests through `@vercel/python` to `app.py`.
- **Important:** Vercel serverless functions use ephemeral `/tmp` storage. Treat Vercel deployments as **demo/stateless** unless backed by an external database.

### Multi-Worker Rate Limiting
- The built-in sliding-window rate limiter is in-memory per process. For multi-worker production, swap `_REQUEST_BUCKETS` in `timetrack/services/security.py` with Redis-backed `Flask-Limiter`.
