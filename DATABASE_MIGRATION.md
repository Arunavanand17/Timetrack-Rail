# RailGram (v2.0) — Database Readiness, Persistence & PostgreSQL Roadmap

**Currently Supported Engine:** **SQLite only** (`timetrack/db.py`).  
**PostgreSQL Status:** **Future work (not yet implemented).** Setting `DATABASE_URL` today does **not** switch the database engine — it is reserved for a future adapter.

> **Policy:** No destructive migrations. Do not store real production user data on ephemeral serverless filesystems.

---

## 1. Current SQLite Schema (13 Tables)

| Table | Purpose | Key Constraints / Indexes |
| :--- | :--- | :--- |
| `users` | Accounts & travel preferences | `email UNIQUE` |
| `searches` | Saved deadline-first search history | FK `user_id → users ON DELETE CASCADE`, `idx_searches_user` |
| `demo_bookings` | Clearly labelled demo reservations | `reference UNIQUE`, FK `user_id → users ON DELETE CASCADE`, `idx_bookings_user` |
| `trains` | Seeded timetable catalog (31 trains) | `train_number UNIQUE` |
| `stations` | Synchronized station directory (47 stations) | `code PRIMARY KEY` |
| `saved_journeys` | Personal dashboard journeys & status | FK `user_id → users ON DELETE CASCADE`, `idx_saved_journeys_user` |
| `travel_expenses` | Estimated vs. actual travel expenses | FK `user_id → users`, FK `journey_id → saved_journeys ON DELETE SET NULL`, `idx_expenses_user` |
| `group_journeys` | Shared group trip plans | `invite_code UNIQUE`, FK `creator_id → users ON DELETE CASCADE` |
| `group_members` | Participants & seat preferences | FK `group_id → group_journeys ON DELETE CASCADE`, FK `user_id → users ON DELETE SET NULL`, `idx_group_members_group` |
| `community_posts` | Passenger tips, station notes & Q&A | FK `user_id → users ON DELETE SET NULL` |
| `community_votes` | Deduplicated helpful votes | `UNIQUE(post_id, user_id)`, FK `post_id` & `user_id` `ON DELETE CASCADE`, `idx_community_votes_post` |
| `community_reports` | Deduplicated moderation reports | `UNIQUE(post_id, user_id)`, FK `post_id` & `user_id` `ON DELETE CASCADE`, `idx_community_reports_post` |
| `notifications` | User reminders & alerts | FK `user_id → users ON DELETE CASCADE`, `idx_notifications_user` |

---

## 2. Hosting Persistence & Limitations

| Platform | Filesystem Behavior | Suitable For |
| :--- | :--- | :--- |
| **Local Dev** | Persistent local disk (`timetrack_rail.db`, WAL mode) | Full local development & testing |
| **Vercel (`vercel.json`)** | Ephemeral `/tmp/timetrack_rail.db` — wiped on cold starts/redeploys | **Stateless demo only** (not production user data) |
| **Render (`render.yaml`)** | Free tier `/tmp/timetrack_rail.db` is ephemeral; resets on restart/deploy | Beta demo on free tier; attach a **Render Persistent Disk** + point `DATABASE_PATH` to it for single-instance persistence |
| **Multi-Instance Production** | SQLite cannot be safely shared across multiple hosts/containers | **Requires managed PostgreSQL** (future adapter) |

---

## 3. Backup & Recovery Strategy (SQLite Persistent Disk)
- Never copy a live WAL-mode `.db` file mid-write with raw `cp`. Use SQLite's online backup API (`sqlite3 timetrack_rail.db ".backup backup.db"`).
- Schedule daily snapshots stored off-instance (encrypted object storage).
- Test restoration monthly into a staging database and verify table counts + `PRAGMA integrity_check;`.

---

## 4. Future Non-Destructive SQLite → PostgreSQL Plan
1. Provision a managed PostgreSQL database (keep SQLite backup read-only).
2. Add optional DB drivers (`psycopg[binary]`, `SQLAlchemy`, `Alembic`).
3. Implement a dual-driver repository layer gated by `DATABASE_URL`.
4. Type mappings: `AUTOINCREMENT → BIGSERIAL`, `REAL → NUMERIC(12,2)`, `TIMESTAMP → TIMESTAMPTZ`, `INTEGER` flags → `BOOLEAN`, `*_json TEXT → JSONB`, `INSERT OR REPLACE → ON CONFLICT DO UPDATE`.
5. Migrate rows in FK dependency order: `users → trains → stations → searches → demo_bookings → saved_journeys → travel_expenses → group_journeys → group_members → community_posts → community_votes → community_reports → notifications`, then reset PostgreSQL sequences and compare row counts.
6. Retain SQLite backup for at least 7 days post-cutover for clean rollback.
