import json
import sqlite3
from contextlib import contextmanager
from flask import current_app
from timetrack.data.seed_trains import SEED_TRAINS
from timetrack.data.seed_stations import SEED_STATIONS


@contextmanager
def get_db(db_path: str | None = None):
    """Yield a SQLite connection with foreign keys enabled and guarantee close()."""
    path = db_path or current_app.config['DATABASE_PATH']
    conn = sqlite3.connect(path, timeout=15)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON')
    conn.execute('PRAGMA busy_timeout = 15000')
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def _ensure_column(db: sqlite3.Connection, table: str, column: str, definition: str):
    existing = {row['name'] for row in db.execute(f'PRAGMA table_info({table})').fetchall()}
    if column not in existing:
        db.execute(f'ALTER TABLE {table} ADD COLUMN {column} {definition}')


def init_db(db_path: str):
    """Initialize schema, safe additive migrations, indexes, and single-source seed data."""
    with get_db(db_path) as db:
        if not db_path.startswith('/tmp/') and db_path != ':memory:':
            try:
                db.execute('PRAGMA journal_mode = WAL')
            except sqlite3.OperationalError:
                pass

        db.execute('''CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            default_persona TEXT NOT NULL DEFAULT 'standard',
            default_buffer_mins INTEGER NOT NULL DEFAULT 30,
            home_station TEXT NOT NULL DEFAULT '',
            theme TEXT NOT NULL DEFAULT 'light',
            notifications_enabled INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )''')
        _ensure_column(db, 'users', 'default_persona', "TEXT NOT NULL DEFAULT 'standard'")
        _ensure_column(db, 'users', 'default_buffer_mins', 'INTEGER NOT NULL DEFAULT 30')
        _ensure_column(db, 'users', 'home_station', "TEXT NOT NULL DEFAULT ''")
        _ensure_column(db, 'users', 'theme', "TEXT NOT NULL DEFAULT 'light'")
        _ensure_column(db, 'users', 'notifications_enabled', 'INTEGER NOT NULL DEFAULT 1')
        _ensure_column(db, 'users', 'created_at', 'TIMESTAMP DEFAULT CURRENT_TIMESTAMP')

        db.execute('''CREATE TABLE IF NOT EXISTS searches (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            journey_date TEXT NOT NULL,
            deadline TEXT NOT NULL,
            buffer INTEGER NOT NULL,
            persona TEXT NOT NULL DEFAULT 'standard',
            venue_name TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )''')
        _ensure_column(db, 'searches', 'persona', "TEXT NOT NULL DEFAULT 'standard'")
        _ensure_column(db, 'searches', 'venue_name', "TEXT NOT NULL DEFAULT ''")
        db.execute('CREATE INDEX IF NOT EXISTS idx_searches_user ON searches(user_id, id DESC)')

        db.execute('''CREATE TABLE IF NOT EXISTS demo_bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reference TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            passenger_name TEXT NOT NULL,
            passenger_age INTEGER NOT NULL,
            passenger_gender TEXT NOT NULL,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            journey_date TEXT NOT NULL,
            train_number TEXT NOT NULL,
            travel_class TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'DEMO CONFIRMED',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_bookings_user ON demo_bookings(user_id, id DESC)')

        db.execute('''CREATE TABLE IF NOT EXISTS trains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            train_number TEXT UNIQUE NOT NULL,
            train_name TEXT NOT NULL,
            train_type TEXT NOT NULL DEFAULT 'Express',
            source_code TEXT NOT NULL,
            source_name TEXT NOT NULL,
            dest_code TEXT NOT NULL,
            dest_name TEXT NOT NULL,
            dep_time TEXT NOT NULL,
            arr_time TEXT NOT NULL,
            days TEXT NOT NULL,
            distance_km INTEGER NOT NULL DEFAULT 0,
            classes_json TEXT NOT NULL,
            stops_json TEXT NOT NULL
        )''')
        _ensure_column(db, 'trains', 'train_type', "TEXT NOT NULL DEFAULT 'Express'")
        _ensure_column(db, 'trains', 'distance_km', 'INTEGER NOT NULL DEFAULT 0')

        db.execute('''CREATE TABLE IF NOT EXISTS stations (
            code TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            state TEXT NOT NULL,
            zone TEXT NOT NULL DEFAULT '',
            platforms INTEGER,
            city TEXT NOT NULL DEFAULT '',
            facilities_json TEXT NOT NULL DEFAULT '[]',
            transport_json TEXT NOT NULL DEFAULT '[]',
            accessibility_json TEXT NOT NULL DEFAULT '[]',
            contacts_json TEXT NOT NULL DEFAULT '{}',
            data_status TEXT NOT NULL DEFAULT 'verified_static',
            notes TEXT NOT NULL DEFAULT ''
        )''')

        db.execute('''CREATE TABLE IF NOT EXISTS saved_journeys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            purpose TEXT NOT NULL DEFAULT 'standard',
            venue_name TEXT NOT NULL DEFAULT '',
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            journey_date TEXT NOT NULL,
            deadline TEXT NOT NULL DEFAULT '',
            train_number TEXT NOT NULL DEFAULT '',
            train_name TEXT NOT NULL DEFAULT '',
            dep_time TEXT NOT NULL DEFAULT '',
            arr_time TEXT NOT NULL DEFAULT '',
            venue_travel_minutes INTEGER NOT NULL DEFAULT 0,
            spare_minutes INTEGER,
            risk_tag TEXT NOT NULL DEFAULT 'Planned',
            status TEXT NOT NULL DEFAULT 'Planned',
            pnr_number TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            reminder_enabled INTEGER NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_saved_journeys_user ON saved_journeys(user_id, journey_date ASC)')

        db.execute('''CREATE TABLE IF NOT EXISTS travel_expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            journey_id INTEGER,
            category TEXT NOT NULL,
            label TEXT NOT NULL,
            amount REAL NOT NULL,
            entry_type TEXT NOT NULL DEFAULT 'estimated',
            expense_date TEXT NOT NULL,
            notes TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
            FOREIGN KEY (journey_id) REFERENCES saved_journeys(id) ON DELETE SET NULL
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_expenses_user ON travel_expenses(user_id, id DESC)')

        db.execute('''CREATE TABLE IF NOT EXISTS group_journeys (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invite_code TEXT UNIQUE NOT NULL,
            creator_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            source TEXT NOT NULL,
            destination TEXT NOT NULL,
            journey_date TEXT NOT NULL,
            deadline TEXT NOT NULL DEFAULT '',
            train_number TEXT NOT NULL DEFAULT '',
            notes TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (creator_id) REFERENCES users(id) ON DELETE CASCADE
        )''')

        db.execute('''CREATE TABLE IF NOT EXISTS group_members (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            group_id INTEGER NOT NULL,
            user_id INTEGER,
            display_name TEXT NOT NULL,
            preference TEXT NOT NULL DEFAULT 'Any Seat',
            status TEXT NOT NULL DEFAULT 'Joined',
            joined_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (group_id) REFERENCES group_journeys(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_group_members_group ON group_members(group_id)')

        db.execute('''CREATE TABLE IF NOT EXISTS community_posts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            author_name TEXT NOT NULL,
            category TEXT NOT NULL,
            station_or_route TEXT NOT NULL DEFAULT '',
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            helpful_count INTEGER NOT NULL DEFAULT 0,
            report_count INTEGER NOT NULL DEFAULT 0,
            is_hidden INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
        )''')

        db.execute('''CREATE TABLE IF NOT EXISTS community_votes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, user_id),
            FOREIGN KEY (post_id) REFERENCES community_posts(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_community_votes_post ON community_votes(post_id)')

        db.execute('''CREATE TABLE IF NOT EXISTS community_reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            reason TEXT NOT NULL,
            details TEXT NOT NULL DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(post_id, user_id),
            FOREIGN KEY (post_id) REFERENCES community_posts(id) ON DELETE CASCADE,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_community_reports_post ON community_reports(post_id)')

        db.execute('''CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            title TEXT NOT NULL,
            message TEXT NOT NULL,
            kind TEXT NOT NULL DEFAULT 'info',
            is_read INTEGER NOT NULL DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )''')
        db.execute('CREATE INDEX IF NOT EXISTS idx_notifications_user ON notifications(user_id, id DESC)')

        # Seed single-source-of-truth trains
        for t in SEED_TRAINS:
            db.execute('''INSERT OR REPLACE INTO trains
                (train_number, train_name, train_type, source_code, source_name, dest_code, dest_name,
                 dep_time, arr_time, days, distance_km, classes_json, stops_json)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (
                    t['train_number'], t['train_name'], t.get('train_type', 'Express'),
                    t['source_code'], t['source_name'], t['dest_code'], t['dest_name'],
                    t['dep_time'], t['arr_time'], t['days'], int(t.get('distance_km', 0)),
                    json.dumps(t['classes']), json.dumps(t['stops'])
                )
            )

        # Seed synchronized stations
        for s in SEED_STATIONS:
            db.execute('''INSERT OR REPLACE INTO stations
                (code, name, state, zone, platforms, city, facilities_json, transport_json,
                 accessibility_json, contacts_json, data_status, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                (
                    s['code'], s['name'], s['state'], s.get('zone', ''),
                    s.get('platforms'), s.get('city', ''),
                    json.dumps(s.get('facilities', [])),
                    json.dumps(s.get('transport', [])),
                    json.dumps(s.get('accessibility', [])),
                    json.dumps(s.get('contacts', {})),
                    s.get('data_status', 'indicative_static'),
                    s.get('notes', '')
                )
            )

        # Seed 3 helpful moderated community starter tips only when empty
        count = db.execute('SELECT COUNT(*) AS c FROM community_posts').fetchone()['c']
        if count == 0:
            starters = [
                (
                    'TimeTrack Rail Team', 'Travel Tip', 'All Corridors',
                    'Keep a 60+ minute buffer for morning exam reporting',
                    'Most national exam centres (UPSC, JEE, NEET) close entry gates 30 minutes before the paper starts. Pair the Exam Centre persona preset (+30m) with at least 30-45 minutes of local transit margin to absorb minor signal delays.',
                    18
                ),
                (
                    'TimeTrack Rail Team', 'Station Experience', 'Mumbai CSMT (CSMT)',
                    'Exit tips for faster cab & metro connections at CSMT',
                    'Allow 10-15 extra minutes during weekday morning peak hours (8:30 AM - 10:30 AM) to walk from mainline platforms to the prepaid taxi/app-cab pickup area outside CSMT.',
                    11
                ),
                (
                    'TimeTrack Rail Team', 'Safety & Privacy', 'Community Guidelines',
                    'Never share PNR numbers, ticket PDFs, or phone numbers publicly',
                    'For passenger safety, TimeTrack Rail automatically blocks 10-digit PNR numbers, phone numbers, and email addresses from public community posts.',
                    24
                ),
            ]
            for author, cat, loc, title, body, helpful in starters:
                db.execute(
                    '''INSERT INTO community_posts (user_id, author_name, category, station_or_route, title, body, helpful_count)
                       VALUES (NULL, ?, ?, ?, ?, ?, ?)''',
                    (author, cat, loc, title, body, helpful)
                )
