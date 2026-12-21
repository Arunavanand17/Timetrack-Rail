import logging
import math
import re
import threading
import time
import uuid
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


# Configurable atomic sliding-window rate limiter.
# - Default backend: thread-safe bounded in-memory deque map (free, single-process dev/beta).
# - Optional backend: atomic Redis Lua sliding window (multi-worker production when REDIS_URL is set).
_MEM_LOCK = threading.Lock()
_REQUEST_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)
_MAX_BUCKETS = 10000
_LAST_SWEEP = 0.0

_REDIS_LOCK = threading.Lock()
_REDIS_CLIENT = None
_REDIS_SCRIPT = None
_REDIS_LAST_FAILURE = 0.0
_REDIS_RETRY_COOLDOWN = 30.0  # seconds before retrying Redis after a connection failure

# Atomic sliding-window rate-limit Lua script:
# KEYS[1] = sorted-set key
# ARGV[1] = now_ms, ARGV[2] = window_ms, ARGV[3] = max_requests, ARGV[4] = unique member id
# Returns {allowed (1/0), retry_after_seconds}
ATOMIC_RATE_LIMIT_LUA = """
local key = KEYS[1]
local now_ms = tonumber(ARGV[1])
local window_ms = tonumber(ARGV[2])
local max_req = tonumber(ARGV[3])
local member = ARGV[4]

redis.call('ZREMRANGEBYSCORE', key, '-inf', now_ms - window_ms)
local count = redis.call('ZCARD', key)

if count >= max_req then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry_ms = window_ms
    if #oldest >= 2 then
        local oldest_ts = tonumber(oldest[2])
        retry_ms = math.max(1000, window_ms - (now_ms - oldest_ts))
    end
    return {0, math.ceil(retry_ms / 1000)}
end

redis.call('ZADD', key, now_ms, member)
redis.call('PEXPIRE', key, window_ms + 5000)
return {1, 0}
"""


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


def _get_redis_script():
    """Thread-safe lazy Redis connection with retry cooldown and graceful fallback."""
    global _REDIS_CLIENT, _REDIS_SCRIPT, _REDIS_LAST_FAILURE
    backend = current_app.config.get('RATE_LIMIT_BACKEND', 'memory')
    redis_url = current_app.config.get('REDIS_URL', '')
    if backend != 'redis' or not redis_url:
        return None
    if _REDIS_SCRIPT is not None:
        return _REDIS_SCRIPT
    now = time.monotonic()
    if _REDIS_LAST_FAILURE and (now - _REDIS_LAST_FAILURE) < _REDIS_RETRY_COOLDOWN:
        return None
    with _REDIS_LOCK:
        if _REDIS_SCRIPT is not None:
            return _REDIS_SCRIPT
        now = time.monotonic()
        if _REDIS_LAST_FAILURE and (now - _REDIS_LAST_FAILURE) < _REDIS_RETRY_COOLDOWN:
            return None
        try:
            import redis  # optional dependency
            client = redis.from_url(
                redis_url,
                socket_connect_timeout=2,
                socket_timeout=2,
                health_check_interval=30,
            )
            client.ping()
            _REDIS_CLIENT = client
            _REDIS_SCRIPT = client.register_script(ATOMIC_RATE_LIMIT_LUA)
            _REDIS_LAST_FAILURE = 0.0
            logger.info('Atomic Redis Lua rate limiter initialized.')
        except Exception as exc:
            _REDIS_CLIENT = None
            _REDIS_SCRIPT = None
            _REDIS_LAST_FAILURE = time.monotonic()
            logger.warning('Redis rate limiter unavailable (%s); falling back to in-memory limiter.', exc)
    return _REDIS_SCRIPT


