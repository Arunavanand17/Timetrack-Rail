import re
from datetime import date, datetime, time, timedelta
from typing import Any
from timetrack.providers.base import DataTrustLevel

DAY_MAP = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']

PERSONA_BUFFERS = {
    'standard': {'key': 'standard', 'label': 'Standard / Personal Travel', 'short': 'Personal', 'extra_mins': 0},
    'exam': {'key': 'exam', 'label': 'Exam Centre (Gate Closure +30m)', 'short': 'Exam', 'extra_mins': 30},
    'interview': {'key': 'interview', 'label': 'Job Interview (Security/Check-in +20m)', 'short': 'Interview', 'extra_mins': 20},
    'hospital': {'key': 'hospital', 'label': 'Hospital OPD (Registration +25m)', 'short': 'Hospital', 'extra_mins': 25},
    'flight': {'key': 'flight', 'label': 'Flight Connection (Check-in/Bag Drop +60m)', 'short': 'Flight', 'extra_mins': 60},
    'meeting': {'key': 'meeting', 'label': 'Business Meeting (Reception/Setup +15m)', 'short': 'Meeting', 'extra_mins': 15},
}

_PAREN_CODE_RE = re.compile(r'\(([A-Z0-9]{2,5})\)')


def extract_query_token(raw: str) -> tuple[str, str]:
    """Return (code_token, clean_name_token) without greedy false positives."""
    text = (raw or '').strip()
    if not text:
        return '', ''
    match = _PAREN_CODE_RE.search(text.upper())
    if match:
        code = match.group(1).upper()
        clean_name = text.split('(')[0].strip().upper()
        return code, clean_name
    upper = text.upper()
    return upper, upper


def _stop_matches(stop: dict[str, Any], code_token: str, name_token: str) -> bool:
    """
    Strict segment matcher (fixes the original 'AT' matching 'KARJAT' bug):
    - Exact station code match (e.g. 'ST' == 'ST', 'CSMT' == 'CSMT')
    - Clean station name match (exact or prefix / word boundary substring for len >= 3)
    """
    s_code = (stop.get('code') or '').strip().upper()
    s_full = (stop.get('station') or '').strip().upper()
    s_name = s_full.split('(')[0].strip()

    if code_token and s_code == code_token:
        return True
    if name_token and len(name_token) >= 3:
        if s_name == name_token:
            return True
        if s_name.startswith(name_token) or name_token in s_name.split():
            return True
        # Allow multi-word partial search like 'MUMBAI CSMT' or 'KSR BENGALURU'
        if ' ' in name_token and name_token in s_name:
            return True
    return False


def match_segment_stops(
    stops: list[dict[str, Any]],
    src_code: str,
    src_name: str,
    dst_code: str,
    dst_name: str,
) -> tuple[dict[str, Any] | None, dict[str, Any] | None]:
    src_idx = None
    dst_idx = None
    for idx, stop in enumerate(stops):
        if src_idx is None:
            if _stop_matches(stop, src_code, src_name):
                src_idx = idx
        else:
            if _stop_matches(stop, dst_code, dst_name):
                dst_idx = idx
                break
    if src_idx is not None and dst_idx is not None and dst_idx > src_idx:
        return stops[src_idx], stops[dst_idx]
    return None, None


def classify_spare(spare_minutes: int) -> str:
    if spare_minutes >= 60:
        return 'Safe'
    if spare_minutes >= 30:
        return 'Tight'
    if spare_minutes >= 0:
        return 'Risky'
    return 'Missed Deadline'


