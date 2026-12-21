import json
from typing import Any
from timetrack.db import get_db
from timetrack.providers.base import (
    DataTrustLevel,
    PNRProvider,
    RailwayDataProvider,
    StationDataProvider,
    TrainStatusProvider,
)


def _row_to_train(row) -> dict[str, Any]:
    return {
        'train_number': row['train_number'],
        'train_name': row['train_name'],
        'train_type': row['train_type'],
        'source_code': row['source_code'],
        'source_name': row['source_name'],
        'dest_code': row['dest_code'],
        'dest_name': row['dest_name'],
        'dep_time': row['dep_time'],
        'arr_time': row['arr_time'],
        'days': row['days'],
        'distance_km': row['distance_km'],
        'classes': json.loads(row['classes_json']),
        'stops': json.loads(row['stops_json']),
        'data_status': DataTrustLevel.SCHEDULED.value,
    }


def _row_to_station(row) -> dict[str, Any]:
    return {
        'code': row['code'],
        'name': row['name'],
        'display': f"{row['name']} ({row['code']})",
        'city': row['city'],
        'state': row['state'],
        'zone': row['zone'],
        'platforms': row['platforms'],
        'facilities': json.loads(row['facilities_json']),
        'transport': json.loads(row['transport_json']),
        'accessibility': json.loads(row['accessibility_json']),
        'contacts': json.loads(row['contacts_json']),
        'data_status': row['data_status'],
        'notes': row['notes'],
    }


# Clearly labelled demonstration PNR records for UI walkthrough ONLY.
DEMO_PNR_SAMPLES = {
    '1234567890': {
        'train_number': '12124',
        'train_name': 'Deccan Queen SF Express',
        'source': 'Pune Jn (PUNE)',
        'destination': 'Mumbai CSMT (CSMT)',
        'journey_date': 'Sample Demo Date',
        'dep_time': '07:15',
        'arr_time': '10:25',
        'travel_class': 'CC',
        'chart_status': 'Demo Preview — Not Live Chart',
        'passengers': [
            {'label': 'Passenger 1', 'booking_status': 'DEMO / CNF / C4 / 21', 'current_status': 'DEMO CONFIRMED (Sample)'}
        ],
    },
    '9876543210': {
        'train_number': '12951',
        'train_name': 'Mumbai - New Delhi Tejas Rajdhani',
        'source': 'Kota Jn (KOTA)',
        'destination': 'New Delhi (NDLS)',
        'journey_date': 'Sample Demo Date',
        'dep_time': '03:20',
        'arr_time': '08:32',
        'travel_class': '3A',
        'chart_status': 'Demo Preview — Not Live Chart',
        'passengers': [
            {'label': 'Passenger 1', 'booking_status': 'DEMO / RAC 12', 'current_status': 'DEMO / RAC 12 (Sample)'}
        ],
    },
}


class LocalRailwayDataProvider(RailwayDataProvider):
    def list_trains(self) -> list[dict[str, Any]]:
        with get_db() as db:
            rows = db.execute('SELECT * FROM trains ORDER BY train_number ASC').fetchall()
        return [_row_to_train(r) for r in rows]

    def get_train(self, train_number: str) -> dict[str, Any] | None:
        with get_db() as db:
            row = db.execute('SELECT * FROM trains WHERE train_number=?', (train_number.strip(),)).fetchone()
        return _row_to_train(row) if row else None


class LocalTrainStatusProvider(TrainStatusProvider):
    """Returns scheduled timetable data transparently when no live NTES partner API is configured."""
    def get_live_status(self, train_number: str) -> dict[str, Any]:
        query = train_number.strip()
        with get_db() as db:
            row = db.execute('SELECT * FROM trains WHERE train_number=?', (query,)).fetchone()
            if not row and len(query) >= 2:
                like = f'%{query}%'
                row = db.execute(
                    'SELECT * FROM trains WHERE train_name LIKE ? ORDER BY train_number LIMIT 1',
                    (like,)
                ).fetchone()
        if not row:
            return {
                'mode': 'unavailable',
                'data_status': DataTrustLevel.UNAVAILABLE.value,
                'train_number': query,
                'message': 'Train not found in the local scheduled timetable. Live GPS tracking requires an authorized CRIS/NTES partner API.',
            }
        stops = json.loads(row['stops_json'])
        return {
            'mode': 'timetable',
            'data_status': DataTrustLevel.SCHEDULED.value,
            'is_live': False,
            'train_number': row['train_number'],
            'train_name': row['train_name'],
            'train_type': row['train_type'],
            'route': f"{row['source_name']} ({row['source_code']}) → {row['dest_name']} ({row['dest_code']})",
            'dep_time': row['dep_time'],
            'arr_time': row['arr_time'],
            'days': row['days'],
            'distance_km': row['distance_km'],
            'classes': json.loads(row['classes_json']),
            'stops': stops,
            'last_reported_station': None,
            'expected_next_station': None,
            'delay_minutes': None,
            'message': 'Showing scheduled timetable (DEMO MODE). Live train GPS position is unavailable until an authorized railway data provider is configured.',
        }


class LocalPNRProvider(PNRProvider):
    """Explicitly refuses to fabricate real-world PNR responses; offers labelled demo previews."""
    def get_pnr_status(self, pnr_number: str) -> dict[str, Any]:
        if pnr_number in DEMO_PNR_SAMPLES:
            sample = DEMO_PNR_SAMPLES[pnr_number]
            return {
                'mode': 'demo',
                'data_status': DataTrustLevel.SIMULATED.value,
                'is_live': False,
                'pnr_number': pnr_number,
                'sample': sample,
                'message': 'DEMO MODE: This is a clearly labelled sample PNR preview, not a real Indian Railways reservation.',
            }
        return {
            'mode': 'unavailable',
            'data_status': DataTrustLevel.UNAVAILABLE.value,
            'is_live': False,
            'pnr_number': pnr_number,
            'sample': None,
            'message': 'Real-time PNR enquiry requires an authorized railway API (CRIS/IRCTC partner). Try sample demo PNRs 1234567890 or 9876543210 to preview the interface.',
        }


class LocalStationDataProvider(StationDataProvider):
    def list_stations(self, query: str = '') -> list[dict[str, Any]]:
        q = query.strip()
        with get_db() as db:
            if not q:
                rows = db.execute('SELECT * FROM stations ORDER BY name ASC').fetchall()
            else:
                like = f'%{q}%'
                rows = db.execute(
                    '''SELECT * FROM stations
                       WHERE code LIKE ? OR name LIKE ? OR city LIKE ? OR state LIKE ?
                       ORDER BY CASE WHEN UPPER(code)=UPPER(?) THEN 0 ELSE 1 END, name ASC''',
                    (like, like, like, like, q)
                ).fetchall()
        return [_row_to_station(r) for r in rows]

    def get_station(self, code: str) -> dict[str, Any] | None:
        with get_db() as db:
            row = db.execute('SELECT * FROM stations WHERE UPPER(code)=UPPER(?)', (code.strip(),)).fetchone()
        return _row_to_station(row) if row else None