def _evict_stale_buckets_unlocked(now: float, max_age: float = 600.0):
    global _LAST_SWEEP
    if now - _LAST_SWEEP < 60.0 and len(_REQUEST_BUCKETS) < _MAX_BUCKETS:
        return
    _LAST_SWEEP = now
    cutoff = now - max_age
    stale_keys = [k for k, q in _REQUEST_BUCKETS.items() if not q or q[-1] < cutoff]
    for k in stale_keys:
        _REQUEST_BUCKETS.pop(k, None)
    if len(_REQUEST_BUCKETS) >= _MAX_BUCKETS:
        for k in list(_REQUEST_BUCKETS.keys())[: len(_REQUEST_BUCKETS) // 4]:
            _REQUEST_BUCKETS.pop(k, None)


def _check_memory_limit(key: tuple[str, str], max_requests: int, window_seconds: int) -> tuple[bool, int]:
    now = time.monotonic()
    with _MEM_LOCK:
        _evict_stale_buckets_unlocked(now)
        q = _REQUEST_BUCKETS[key]
        cutoff = now - window_seconds
        while q and q[0] < cutoff:
            q.popleft()
        if len(q) >= max_requests:
            retry_after = max(1, math.ceil(window_seconds - (now - q[0])))
            return False, retry_after
        q.append(now)
        return True, 0


def _check_redis_limit(script, key: str, max_requests: int, window_seconds: int) -> tuple[bool, int]:
    now_ms = int(time.time() * 1000)
    window_ms = window_seconds * 1000
    member = f'{now_ms}-{uuid.uuid4().hex}'
    result = script(keys=[key], args=[now_ms, window_ms, max_requests, member])
    allowed = int(result[0]) == 1
    retry_after = max(0, int(result[1])) if not allowed else 0
    return allowed, retry_after


def rate_limit(bucket_name: str, max_requests: int = 20, window_seconds: int = 60):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_app.config.get('RATE_LIMIT_ENABLED', True):
                return func(*args, **kwargs)
            client_ip = _get_client_ip()
            script = _get_redis_script()
            if script is not None:
                try:
                    allowed, retry_after = _check_redis_limit(
                        script, f'ttr:rl:{bucket_name}:{client_ip}', max_requests, window_seconds
                    )
                except Exception as exc:
                    global _REDIS_SCRIPT, _REDIS_CLIENT, _REDIS_LAST_FAILURE
                    logger.warning('Redis rate-limit check failed (%s); falling back to memory.', exc)
                    with _REDIS_LOCK:
                        _REDIS_CLIENT = None
                        _REDIS_SCRIPT = None
                        _REDIS_LAST_FAILURE = time.monotonic()
                    allowed, retry_after = _check_memory_limit((bucket_name, client_ip), max_requests, window_seconds)
            else:
                allowed, retry_after = _check_memory_limit((bucket_name, client_ip), max_requests, window_seconds)
            if not allowed:
                resp = jsonify(error='Too many requests. Please wait a moment and try again.')
                resp.status_code = 429
                resp.headers['Retry-After'] = str(max(1, retry_after))
                return resp
            return func(*args, **kwargs)
        return wrapper
    return decorator


def reset_rate_limits():
    global _REDIS_CLIENT, _REDIS_SCRIPT, _REDIS_LAST_FAILURE, _LAST_SWEEP
    with _MEM_LOCK:
        _REQUEST_BUCKETS.clear()
        _LAST_SWEEP = 0.0
    with _REDIS_LOCK:
        _REDIS_CLIENT = None
        _REDIS_SCRIPT = None
        _REDIS_LAST_FAILURE = 0.0


def get_rate_limiter_status(config: dict) -> dict:
    backend = config.get('RATE_LIMIT_BACKEND', 'memory')
    has_redis_url = bool(config.get('REDIS_URL'))
    return {
        'enabled': bool(config.get('RATE_LIMIT_ENABLED', True)),
        'configured_backend': backend,
        'redis_url_configured': has_redis_url,
        'active_backend': 'redis' if (backend == 'redis' and has_redis_url and _REDIS_SCRIPT is not None) else 'memory',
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
