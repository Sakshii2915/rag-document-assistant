import hmac
import threading
import time
from collections import defaultdict, deque
from typing import Deque, Dict
from fastapi import Header, HTTPException, Request, status
from backend.app.core.config import settings

_rate_lock = threading.Lock()
_request_buckets: Dict[str, Deque[float]] = defaultdict(deque)
_daily_bucket: Deque[float] = deque()


def reset_rate_limits() -> None:
    with _rate_lock:
        _request_buckets.clear()
        _daily_bucket.clear()


def require_writable_mode() -> None:
    if settings.READ_ONLY_DEMO_MODE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This public demo is read-only. Upload and delete actions are disabled.",
        )


def require_api_auth(
    authorization: str | None = Header(default=None),
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> None:
    expected = (settings.API_AUTH_TOKEN or "").strip()
    if not expected:
        return

    provided = ""
    if x_api_key:
        provided = x_api_key.strip()
    elif authorization and authorization.lower().startswith("bearer "):
        provided = authorization[7:].strip()

    if not provided or not hmac.compare_digest(provided, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API credentials.",
        )


def enforce_rate_limit(request: Request) -> None:
    limit = settings.RATE_LIMIT_PER_MINUTE
    if limit <= 0:
        return

    client_ip = (
        request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or (request.client.host if request.client else "unknown")
    )
    now = time.monotonic()
    window_start = now - 60.0

    with _rate_lock:
        bucket = _request_buckets[client_ip]
        while bucket and bucket[0] < window_start:
            bucket.popleft()
        if len(bucket) >= limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Rate limit exceeded. Please retry shortly.",
            )
        bucket.append(now)


def enforce_daily_budget() -> None:
    daily_limit = settings.DAILY_CHAT_LIMIT
    if daily_limit <= 0:
        return

    now = time.monotonic()
    window_start = now - 86400.0
    with _rate_lock:
        while _daily_bucket and _daily_bucket[0] < window_start:
            _daily_bucket.popleft()
        if len(_daily_bucket) >= daily_limit:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily public demo Q&A budget reached. Please try again tomorrow.",
            )
        _daily_bucket.append(now)
