import secrets
from datetime import date
from flask import Blueprint, jsonify, request, session
from timetrack.db import get_db
from timetrack.services.security import detect_sensitive_pii, login_required, rate_limit

community_bp = Blueprint('community', __name__, url_prefix='/api')


# --- Group Travel ---
@community_bp.get('/groups')
@login_required
def list_groups():
    uid = session['user_id']
    with get_db() as db:
        rows = db.execute(
            '''SELECT DISTINCT g.* FROM group_journeys g
               LEFT JOIN group_members m ON m.group_id = g.id
               WHERE g.creator_id=? OR m.user_id=?
               ORDER BY g.journey_date ASC, g.id DESC''',
            (uid, uid)
        ).fetchall()
        groups = []
        for g in rows:
            members = db.execute(
                'SELECT id, display_name, preference, status, joined_at FROM group_members WHERE group_id=? ORDER BY id ASC',
                (g['id'],)
            ).fetchall()
            gd = dict(g)
            gd['is_creator'] = (g['creator_id'] == uid)
            gd['members'] = [dict(m) for m in members]
            groups.append(gd)
    return jsonify(groups=groups)


@community_bp.post('/groups')
@login_required
def create_group():
    data = request.get_json(silent=True) or {}
    title = str(data.get('title', '')).strip()[:120]
    source = str(data.get('source', '')).strip()[:120]
    destination = str(data.get('destination', '')).strip()[:120]
    journey_date = str(data.get('journey_date', '')).strip()
    deadline = str(data.get('deadline', '')).strip()[:10]
    train_number = str(data.get('train_number', '')).strip()[:20]
    notes = str(data.get('notes', '')).strip()[:500]
    if not title or not source or not destination or not journey_date:
        return jsonify(error='Title, source, destination, and journey date are required.'), 400
    try:
        date.fromisoformat(journey_date)
    except ValueError:
        return jsonify(error='Enter a valid journey date.'), 400

    invite_code = 'TTR-' + secrets.token_hex(3).upper()
    with get_db() as db:
        user = db.execute('SELECT name FROM users WHERE id=?', (session['user_id'],)).fetchone()
        creator_name = user['name'] if user else 'Organizer'
        cur = db.execute(
            '''INSERT INTO group_journeys (invite_code, creator_id, title, source, destination, journey_date, deadline, train_number, notes)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (invite_code, session['user_id'], title, source, destination, journey_date, deadline, train_number, notes)
        )
        gid = cur.lastrowid
        db.execute(
            'INSERT INTO group_members (group_id, user_id, display_name, preference, status) VALUES (?, ?, ?, ?, ?)',
            (gid, session['user_id'], creator_name, str(data.get('preference', 'Window Seat')).strip()[:60] or 'Any Seat', 'Organizer')
        )
    return jsonify(group_id=gid, invite_code=invite_code, message='Group journey created.'), 201


@community_bp.post('/groups/join')
@login_required
def join_group():
    data = request.get_json(silent=True) or {}
    code = str(data.get('invite_code', '')).strip().upper()
    preference = str(data.get('preference', 'Any Seat')).strip()[:60] or 'Any Seat'
    if not code:
        return jsonify(error='Enter an invite code.'), 400
    with get_db() as db:
        group = db.execute('SELECT * FROM group_journeys WHERE UPPER(invite_code)=?', (code,)).fetchone()
        if not group:
            return jsonify(error='Group journey not found for that invite code.'), 404
        existing = db.execute(
            'SELECT id FROM group_members WHERE group_id=? AND user_id=?',
            (group['id'], session['user_id'])
        ).fetchone()
        if existing:
            return jsonify(error='You are already part of this group journey.'), 409
        user = db.execute('SELECT name FROM users WHERE id=?', (session['user_id'],)).fetchone()
        db.execute(
            'INSERT INTO group_members (group_id, user_id, display_name, preference, status) VALUES (?, ?, ?, ?, ?)',
            (group['id'], session['user_id'], user['name'] if user else 'Traveller', preference, 'Joined')
        )
    return jsonify(message=f"Joined group journey: {group['title']}.")


@community_bp.delete('/groups/<int:group_id>')
@login_required
def delete_group(group_id):
    with get_db() as db:
        res = db.execute(
            'DELETE FROM group_journeys WHERE id=? AND creator_id=?',
            (group_id, session['user_id'])
        )
    if not res.rowcount:
        return jsonify(error='Group journey not found or you are not the organizer.'), 404
    return jsonify(message='Group journey deleted.')


# --- Travel Community (with strict PII protection & moderation reporting) ---
@community_bp.get('/community/posts')
def list_posts():
    category = request.args.get('category', '').strip()
    with get_db() as db:
        if category and category != 'All':
            rows = db.execute(
                '''SELECT id, author_name, category, station_or_route, title, body, helpful_count, report_count, created_at
                   FROM community_posts WHERE is_hidden=0 AND category=? ORDER BY id DESC LIMIT 50''',
                (category,)
            ).fetchall()
        else:
            rows = db.execute(
                '''SELECT id, author_name, category, station_or_route, title, body, helpful_count, report_count, created_at
                   FROM community_posts WHERE is_hidden=0 ORDER BY id DESC LIMIT 50'''
            ).fetchall()
    return jsonify(posts=[dict(r) for r in rows])


@community_bp.post('/community/posts')
@login_required
@rate_limit('community_post', max_requests=10, window_seconds=300)
def create_post():
    data = request.get_json(silent=True) or {}
    category = str(data.get('category', 'Travel Tip')).strip()[:40]
    if category not in ('Travel Tip', 'Station Experience', 'Q&A', 'Safety & Privacy'):
        category = 'Travel Tip'
    station_or_route = str(data.get('station_or_route', '')).strip()[:100]
    title = str(data.get('title', '')).strip()[:120]
    body = str(data.get('body', '')).strip()[:800]
    if len(title) < 5 or len(body) < 15:
        return jsonify(error='Title (5+ chars) and message (15+ chars) are required.'), 400

    pii = detect_sensitive_pii(f'{title} {body} {station_or_route}')
    if pii:
        return jsonify(
            error=f"For passenger privacy, please remove personal {', '.join(pii)} before posting publicly."
        ), 400

    with get_db() as db:
        user = db.execute('SELECT name FROM users WHERE id=?', (session['user_id'],)).fetchone()
        author = user['name'] if user else 'Traveller'
        cur = db.execute(
            '''INSERT INTO community_posts (user_id, author_name, category, station_or_route, title, body)
               VALUES (?, ?, ?, ?, ?, ?)''',
            (session['user_id'], author, category, station_or_route, title, body)
        )
        row = db.execute(
            'SELECT id, author_name, category, station_or_route, title, body, helpful_count, report_count, created_at FROM community_posts WHERE id=?',
            (cur.lastrowid,)
        ).fetchone()
    return jsonify(post=dict(row), message='Post published to the community.'), 201


@community_bp.post('/community/posts/<int:post_id>/helpful')
def mark_helpful(post_id):
    with get_db() as db:
        res = db.execute('UPDATE community_posts SET helpful_count = helpful_count + 1 WHERE id=? AND is_hidden=0', (post_id,))
        if not res.rowcount:
            return jsonify(error='Post not found.'), 404
        row = db.execute('SELECT helpful_count FROM community_posts WHERE id=?', (post_id,)).fetchone()
    return jsonify(helpful_count=row['helpful_count'])


@community_bp.post('/community/posts/<int:post_id>/report')
def report_post(post_id):
    with get_db() as db:
        res = db.execute('UPDATE community_posts SET report_count = report_count + 1 WHERE id=? AND is_hidden=0', (post_id,))
        if not res.rowcount:
            return jsonify(error='Post not found.'), 404
        db.execute('UPDATE community_posts SET is_hidden=1 WHERE id=? AND report_count>=5', (post_id,))
    return jsonify(message='Thank you. Post has been flagged for moderation review.')
