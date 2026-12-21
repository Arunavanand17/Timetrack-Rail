import os
import secrets
from dotenv import load_dotenv

load_dotenv()


def _resolve_secret_key() -> tuple[str, bool]:
    """Use SECRET_KEY from environment, or generate an ephemeral CSPRNG key."""
    env_key = os.getenv('SECRET_KEY', '').strip()
    if env_key and env_key != 'replace-with-your-own-random-secret':
        return env_key, False
    return secrets.token_hex(32), True


class Config:
    APP_NAME = 'TimeTrack Rail'
    TAGLINE = 'One Platform. Every Railway Journey.'
    VERSION = '2.0.0'

    SECRET_KEY, USING_EPHEMERAL_SECRET = _resolve_secret_key()
    DATABASE_PATH = os.getenv(
        'DATABASE_PATH',
        '/tmp/timetrack_rail.db' if os.getenv('VERCEL') else 'timetrack_rail.db'
    )

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = 'Lax'
    SESSION_COOKIE_SECURE = os.getenv('COOKIE_SECURE', '0').strip() in ('1', 'true', 'yes', 'on')
    PERMANENT_SESSION_LIFETIME = 60 * 60 * 24 * 7  # 7 days

    ALLOWED_ORIGINS = [
        o.strip() for o in os.getenv('ALLOWED_ORIGINS', '').split(',') if o.strip()
    ]

    GEMINI_API_KEY = os.getenv('GEMINI_API_KEY', '').strip()
    GEMINI_MODEL = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash').strip() or 'gemini-2.5-flash'

    # Optional Adaption Labs seam (never enabled or called unless explicitly configured)
    ADAPTION_API_KEY = os.getenv('ADAPTION_API_KEY', '').strip()
    ADAPTION_MODEL = os.getenv('ADAPTION_MODEL', '').strip()

    # Optional external authorized railway data provider seam
    RAILWAY_PROVIDER = os.getenv('RAILWAY_PROVIDER', 'local').strip().lower() or 'local'
    RAILWAY_API_KEY = os.getenv('RAILWAY_API_KEY', '').strip()
    RAILWAY_API_BASE_URL = os.getenv('RAILWAY_API_BASE_URL', '').strip()

    RATE_LIMIT_ENABLED = os.getenv('RATE_LIMIT_ENABLED', '1').strip() not in ('0', 'false', 'no')
    RATE_LIMIT_BACKEND = os.getenv('RATE_LIMIT_BACKEND', 'memory').strip().lower() or 'memory'
    REDIS_URL = os.getenv('REDIS_URL', '').strip()
    try:
        TRUST_PROXY_HOPS = max(0, int(os.getenv('TRUST_PROXY_HOPS', '0').strip() or '0'))
    except ValueError:
        TRUST_PROXY_HOPS = 0
    DATABASE_URL = os.getenv('DATABASE_URL', '').strip()  # Future PostgreSQL connection URL
    MAX_CONTENT_LENGTH = 512 * 1024  # 512 KB request payload cap
