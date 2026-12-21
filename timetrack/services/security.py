import logging
import re
import time
from collections import defaultdict, deque
from functools import wraps
from flask import current_app, jsonify, request, session

logger = logging.getLogger(__name__)


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify(error='Please sign in to continue.'), 401
        return func(*args, **kwargs)
    return wrapper


# Configurable sliding-window rate limiter.
# Default backend: bounded in-memory deque map (zero external cost, ideal for local dev / single-worker beta).
# Optional backend: Redis (set RATE_LIMIT_BACKEND=redis and REDIS_URL=redis://..., with safe memory fallback).
_REQUEST_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_MAX_BUCKETS = 10000
_LAST_SWEEP = 0.0
_REDIS_CLIENT = None
_REDIS_INIT_ATTEMPTED = False


def _get_client_ip() -> str:
    """Resolve client IP safely without trusting spoofable leftmost X-Forwarded-For headers."""
    hops = int(current_app.config.get('TRUST_PROXY_HOPS', 0) or 0)
    if hops > 0:
        xff = request.headers.get('X-Forwarded-For', '')
        if xff:
            parts = [p.strip() for p in xff.split(',') if p.strip()]
            if parts:
                idx = max(0, len(parts) - hops)
                return parts[idx]
    return request.remote_addr or 'local'


def _get_redis_client():
    global _REDIS_CLIENT, _REDIS_INIT_ATTEMPTED
    backend = current_app.config.get('RATE_LIMIT_BACKEND', 'memory')
    redis_url = current_app.config.get('REDIS_URL', '')
    if backend != 'redis' or not redis_url:
        return None
    if _REDIS_INIT_ATTEMPTED:
        return _REDIS_CLIENT
    _REDIS_INIT_ATTEMPTED = True
    try:
        import redis  # optional dependency
        client = redis.from_url(redis_url, socket_connect_timeout=2, socket_timeout=2)
        client.ping()
        _REDIS_CLIENT = client
        logger.info('Rate limiter connected to Redis backend.')
    except Exception as exc:
        logger.warning('Redis rate limiter unavailable (%s); falling back to in-memory limiter.', exc)
        _REDIS_CLIENT = None
    return _REDIS_CLIENT


def _evict_stale_buckets(now: float, max_age: float = 600.0):
    global _LAST_SWEEP
    if now - _LAST_SWEEP < 60.0 and len(_REQUEST_BUCKETS) < _MAX_BUCKETS:
        return
    _LAST_SWEEP = now
    cutoff = now - max_age
    stale_keys = [k for k, q in _REQUEST_BUCKETS.items() if not q or q[-1] < cutoff]
    for k in stale_keys:
        _REQUEST_BUCKETS.pop(k, None)
    if len(_REQUEST_BUCKETS) >= _MAX_BUCKETS:
        # Hard cap protection against memory exhaustion under IP churn
        for k in list(_REQUEST_BUCKETS.keys())[: len(_REQUEST_BUCKETS) // 4]:
            _REQUEST_BUCKETS.pop(k, None)


def _check_memory_limit(key: tuple[str, str], max_requests: int, window_seconds: int) -> tuple[bool, int]:
    now = time.monotonic()
    _evict_stale_buckets(now)
    q = _REQUEST_BUCKETS[key]
    cutoff = now - window_seconds
    while q and q[0] < cutoff:
        q.popleft()
    if len(q) >= max_requests:
        retry_after = max(1, int(window_seconds - (now - q[0])))
        return False, retry_after
    q.append(now)
    return True, 0


def _check_redis_limit(client, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
    now_ms = int(time.time() * 1000)
    window_ms = window_seconds * 1000
    pipe = client.pipeline()
    pipe.zremrangebyscore(key, 0, now_ms - window_ms)
    pipe.zcard(key)
    pipe.zadd(key, {f'{now_ms}-{id(pipe)}': now_ms})
    pipe.expire(key, window_seconds + 5)
    _, current_count, _, _ = pipe.execute()
    if current_count >= max_requests:
        return False, window_seconds
    return True, 0


def rate_limit(bucket_name: str, max_requests: int = 20, window_seconds: int = 60):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_app.config.get('RATE_LIMIT_ENABLED', True):
                return func(*args, **kwargs)
            client_ip = _get_client_ip()
            redis_client = _get_redis_client()
            if redis_client is not None:
                try:
                    allowed, retry_after = _check_redis_limit(
                        redis_client, f'ttr:rl:{bucket_name}:{client_ip}', max_requests, window_seconds
                    )
                except Exception:
                    allowed, retry_after = _check_memory_limit((bucket_name, client_ip), max_requests, window_seconds)
            else:
                allowed, retry_after = _check_memory_limit((bucket_name, client_ip), max_requests, window_seconds)
            if not allowed:
                resp = jsonify(error='Too many requests. Please wait a moment and try again.')
                resp.status_code = 429
                resp.headers['Retry-After'] = str(retry_after)
                return resp
            return func(*args, **kwargs)
        return wrapper
    return decorator


def reset_rate_limits():
    global _REDIS_CLIENT, _REDIS_INIT_ATTEMPTED
    _REQUEST_BUCKETS.clear()
    _REDIS_CLIENT = None
    _REDIS_INIT_ATTEMPTED = False


def get_rate_limiter_status(config: dict) -> dict:
    backend = config.get('RATE_LIMIT_BACKEND', 'memory')
    has_redis_url = bool(config.get('REDIS_URL'))
    return {
        'enabled': bool(config.get('RATE_LIMIT_ENABLED', True)),
        'configured_backend': backend,
        'redis_url_configured': has_redis_url,
        'active_backend': 'redis' if (backend == 'redis' and has_redis_url and _REDIS_CLIENT is not None) else 'memory',
        'trust_proxy_hops': int(config.get('TRUST_PROXY_HOPS', 0) or 0),
    }


_EMAIL_RE = re.compile(r'[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}')
_PNR_OR_PHONE_RE = re.compile(r'\b\d{10}\b')
# Matches spaced/hyphenated 10-digit PNRs or phones like 123-4567890, 9876 543 210, 987-654-3210, +91 98765 43210
# while avoiding ISO dates (2026-12-22) or 5-digit train numbers (11010).
_SEPARATED_10DIGIT_RE = re.compile(
    r'(?:\+91[\s-]?)?(?<!\d)(?:\d{3}[\s-]\d{7}|\d{3}[\s-]\d{3}[\s-]\d{4}|\d{4}[\s-]\d{3}[\s-]\d{3}|\d{5}[\s-]\d{5})(?!\d)'
)
_ISO_DATE_RE = re.compile(r'\b\d{4}-\d{2}-\d{2}\b')


def detect_sensitive_pii(text: str) -> list[str]:
    """Detect PNR numbers, phone numbers (plain, spaced, or dashed), and email addresses."""
    reasons = []
    scrubbed = _ISO_DATE_RE.sub('', text)
    if _EMAIL_RE.search(scrubbed):
        reasons.append('email address')
    if _PNR_OR_PHONE_RE.search(scrubbed) or _SEPARATED_10DIGIT_RE.search(scrubbed):
        reasons.append('10-digit PNR or phone number')
    return reasons
