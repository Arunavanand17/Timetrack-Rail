import secrets
from datetime import date
from flask import Blueprint, jsonify, request, session
from timetrack.db import get_db
from timetrack.services.security import login_required

journey_bp = Blueprint('journeys', __name__, url_prefix='/api')

VALID_JOURNEY_STATUSES = ('Planned', 'Upcoming', 'In Progress', 'Completed', 'Cancelled')
VALID_EXPENSE_CATEGORIES = ('Train Fare', 'Local Transport', 'Food', 'Accommodation', 'Other')
VALID_CLASSES = ('SL', '3A', '2A', '1A', 'CC', '2S', 'EC')
VALID_GENDERS = ('Male', 'Female', 'Other', 'Prefer not to say')


# --- Saved Search History (preserved) ---
@journey_bp.get('/searches')
@login_required
def saved_searches():
    with get_db() as db:
        rows = db.execute(
            'SELECT * FROM searches WHERE user_id=? ORDER BY id DESC LIMIT 30',
            (session['user_id'],)
        ).fetchall()
    return jsonify(searches=[dict(row) for row in rows])


@journey_bp.delete('/searches/<int:search_id>')
@login_required
def delete_search(search_id):
    with get_db() as db:
        result = db.execute(
            'DELETE FROM searches WHERE id=? AND user_id=?',
            (search_id, session['user_id'])
        )
    if not result.rowcount:
        return jsonify(error='Saved search not found.'), 404
    return jsonify(message='Search deleted.')


# --- My Journeys (full personal travel dashboard) ---
@journey_bp.get('/journeys')
@login_required
def list_journeys():
    status_filter = request.args.get('status', '').strip()
    with get_db() as db:
        if status_filter in VALID_JOURNEY_STATUSES:
            rows = db.execute(
                'SELECT * FROM saved_journeys WHERE user_id=? AND status=? ORDER BY journey_date ASC, id DESC',
                (session['user_id'], status_filter)
            ).fetchall()
        else:
            rows = db.execute(
                'SELECT * FROM saved_journeys WHERE user_id=? ORDER BY journey_date ASC, id DESC',
                (session['user_id'],)
            ).fetchall()
    return jsonify(journeys=[dict(r) for r in rows])


