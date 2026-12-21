from timetrack.providers.base import DataTrustLevel
from timetrack.providers.local_provider import (
    LocalPNRProvider,
    LocalRailwayDataProvider,
    LocalStationDataProvider,
    LocalTrainStatusProvider,
)


def get_railway_provider():
    return LocalRailwayDataProvider()


def get_status_provider():
    return LocalTrainStatusProvider()


def get_pnr_provider():
    return LocalPNRProvider()


def get_station_provider():
    return LocalStationDataProvider()


def get_provider_status_summary(config: dict) -> dict:
    has_ext = bool(config.get('RAILWAY_API_KEY') and config.get('RAILWAY_API_BASE_URL'))
    return {
        'schedule_provider': {
            'name': 'Local Scheduled Timetable Catalog',
            'data_status': DataTrustLevel.SCHEDULED.value,
            'configured': True,
        },
        'live_status_provider': {
            'name': 'Authorized External NTES Partner' if has_ext else 'Not Configured (Demo/Scheduled Mode)',
            'data_status': DataTrustLevel.PROVIDER_REPORTED.value if has_ext else DataTrustLevel.UNAVAILABLE.value,
            'configured': has_ext,
        },
        'pnr_provider': {
            'name': 'Authorized External PNR Partner' if has_ext else 'Not Configured (Demo Preview Only)',
            'data_status': DataTrustLevel.PROVIDER_REPORTED.value if has_ext else DataTrustLevel.SIMULATED.value,
            'configured': has_ext,
        },
        'ai_provider': {
            'name': f"Google Gemini ({config.get('GEMINI_MODEL', 'gemini-2.5-flash')})" if config.get('GEMINI_API_KEY') else 'Deterministic Offline Fallback',
            'configured': bool(config.get('GEMINI_API_KEY')),
            'adaption_seam_available': bool(config.get('ADAPTION_API_KEY') and config.get('ADAPTION_MODEL')),
        },
    }
