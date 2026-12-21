import sqlite3
from flask import Blueprint, jsonify, request, session
from werkzeug.security import check_password_hash, generate_password_hash
from timetrack.db import get_db
from timetrack.services.planner import PERSONA_BUFFERS
from timetrack.services.security import login_required, rate_limit

auth_bp = Blueprint('auth', __name__, url_prefix='/api/auth')


def _public_user(row) -> dict:
    return {
        'id': row['id'],
        'name': row['name'],
        'email': row['email'],
        'default_persona': row['default_persona'],
        'default_buffer_mins': row['default_buffer_mins'],
        'home_station': row['home_station'],
        'theme': row['theme'],
        'notifications_enabled': bool(row['notifications_enabled']),
    }


@auth_bp.post('/register')
@rate_limit('register', max_requests=15, window_seconds=60)
def register():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if not (2 <= len(name) <= 80) or '@' not in email or '.' not in email.split('@')[-1] or len(password) < 8:
        return jsonify(error='Enter a valid name (2-80 chars), email, and password of 8+ characters.'), 400
    try:
        with get_db() as db:
            cursor = db.execute(
                'INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)',
                (name, email, generate_password_hash(password))
            )
            user_id = cursor.lastrowid
            db.execute(
                'INSERT INTO notifications (user_id, title, message, kind) VALUES (?, ?, ?, ?)',
                (user_id, 'Welcome to TimeTrack Rail', 'Save planned journeys, track expenses, and configure your default reporting buffer in Profile & Settings.', 'info')
            )
            row = db.execute('SELECT * FROM users WHERE id=?', (user_id,)).fetchone()
        session.clear()
        session.permanent = True
        session['user_id'] = user_id
        return jsonify(user=_public_user(row)), 201
    except sqlite3.IntegrityError:
        return jsonify(error='Email is already registered.'), 409


@auth_bp.post('/login')
@rate_limit('login', max_requests=20, window_seconds=60)
def login():
    data = request.get_json(silent=True) or {}
    email = str(data.get('email', '')).strip().lower()
    password = str(data.get('password', ''))
    if not email or not password:
        return jsonify(error='Enter both email and password.'), 400
    with get_db() as db:
        user = db.execute('SELECT * FROM users WHERE email=?', (email,)).fetchone()
    if not user or not check_password_hash(user['password_hash'], password):
        return jsonify(error='Invalid email or password.'), 401
    session.clear()
    session.permanent = True
    session['user_id'] = user['id']
    return jsonify(user=_public_user(user))


@auth_bp.post('/logout')
def logout():
    session.clear()
    return jsonify(message='Signed out successfully.')


@auth_bp.get('/me')
def me():
    if 'user_id' not in session:
        return jsonify(user=None)
    with get_db() as db:
        user = db.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()
    if not user:
        session.clear()
        return jsonify(user=None)
    return jsonify(user=_public_user(user))


@auth_bp.patch('/profile')
@login_required
def edit_profile():
    data = request.get_json(silent=True) or {}
    name = str(data.get('name', '')).strip()
    if not 2 <= len(name) <= 80:
        return jsonify(error='Name must be 2 to 80 characters.'), 400
    with get_db() as db:
        db.execute('UPDATE users SET name=? WHERE id=?', (name, session['user_id']))
        row = db.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()
    return jsonify(user=_public_user(row), message='Profile updated.')


@auth_bp.patch('/preferences')
@login_required
def update_preferences():
    data = request.get_json(silent=True) or {}
    persona = str(data.get('default_persona', 'standard')).strip().lower()
    if persona not in PERSONA_BUFFERS:
        return jsonify(error='Invalid default persona.'), 400
    try:
        buf = int(data.get('default_buffer_mins', 30))
        if not 0 <= buf <= 240:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify(error='Default buffer must be between 0 and 240 minutes.'), 400
    home_station = str(data.get('home_station', '')).strip()[:120]
    theme = str(data.get('theme', 'light')).strip().lower()
    if theme not in ('light', 'dark'):
        theme = 'light'
    notif = 1 if data.get('notifications_enabled', True) else 0
    with get_db() as db:
        db.execute(
            '''UPDATE users
               SET default_persona=?, default_buffer_mins=?, home_station=?, theme=?, notifications_enabled=?
               WHERE id=?''',
            (persona, buf, home_station, theme, notif, session['user_id'])
        )
        row = db.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()
    return jsonify(user=_public_user(row), message='Preferences saved.')


@auth_bp.post('/change-password')
@login_required
@rate_limit('change_password', max_requests=10, window_seconds=60)
def change_password():
    data = request.get_json(silent=True) or {}
    current_pw = str(data.get('current_password', ''))
    new_pw = str(data.get('new_password', ''))
    if len(new_pw) < 8:
        return jsonify(error='New password must be at least 8 characters.'), 400
    with get_db() as db:
        user = db.execute('SELECT * FROM users WHERE id=?', (session['user_id'],)).fetchone()
        if not user or not check_password_hash(user['password_hash'], current_pw):
            return jsonify(error='Current password is incorrect.'), 400
        db.execute('UPDATE users SET password_hash=? WHERE id=?', (generate_password_hash(new_pw), session['user_id']))
    return jsonify(message='Password updated successfully.')
