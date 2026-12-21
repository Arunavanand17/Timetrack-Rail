from datetime import date, time
from flask import Blueprint, current_app, jsonify, request, session
from timetrack.db import get_db
from timetrack.providers import (
    get_pnr_provider,
    get_provider_status_summary,
    get_railway_provider,
    get_station_provider,
    get_status_provider,
)
from timetrack.services.ai_service import build_search_ai_recommendation
from timetrack.services.planner import (
    PERSONA_BUFFERS,
    analyze_delay_matrix,
    run_deadline_search,
    run_smart_search,
)

train_bp = Blueprint('trains', __name__, url_prefix='/api')


@train_bp.get('/health')
def health():
    trains = get_railway_provider().list_trains()
    stations = get_station_provider().list_stations()
    return jsonify(
        status='running',
        project=current_app.config['APP_NAME'],
        version=current_app.config['VERSION'],
        railway_mode=f'timetable-seeded-{len(trains)}-trains',
        stations_count=len(stations),
        ai_mode='gemini' if current_app.config.get('GEMINI_API_KEY') else 'rule-based-fallback',
    )


@train_bp.get('/providers/status')
def providers_status():
    return jsonify(providers=get_provider_status_summary(current_app.config))


@train_bp.get('/personas')
def list_personas():
    return jsonify(personas=list(PERSONA_BUFFERS.values()))


@train_bp.get('/stations')
def list_stations():
    q = request.args.get('q', '').strip()
    stations = get_station_provider().list_stations(q)
    return jsonify(stations=stations, count=len(stations), data_status='indicative_static')


@train_bp.get('/stations/<code>')
def get_station_detail(code):
    station = get_station_provider().get_station(code)
    if not station:
        return jsonify(error='Station not found in directory.'), 404
    # Attach scheduled trains halting at this station
    all_trains = get_railway_provider().list_trains()
    halting = []
    for t in all_trains:
        for s in t['stops']:
            if (s.get('code') or '').upper() == station['code'].upper():
                halting.append({
                    'train_number': t['train_number'],
                    'train_name': t['train_name'],
                    'train_type': t['train_type'],
                    'arr': s['arr'],
                    'dep': s['dep'],
                    'days': t['days'],
                })
                break
    return jsonify(station=station, trains=halting, data_status='indicative_static')


@train_bp.get('/trains')
def list_all_trains():
    trains = get_railway_provider().list_trains()
    return jsonify(trains=trains, count=len(trains), data_status='scheduled')


@train_bp.get('/trains/corridors')
def list_corridors():
    trains = get_railway_provider().list_trains()
    corridors = {}
    for t in trains:
        key = f"{t['source_code']}-{t['dest_code']}"
        if key not in corridors:
            corridors[key] = {
                'source': f"{t['source_name']} ({t['source_code']})",
                'destination': f"{t['dest_name']} ({t['dest_code']})",
                'train_count': 0,
                'distance_km': t.get('distance_km', 0),
            }
        corridors[key]['train_count'] += 1
    return jsonify(corridors=list(corridors.values()), data_status='scheduled')


@train_bp.post('/trains/search')
def deadline_search():
    """Signature Backward-Chained Deadline-First Train Discovery Endpoint."""
    data = request.get_json(silent=True) or {}
    source_raw = str(data.get('source', '')).strip()
    dest_raw = str(data.get('destination', '')).strip()
    journey_date_str = str(data.get('journey_date', '')).strip()
    deadline_str = str(data.get('deadline', '')).strip()
    persona_key = str(data.get('persona', 'standard')).strip().lower()
    venue_name = str(data.get('venue_name', '')).strip()[:120]

    if not source_raw or not dest_raw:
        return jsonify(error='Enter both origin and destination stations.'), 400
    if source_raw.casefold() == dest_raw.casefold():
        return jsonify(error='Origin and destination stations must be different.'), 400

    try:
        j_date = date.fromisoformat(journey_date_str)
        d_time = time.fromisoformat(deadline_str)
        venue_mins = int(data.get('venue_travel_minutes', data.get('buffer', 30)))
        if not 0 <= venue_mins <= 360:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify(error='Invalid date, deadline time, or station-to-venue travel time (0-360 mins).'), 400

    trains = get_railway_provider().list_trains()
    result = run_deadline_search(
        trains, source_raw, dest_raw, j_date, d_time, venue_mins, persona_key, venue_name
    )

    if 'user_id' in session:
        with get_db() as db:
            db.execute(
                '''INSERT INTO searches (user_id, source, destination, journey_date, deadline, buffer, persona, venue_name)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)''',
                (
                    session['user_id'], source_raw, dest_raw, j_date.isoformat(),
                    d_time.strftime('%H:%M'), result['total_transit_minutes'],
                    result['persona']['key'], venue_name
                )
            )

    ai_text, ai_mode = build_search_ai_recommendation(
        source_raw, dest_raw, result['deadline'], result['total_transit_minutes'],
        result['persona']['label'], result['trains'],
        result['rejected_count'], result['skipped_day_count']
    )
    result['ai_recommendation'] = ai_text
    result['ai_mode'] = ai_mode
    return jsonify(result)