@journey_bp.post('/journeys')
@login_required
def create_journey():
    data = request.get_json(silent=True) or {}
    source = str(data.get('source', '')).strip()[:120]
    destination = str(data.get('destination', '')).strip()[:120]
    journey_date = str(data.get('journey_date', '')).strip()
    if not source or not destination or not journey_date:
        return jsonify(error='Source, destination, and journey date are required.'), 400
    try:
        date.fromisoformat(journey_date)
    except ValueError:
        return jsonify(error='Enter a valid journey date (YYYY-MM-DD).'), 400

    title = str(data.get('title', '')).strip()[:120] or f'{source.split("(")[0].strip()} → {destination.split("(")[0].strip()}'
    purpose = str(data.get('purpose', 'standard')).strip()[:40]
    venue_name = str(data.get('venue_name', '')).strip()[:120]
    deadline = str(data.get('deadline', '')).strip()[:10]
    train_number = str(data.get('train_number', '')).strip()[:20]
    train_name = str(data.get('train_name', '')).strip()[:120]
    dep_time = str(data.get('dep_time', '')).strip()[:10]
    arr_time = str(data.get('arr_time', '')).strip()[:10]
    risk_tag = str(data.get('risk_tag', 'Planned')).strip()[:30]
    status = str(data.get('status', 'Planned')).strip()
    if status not in VALID_JOURNEY_STATUSES:
        status = 'Planned'
    pnr_number = str(data.get('pnr_number', '')).strip()
    if pnr_number and (not pnr_number.isdigit() or len(pnr_number) != 10):
        return jsonify(error='PNR must be blank or exactly 10 digits.'), 400
    notes = str(data.get('notes', '')).strip()[:600]
    try:
        venue_mins = max(0, min(360, int(data.get('venue_travel_minutes', 0))))
    except (ValueError, TypeError):
        venue_mins = 0
    spare_minutes = data.get('spare_minutes')
    if spare_minutes is not None:
        try:
            spare_minutes = int(spare_minutes)
        except (ValueError, TypeError):
            spare_minutes = None
    reminder_enabled = 1 if data.get('reminder_enabled', True) else 0

    with get_db() as db:
        cur = db.execute(
            '''INSERT INTO saved_journeys
               (user_id, title, purpose, venue_name, source, destination, journey_date, deadline,
                train_number, train_name, dep_time, arr_time, venue_travel_minutes, spare_minutes,
                risk_tag, status, pnr_number, notes, reminder_enabled)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (
                session['user_id'], title, purpose, venue_name, source, destination, journey_date, deadline,
                train_number, train_name, dep_time, arr_time, venue_mins, spare_minutes,
                risk_tag, status, pnr_number, notes, reminder_enabled
            )
        )
        jid = cur.lastrowid
        if reminder_enabled:
            db.execute(
                'INSERT INTO notifications (user_id, title, message, kind) VALUES (?, ?, ?, ?)',
                (session['user_id'], f'Journey saved: {title}', f'Scheduled for {journey_date}' + (f' (Deadline {deadline})' if deadline else '') + '. Verify live NTES status before departure.', 'reminder')
            )
        row = db.execute('SELECT * FROM saved_journeys WHERE id=?', (jid,)).fetchone()
    return jsonify(journey=dict(row), message='Journey saved to My Journeys.'), 201


@journey_bp.patch('/journeys/<int:journey_id>')
@login_required
def update_journey(journey_id):
    data = request.get_json(silent=True) or {}
    with get_db() as db:
        existing = db.execute(
            'SELECT * FROM saved_journeys WHERE id=? AND user_id=?',
            (journey_id, session['user_id'])
        ).fetchone()
        if not existing:
            return jsonify(error='Journey not found.'), 404
        status = str(data.get('status', existing['status'])).strip()
        if status not in VALID_JOURNEY_STATUSES:
            return jsonify(error='Invalid journey status.'), 400
        notes = str(data.get('notes', existing['notes'])).strip()[:600]
        reminder_enabled = 1 if data.get('reminder_enabled', existing['reminder_enabled']) else 0
        db.execute(
            '''UPDATE saved_journeys
               SET status=?, notes=?, reminder_enabled=?, updated_at=CURRENT_TIMESTAMP
               WHERE id=? AND user_id=?''',
            (status, notes, reminder_enabled, journey_id, session['user_id'])
        )
        row = db.execute('SELECT * FROM saved_journeys WHERE id=?', (journey_id,)).fetchone()
    return jsonify(journey=dict(row), message='Journey updated.')


@journey_bp.delete('/journeys/<int:journey_id>')
@login_required
def delete_journey(journey_id):
    with get_db() as db:
        res = db.execute(
            'DELETE FROM saved_journeys WHERE id=? AND user_id=?',
            (journey_id, session['user_id'])
        )
    if not res.rowcount:
        return jsonify(error='Journey not found.'), 404
    return jsonify(message='Journey removed.')


# --- Demo Bookings (preserved) ---
@journey_bp.post('/bookings/demo')
@login_required
def create_demo_booking():
    data = request.get_json(silent=True) or {}
    passenger = str(data.get('passenger_name', '')).strip()
    gender = str(data.get('passenger_gender', '')).strip()
    source = str(data.get('source', '')).strip()
    destination = str(data.get('destination', '')).strip()
    journey_date = str(data.get('journey_date', '')).strip()
    train_number = str(data.get('train_number', '')).strip()
    travel_class = str(data.get('travel_class', '')).strip()
    try:
        age = int(data.get('passenger_age'))
        date.fromisoformat(journey_date)
        if not 1 <= age <= 120:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify(error='Enter a valid age (1-120) and journey date.'), 400
    if (
        not 2 <= len(passenger) <= 100
        or not source or not destination
        or source.casefold() == destination.casefold()
        or not train_number
        or gender not in VALID_GENDERS
        or travel_class not in VALID_CLASSES
    ):
        return jsonify(error='Complete all passenger and journey fields correctly.'), 400
    reference = 'TTRDEMO-' + secrets.token_hex(5).upper()
    with get_db() as db:
        db.execute(
            '''INSERT INTO demo_bookings
               (reference, user_id, passenger_name, passenger_age, passenger_gender, source, destination, journey_date, train_number, travel_class)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (reference, session['user_id'], passenger, age, gender, source, destination, journey_date, train_number, travel_class)
        )
    return jsonify(
        mode='demo',
        reference=reference,
        status='DEMO CONFIRMED',
        irctc_url='https://www.irctc.co.in/nget/train-search',
        message='Demo booking saved (NOT a real ticket). Use IRCTC for official booking.'
    ), 201


@journey_bp.get('/bookings')
@login_required
def list_demo_bookings():
    with get_db() as db:
        rows = db.execute(
            '''SELECT id, reference, passenger_name, passenger_age, passenger_gender,
                      source, destination, journey_date, train_number, travel_class, status, created_at
               FROM demo_bookings WHERE user_id=? ORDER BY id DESC LIMIT 50''',
            (session['user_id'],)
        ).fetchall()
    return jsonify(mode='demo', bookings=[dict(r) for r in rows])


