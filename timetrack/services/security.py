import re
import time
from collections import defaultdict, deque
from functools import wraps
from flask import current_app, jsonify, request, session


def login_required(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify(error='Please sign in to continue.'), 401
        return func(*args, **kwargs)
    return wrapper


# Simple in-memory sliding-window rate limiter (suitable for single-process Flask/demo).
# For multi-worker production, swap with Redis-backed Flask-Limiter.
_REQUEST_BUCKETS: dict[tuple[str, str], deque[float]] = defaultdict(deque)


def rate_limit(bucket_name: str, max_requests: int = 20, window_seconds: int = 60):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_app.config.get('RATE_LIMIT_ENABLED', True):
                return func(*args, **kwargs)
            client_ip = request.headers.get('X-Forwarded-For', request.remote_addr or 'local').split(',')[0].strip()
            key = (bucket_name, client_ip)
            now = time.monotonic()
            q = _REQUEST_BUCKETS[key]
            cutoff = now - window_seconds
            while q and q[0] < cutoff:
                q.popleft()
            if len(q) >= max_requests:
                return jsonify(error='Too many requests. Please wait a moment and try again.'), 429
            q.append(now)
            return func(*args, **kwargs)
        return wrapper
    return decorator


def reset_rate_limits():
    _REQUEST_BUCKETS.clear()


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