def _compute_segment_times(
    train: dict[str, Any],
    board_stop: dict[str, Any],
    alight_stop: dict[str, Any],
    reference_date: date,
    deadline_mode: bool = True,
) -> tuple[datetime, datetime, int, str, str, bool]:
    dep_str = board_stop['dep'] if board_stop['dep'] != 'Starts' else train['dep_time']
    arr_str = alight_stop['arr'] if alight_stop['arr'] != 'Ends' else train['arr_time']
    dep_h, dep_m = map(int, dep_str.split(':'))
    arr_h, arr_m = map(int, arr_str.split(':'))
    is_overnight = (arr_h, arr_m) < (dep_h, dep_m)

    if deadline_mode:
        # Target arrival is on reference_date (the deadline date).
        # Overnight trains depart on reference_date - 1 day.
        if is_overnight:
            arr_dt = datetime.combine(reference_date, time(arr_h, arr_m))
            dep_dt = datetime.combine(reference_date - timedelta(days=1), time(dep_h, dep_m))
        else:
            dep_dt = datetime.combine(reference_date, time(dep_h, dep_m))
            arr_dt = datetime.combine(reference_date, time(arr_h, arr_m))
    else:
        # Forward search: departure is on reference_date.
        dep_dt = datetime.combine(reference_date, time(dep_h, dep_m))
        if is_overnight:
            arr_dt = datetime.combine(reference_date + timedelta(days=1), time(arr_h, arr_m))
        else:
            arr_dt = datetime.combine(reference_date, time(arr_h, arr_m))

    ride_minutes = int((arr_dt - dep_dt).total_seconds() // 60)
    return dep_dt, arr_dt, ride_minutes, dep_str, arr_str, is_overnight


def _train_runs_on_date(train: dict[str, Any], origin_dep_date: date) -> bool:
    operating_days = {d.strip() for d in train['days'].split(',') if d.strip()}
    return DAY_MAP[origin_dep_date.weekday()] in operating_days


def _origin_departure_date(board_stop: dict[str, Any], board_dep_date: date) -> date:
    """Resolve the train's origin departure date when boarding at a Day 2+ intermediate stop."""
    try:
        stop_day = max(1, int(board_stop.get('day', 1)))
    except (ValueError, TypeError):
        stop_day = 1
    return board_dep_date - timedelta(days=stop_day - 1)


def run_deadline_search(
    trains: list[dict[str, Any]],
    source_raw: str,
    dest_raw: str,
    j_date: date,
    d_time: time,
    venue_mins: int,
    persona_key: str = 'standard',
    venue_name: str = '',
) -> dict[str, Any]:
    persona = PERSONA_BUFFERS.get(persona_key.lower(), PERSONA_BUFFERS['standard'])
    total_transit_mins = venue_mins + persona['extra_mins']
    src_code, src_name = extract_query_token(source_raw)
    dst_code, dst_name = extract_query_token(dest_raw)
    deadline_dt = datetime.combine(j_date, d_time)
    deadline_str = d_time.strftime('%H:%M')

    qualifying = []
    rejected = []
    skipped_day = []

    for t in trains:
        stops = t['stops']
        board_stop, alight_stop = match_segment_stops(stops, src_code, src_name, dst_code, dst_name)
        if not board_stop or not alight_stop:
            continue

        dep_dt, arr_dt, ride_minutes, dep_str, arr_str, is_overnight = _compute_segment_times(
            t, board_stop, alight_stop, j_date, deadline_mode=True
        )
        # Check operating day on the train's ACTUAL origin departure date (handles Day 2+ intermediate boarding!)
        origin_date = _origin_departure_date(board_stop, dep_dt.date())
        if not _train_runs_on_date(t, origin_date):
            skipped_day.append(t['train_number'])
            continue

        venue_arr_dt = arr_dt + timedelta(minutes=total_transit_mins)
        spare_minutes = int((deadline_dt - venue_arr_dt).total_seconds() // 60)
        risk_tag = classify_spare(spare_minutes)

        board_idx = stops.index(board_stop)
        alight_idx = stops.index(alight_stop)
        segment_stops = stops[board_idx:alight_idx + 1]
        intermediate_stops_count = max(0, len(segment_stops) - 2)

        item = {
            'train_number': t['train_number'],
            'train_name': t['train_name'],
            'train_type': t.get('train_type', 'Express'),
            'source': board_stop['station'],
            'destination': alight_stop['station'],
            'dep_date': dep_dt.date().isoformat(),
            'arr_date': arr_dt.date().isoformat(),
            'dep_time': dep_str,
            'arr_time': arr_str,
            'is_overnight': is_overnight,
            'ride_minutes': ride_minutes,
            'intermediate_stops_count': intermediate_stops_count,
            'distance_km': t.get('distance_km', 0),
            'venue_name': venue_name,
            'venue_arrival_time': venue_arr_dt.strftime('%H:%M'),
            'venue_arrival_date': venue_arr_dt.date().isoformat(),
            'venue_travel_minutes': venue_mins,
            'persona_extra_minutes': persona['extra_mins'],
            'total_transit_minutes': total_transit_mins,
            'spare_minutes': spare_minutes,
            'max_tolerable_delay_mins': max(0, spare_minutes),
            'resilience_grade': (
                'High' if spare_minutes >= 60 else ('Moderate' if spare_minutes >= 30 else ('Low' if spare_minutes >= 0 else 'None'))
            ),
            'risk_tag': risk_tag,
            'days': t['days'],
            'classes': t['classes'],
            'stops': stops,
            'data_status': DataTrustLevel.SCHEDULED.value,
            'timing_note': 'Scheduled arrival & estimated venue arrival (not live GPS)',
            'irctc_url': 'https://www.irctc.co.in/nget/train-search',
        }

        if spare_minutes >= 0:
            qualifying.append(item)
        else:
            rejected.append(item)

    qualifying.sort(key=lambda x: x['spare_minutes'], reverse=True)
    rejected.sort(key=lambda x: x['spare_minutes'], reverse=True)
    weekday_short = DAY_MAP[j_date.weekday()]

    return {
        'mode': 'timetable',
        'data_status': DataTrustLevel.SCHEDULED.value,
        'source': source_raw,
        'destination': dest_raw,
        'journey_date': j_date.isoformat(),
        'weekday': weekday_short,
        'deadline': deadline_str,
        'venue_name': venue_name,
        'persona': persona,
        'venue_travel_minutes': venue_mins,
        'total_transit_minutes': total_transit_mins,
        'trains': qualifying,
        'rejected_trains': rejected[:6],
        'rejected_count': len(rejected),
        'skipped_day_count': len(skipped_day),
        'message': f'Found {len(qualifying)} scheduled train(s) reaching before {deadline_str} on {weekday_short}.',
    }


def _departure_window(dep_hhmm: str) -> str:
    h = int(dep_hhmm.split(':')[0])
    if 0 <= h < 6:
        return 'early_morning'
    if 6 <= h < 12:
        return 'morning'
    if 12 <= h < 18:
        return 'afternoon'
    return 'evening'


def run_smart_search(
    trains: list[dict[str, Any]],
    source_raw: str,
    dest_raw: str,
    j_date: date,
    travel_class: str = '',
    train_type: str = '',
    dep_window: str = '',
    max_stops: int | None = None,
    sort_by: str = 'departure',
) -> dict[str, Any]:
    src_code, src_name = extract_query_token(source_raw)
    dst_code, dst_name = extract_query_token(dest_raw)
    results = []
    skipped_day = 0

    for t in trains:
        stops = t['stops']
        board_stop, alight_stop = match_segment_stops(stops, src_code, src_name, dst_code, dst_name)
        if not board_stop or not alight_stop:
            continue
        dep_dt, arr_dt, ride_minutes, dep_str, arr_str, is_overnight = _compute_segment_times(
            t, board_stop, alight_stop, j_date, deadline_mode=False
        )
        origin_date = _origin_departure_date(board_stop, dep_dt.date())
        if not _train_runs_on_date(t, origin_date):
            skipped_day += 1
            continue

        if travel_class and travel_class.upper() not in [c.upper() for c in t['classes']]:
            continue
        if train_type and train_type.lower() not in t.get('train_type', '').lower():
            continue
        window = _departure_window(dep_str)
        if dep_window and dep_window.lower() != window:
            continue

        board_idx = stops.index(board_stop)
        alight_idx = stops.index(alight_stop)
        intermediate_stops_count = max(0, (alight_idx - board_idx) - 1)
        if max_stops is not None and intermediate_stops_count > max_stops:
            continue

        results.append({
            'train_number': t['train_number'],
            'train_name': t['train_name'],
            'train_type': t.get('train_type', 'Express'),
            'source': board_stop['station'],
            'destination': alight_stop['station'],
            'dep_date': dep_dt.date().isoformat(),
            'arr_date': arr_dt.date().isoformat(),
            'dep_time': dep_str,
            'arr_time': arr_str,
            'departure_window': window,
            'is_overnight': is_overnight,
            'ride_minutes': ride_minutes,
            'intermediate_stops_count': intermediate_stops_count,
            'distance_km': t.get('distance_km', 0),
            'days': t['days'],
            'classes': t['classes'],
            'stops': stops,
            'data_status': DataTrustLevel.SCHEDULED.value,
            'fare_status': 'unavailable',
            'irctc_url': 'https://www.irctc.co.in/nget/train-search',
        })

    sort_key_map = {
        'departure': lambda x: x['dep_time'],
        'arrival': lambda x: (x['arr_date'], x['arr_time']),
        'duration': lambda x: x['ride_minutes'],
        'stops': lambda x: x['intermediate_stops_count'],
    }
    results.sort(key=sort_key_map.get(sort_by, sort_key_map['departure']))
    weekday_short = DAY_MAP[j_date.weekday()]

    return {
        'mode': 'timetable',
        'data_status': DataTrustLevel.SCHEDULED.value,
        'source': source_raw,
        'destination': dest_raw,
        'journey_date': j_date.isoformat(),
        'weekday': weekday_short,
        'sort_by': sort_by,
        'trains': results,
        'skipped_day_count': skipped_day,
        'message': f'Found {len(results)} scheduled train(s) on {weekday_short}. Fares and seat availability require an authorized IRCTC/partner API.',
    }


def analyze_delay_matrix(
    trains: list[dict[str, Any]],
    source_raw: str,
    dest_raw: str,
    j_date: date,
    d_time: time,
    venue_mins: int,
    persona_key: str = 'standard',
) -> dict[str, Any]:
    """Scenario-based delay stress matrix (clearly labelled SIMULATED, not historical prediction)."""
    base = run_deadline_search(trains, source_raw, dest_raw, j_date, d_time, venue_mins, persona_key)
    scenarios = [0, 15, 30, 45, 60, 90, 120]
    matrix = []
    for t in base['trains']:
        outcomes = []
        for delay in scenarios:
            rem = t['spare_minutes'] - delay
            outcomes.append({
                'delay_mins': delay,
                'remaining_mins': rem,
                'risk_tag': classify_spare(rem),
            })
        matrix.append({
            'train_number': t['train_number'],
            'train_name': t['train_name'],
            'dep_time': t['dep_time'],
            'arr_time': t['arr_time'],
            'base_spare_minutes': t['spare_minutes'],
            'max_tolerable_delay_mins': t['max_tolerable_delay_mins'],
            'resilience_grade': t['resilience_grade'],
            'outcomes': outcomes,
        })
    return {
        'mode': 'simulated',
        'data_status': DataTrustLevel.SIMULATED.value,
        'source': source_raw,
        'destination': dest_raw,
        'deadline': base['deadline'],
        'total_transit_minutes': base['total_transit_minutes'],
        'scenarios': scenarios,
        'trains': matrix,
        'note': 'Transparent scenario-based simulation only. Historical delay prediction requires verified historical NTES records.',
    }