@journey_bp.delete('/bookings/<int:booking_id>')
@login_required
def cancel_demo_booking(booking_id):
    with get_db() as db:
        result = db.execute(
            "UPDATE demo_bookings SET status='DEMO CANCELLED' WHERE id=? AND user_id=? AND status='DEMO CONFIRMED'",
            (booking_id, session['user_id'])
        )
    if not result.rowcount:
        return jsonify(error='Active demo booking not found.'), 404
    return jsonify(mode='demo', message='Demo booking cancelled.')


# --- Travel Budget & Expenses ---
@journey_bp.get('/expenses')
@login_required
def list_expenses():
    with get_db() as db:
        rows = db.execute(
            'SELECT * FROM travel_expenses WHERE user_id=? ORDER BY expense_date DESC, id DESC',
            (session['user_id'],)
        ).fetchall()
    expenses = [dict(r) for r in rows]
    est_total = round(sum(e['amount'] for e in expenses if e['entry_type'] == 'estimated'), 2)
    act_total = round(sum(e['amount'] for e in expenses if e['entry_type'] == 'actual'), 2)
    by_category = {}
    for cat in VALID_EXPENSE_CATEGORIES:
        by_category[cat] = {
            'estimated': round(sum(e['amount'] for e in expenses if e['category'] == cat and e['entry_type'] == 'estimated'), 2),
            'actual': round(sum(e['amount'] for e in expenses if e['category'] == cat and e['entry_type'] == 'actual'), 2),
        }
    return jsonify(
        expenses=expenses,
        summary={
            'estimated_total': est_total,
            'actual_total': act_total,
            'remaining_budget': round(est_total - act_total, 2),
            'by_category': by_category,
        }
    )


@journey_bp.post('/expenses')
@login_required
def create_expense():
    data = request.get_json(silent=True) or {}
    category = str(data.get('category', 'Other')).strip()
    if category not in VALID_EXPENSE_CATEGORIES:
        return jsonify(error='Invalid expense category.'), 400
    label = str(data.get('label', '')).strip()[:120]
    if not label:
        return jsonify(error='Enter an expense description.'), 400
    entry_type = str(data.get('entry_type', 'estimated')).strip().lower()
    if entry_type not in ('estimated', 'actual'):
        return jsonify(error='Entry type must be estimated or actual.'), 400
    expense_date = str(data.get('expense_date', date.today().isoformat())).strip()
    try:
        date.fromisoformat(expense_date)
        amount = float(data.get('amount'))
        if not 0 < amount <= 1000000:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify(error='Enter a valid positive amount and date.'), 400
    notes = str(data.get('notes', '')).strip()[:300]
    journey_id = data.get('journey_id')
    if journey_id in ('', None):
        journey_id = None
    else:
        try:
            journey_id = int(journey_id)
        except (ValueError, TypeError):
            journey_id = None

    with get_db() as db:
        if journey_id is not None:
            owned = db.execute(
                'SELECT id FROM saved_journeys WHERE id=? AND user_id=?',
                (journey_id, session['user_id'])
            ).fetchone()
            if not owned:
                journey_id = None
        cur = db.execute(
            '''INSERT INTO travel_expenses (user_id, journey_id, category, label, amount, entry_type, expense_date, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
            (session['user_id'], journey_id, category, label, round(amount, 2), entry_type, expense_date, notes)
        )
        row = db.execute('SELECT * FROM travel_expenses WHERE id=?', (cur.lastrowid,)).fetchone()
    return jsonify(expense=dict(row), message='Expense recorded.'), 201


@journey_bp.delete('/expenses/<int:expense_id>')
@login_required
def delete_expense(expense_id):
    with get_db() as db:
        res = db.execute(
            'DELETE FROM travel_expenses WHERE id=? AND user_id=?',
            (expense_id, session['user_id'])
        )
    if not res.rowcount:
        return jsonify(error='Expense not found.'), 404
    return jsonify(message='Expense deleted.')


# --- Notifications ---
@journey_bp.get('/notifications')
@login_required
def list_notifications():
    with get_db() as db:
        rows = db.execute(
            'SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 25',
            (session['user_id'],)
        ).fetchall()
    return jsonify(
        notifications=[dict(r) for r in rows],
        unread_count=sum(1 for r in rows if not r['is_read'])
    )


@journey_bp.post('/notifications/read-all')
@login_required
def mark_notifications_read():
    with get_db() as db:
        db.execute('UPDATE notifications SET is_read=1 WHERE user_id=?', (session['user_id'],))
    return jsonify(message='All notifications marked as read.')
