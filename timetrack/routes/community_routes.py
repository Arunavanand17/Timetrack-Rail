import secrets
import sqlite3
from datetime import date
from flask import Blueprint, jsonify, request, session
from timetrack.db import get_db
from timetrack.services.security import detect_sensitive_pii, login_required, rate_limit

community_bp = Blueprint('community', __name__, url_prefix='/api')

VALID_COMMUNITY_CATEGORIES = ('Travel Tip', 'Station Experience', 'Q&A', 'Safety & Privacy')
VALID_REPORT_REASONS = ('Spam', 'Personal Info / PNR', 'Inaccurate Information', 'Abusive / Harassment', 'Other')
AUTO_HIDE_REPORT_THRESHOLD = 5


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


# --- Travel Community (with strict PII protection, auth-gated votes & moderation reporting) ---
@community_bp.get('/community/posts')
def list_posts():
    category = request.args.get('category', '').strip()
    if category and category != 'All' and category not in VALID_COMMUNITY_CATEGORIES:
        return jsonify(error='Invalid community category.'), 400
    uid = session.get('user_id')
    with get_db() as db:
        if category and category != 'All':
            rows = db.execute(
                '''SELECT id, user_id, author_name, category, station_or_route, title, body, helpful_count, report_count, created_at
                   FROM community_posts WHERE is_hidden=0 AND category=? ORDER BY id DESC LIMIT 50''',
                (category,)
            ).fetchall()
        else:
            rows = db.execute(
                '''SELECT id, user_id, author_name, category, station_or_route, title, body, helpful_count, report_count, created_at
                   FROM community_posts WHERE is_hidden=0 ORDER BY id DESC LIMIT 50'''
            ).fetchall()
        voted_ids = set()
        reported_ids = set()
        if uid:
            voted_ids = {r['post_id'] for r in db.execute('SELECT post_id FROM community_votes WHERE user_id=?', (uid,)).fetchall()}
            reported_ids = {r['post_id'] for r in db.execute('SELECT post_id FROM community_reports WHERE user_id=?', (uid,)).fetchall()}

    posts = []
    for r in rows:
        item = dict(r)
        is_owner = bool(uid and item.get('user_id') == uid)
        item.pop('user_id', None)
        item['is_owner'] = is_owner
        item['user_has_voted'] = item['id'] in voted_ids
        item['user_has_reported'] = item['id'] in reported_ids
        posts.append(item)
    return jsonify(posts=posts)


@community_bp.post('/community/posts')
@login_required
@rate_limit('community_post', max_requests=10, window_seconds=300)
def create_post():
    data = request.get_json(silent=True) or {}
    category = str(data.get('category', 'Travel Tip')).strip()[:40]
    if category not in VALID_COMMUNITY_CATEGORIES:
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
    post = dict(row)
    post['is_owner'] = True
    post['user_has_voted'] = False
    post['user_has_reported'] = False
    return jsonify(post=post, message='Post published to the community.'), 201


@community_bp.delete('/community/posts/<int:post_id>')
@login_required
@rate_limit('community_delete', max_requests=20, window_seconds=300)
def delete_post(post_id):
    with get_db() as db:
        res = db.execute(
            'DELETE FROM community_posts WHERE id=? AND user_id=?',
            (post_id, session['user_id'])
        )
    if not res.rowcount:
        return jsonify(error='Post not found or you are not the author.'), 404
    return jsonify(message='Post deleted.')


@community_bp.post('/community/posts/<int:post_id>/helpful')
@login_required
@rate_limit('community_vote', max_requests=30, window_seconds=60)
def mark_helpful(post_id):
    uid = session['user_id']
    with get_db() as db:
        post = db.execute('SELECT id, helpful_count FROM community_posts WHERE id=? AND is_hidden=0', (post_id,)).fetchone()
        if not post:
            return jsonify(error='Post not found.'), 404
        try:
            db.execute('INSERT INTO community_votes (post_id, user_id) VALUES (?, ?)', (post_id, uid))
        except sqlite3.IntegrityError:
            return jsonify(error='You have already marked this post as helpful.', helpful_count=post['helpful_count']), 409
        db.execute('UPDATE community_posts SET helpful_count = helpful_count + 1 WHERE id=?', (post_id,))
        row = db.execute('SELECT helpful_count FROM community_posts WHERE id=?', (post_id,)).fetchone()
    return jsonify(helpful_count=row['helpful_count'], user_has_voted=True)


@community_bp.post('/community/posts/<int:post_id>/report')
@login_required
@rate_limit('community_report', max_requests=10, window_seconds=300)
def report_post(post_id):
    data = request.get_json(silent=True) or {}
    reason = str(data.get('reason', '')).strip()
    details = str(data.get('details', '')).strip()[:300]
    if reason not in VALID_REPORT_REASONS:
        return jsonify(
            error=f"Select a valid report reason: {', '.join(VALID_REPORT_REASONS)}."
        ), 400
    uid = session['user_id']
    with get_db() as db:
        post = db.execute('SELECT id, user_id FROM community_posts WHERE id=? AND is_hidden=0', (post_id,)).fetchone()
        if not post:
            return jsonify(error='Post not found.'), 404
        if post['user_id'] is not None and post['user_id'] == uid:
            return jsonify(error='You cannot report your own post. You can delete it instead.'), 400
        try:
            db.execute(
                'INSERT INTO community_reports (post_id, user_id, reason, details) VALUES (?, ?, ?, ?)',
                (post_id, uid, reason, details)
            )
        except sqlite3.IntegrityError:
            return jsonify(error='You have already reported this post.'), 409
        db.execute(
            'UPDATE community_posts SET report_count = (SELECT COUNT(*) FROM community_reports WHERE post_id=?) WHERE id=?',
            (post_id, post_id)
        )
        db.execute(
            'UPDATE community_posts SET is_hidden=1 WHERE id=? AND report_count>=?',
            (post_id, AUTO_HIDE_REPORT_THRESHOLD)
        )
    return jsonify(message='Thank you. Your report has been recorded for moderation review.', user_has_reported=True)