@train_bp.post('/trains/smart-search')
def smart_search():
    """General Smart Train Search with filters and sorting."""
    data = request.get_json(silent=True) or {}
    source_raw = str(data.get('source', '')).strip()
    dest_raw = str(data.get('destination', '')).strip()
    journey_date_str = str(data.get('journey_date', '')).strip()
    travel_class = str(data.get('travel_class', '')).strip()
    train_type = str(data.get('train_type', '')).strip()
    dep_window = str(data.get('dep_window', '')).strip()
    sort_by = str(data.get('sort_by', 'departure')).strip().lower()
    raw_max_stops = data.get('max_stops')
    max_stops = None
    if raw_max_stops not in (None, '', 'all'):
        try:
            max_stops = max(0, int(raw_max_stops))
        except (ValueError, TypeError):
            return jsonify(error='Invalid max stops filter.'), 400

    if not source_raw or not dest_raw:
        return jsonify(error='Enter both origin and destination stations.'), 400
    if source_raw.casefold() == dest_raw.casefold():
        return jsonify(error='Origin and destination stations must be different.'), 400
    try:
        j_date = date.fromisoformat(journey_date_str)
    except (ValueError, TypeError):
        return jsonify(error='Enter a valid travel date (YYYY-MM-DD).'), 400

    trains = get_railway_provider().list_trains()
    result = run_smart_search(
        trains, source_raw, dest_raw, j_date,
        travel_class=travel_class, train_type=train_type,
        dep_window=dep_window, max_stops=max_stops, sort_by=sort_by
    )
    return jsonify(result)


@train_bp.post('/delay/analyze')
def delay_analyze():
    data = request.get_json(silent=True) or {}
    source_raw = str(data.get('source', '')).strip()
    dest_raw = str(data.get('destination', '')).strip()
    journey_date_str = str(data.get('journey_date', '')).strip()
    deadline_str = str(data.get('deadline', '')).strip()
    persona_key = str(data.get('persona', 'standard')).strip().lower()
    if not source_raw or not dest_raw:
        return jsonify(error='Enter both origin and destination stations.'), 400
    try:
        j_date = date.fromisoformat(journey_date_str)
        d_time = time.fromisoformat(deadline_str)
        venue_mins = int(data.get('venue_travel_minutes', 30))
        if not 0 <= venue_mins <= 360:
            raise ValueError()
    except (ValueError, TypeError):
        return jsonify(error='Invalid date, deadline, or transit minutes.'), 400

    trains = get_railway_provider().list_trains()
    return jsonify(analyze_delay_matrix(trains, source_raw, dest_raw, j_date, d_time, venue_mins, persona_key))


@train_bp.get('/trains/live')
def live_train():
    number = request.args.get('train_number', '').strip()
    if not number:
        return jsonify(error='Enter a train number or name.'), 400
    return jsonify(get_status_provider().get_live_status(number))


@train_bp.get('/pnr/<pnr_number>')
def check_pnr(pnr_number):
    if not pnr_number.isdigit() or len(pnr_number) != 10:
        return jsonify(error='PNR must be exactly 10 digits.'), 400
    return jsonify(get_pnr_provider().get_pnr_status(pnr_number))
