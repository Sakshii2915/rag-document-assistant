"""Visitor session signing with expiration, ownership resolution, and sliding-window rate limiting."""

import hashlib
import hmac
import secrets
import threading
import time
import uuid
from collections import defaultdict, deque
from typing import Deque, Dict, Optional, Tuple

from fastapi import Depends, HTTPException, Request, Response, status

from backend.app.core.config import settings

SESSION_COOKIE_NAME = "rag_session"
SESSION_HEADER_NAME = "X-Session-Token"
MIN_PRODUCTION_SECRET_LENGTH = 32

# Process-local fallback secret used ONLY in non-production environments.
_EPHEMERAL_DEV_SECRET = secrets.token_urlsafe(32)


def validate_production_session_secret() -> str:
    """Validate and return the session signing secret, failing loudly in production if weak/missing."""
    configured = (settings.SESSION_SECRET or "").strip()
    if settings.is_production:
        if len(configured) < MIN_PRODUCTION_SECRET_LENGTH:
            raise RuntimeError(
                f"SESSION_SECRET must be set to at least {MIN_PRODUCTION_SECRET_LENGTH} characters in production."
            )
        return configured
    return configured or _EPHEMERAL_DEV_SECRET


def _get_signing_secret() -> bytes:
    return validate_production_session_secret().encode("utf-8")


def sign_visitor_id(visitor_id: str, expires_at: Optional[int] = None) -> str:
    """Create an HMAC-SHA256 signed session token: '<visitor_id>.<exp>.<signature>'."""
    exp = int(expires_at if expires_at is not None else time.time() + settings.SESSION_TTL_SECONDS)
    payload = f"{visitor_id}.{exp}"
    sig = hmac.new(_get_signing_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def verify_session_token(token: str) -> Optional[str]:
    """Verify signed session token signature and server-side expiration, returning visitor_id or None."""
    if not token:
        return None
    parts = token.strip().split(".")
    if len(parts) != 3:
        return None
    visitor_id, exp_str, provided_sig = parts
    if not visitor_id or len(visitor_id) > 64:
        return None
    try:
        exp_ts = int(exp_str)
    except ValueError:
        return None

    payload = f"{visitor_id}.{exp_ts}"
    expected_sig = hmac.new(_get_signing_secret(), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(provided_sig, expected_sig):
        return None

    if int(time.time()) > exp_ts:
        return None

    return visitor_id


def issue_visitor_session(response: Response, visitor_id: Optional[str] = None) -> Tuple[str, str]:
    """Generate/sign a visitor ID and attach the HttpOnly session cookie."""
    vid = visitor_id or str(uuid.uuid4())
    token = sign_visitor_id(vid)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=token,
        httponly=True,
        samesite="none" if settings.is_production else "lax",
        secure=settings.is_production,
        max_age=settings.SESSION_TTL_SECONDS,
    )
    return vid, token


def get_current_visitor_id(request: Request, response: Response) -> str:
    """
    Resolve and validate the current visitor's ID from X-Session-Token header or signed cookie.
    Rejects tampered/expired tokens with 401; issues a fresh signed session if none was provided.
    """
    header_token = request.headers.get(SESSION_HEADER_NAME)
    if header_token is not None:
        visitor_id = verify_session_token(header_token)
        if not visitor_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session token.",
            )
        return visitor_id

    cookie_token = request.cookies.get(SESSION_COOKIE_NAME)
    if cookie_token is not None:
        visitor_id = verify_session_token(cookie_token)
        if not visitor_id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired session cookie.",
            )
        return visitor_id

    visitor_id, _ = issue_visitor_session(response)
    return visitor_id


class SlidingWindowRateLimiter:
    """Thread-safe in-memory sliding-window rate limiter for public demo endpoints."""

    def __init__(self):
        self._events: Dict[str, Deque[float]] = defaultdict(deque)
        self._lock = threading.Lock()

    def check_and_record(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, int]:
        """Return (allowed, retry_after_seconds)."""
        now = time.monotonic()
        cutoff = now - window_seconds
        with self._lock:
            q = self._events[key]
            while q and q[0] <= cutoff:
                q.popleft()
            if len(q) >= max_requests:
                retry_after = max(1, int(window_seconds - (now - q[0])) + 1)
                return False, retry_after
            q.append(now)
            return True, 0

    def reset(self):
        with self._lock:
            self._events.clear()


rate_limiter = SlidingWindowRateLimiter()


def enforce_upload_rate_limit(
    request: Request,
    visitor_id: str = Depends(get_current_visitor_id),
) -> str:
    """Enforce per-visitor upload rate limit and return validated visitor_id."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"upload:{visitor_id}:{client_ip}"
    allowed, retry_after = rate_limiter.check_and_record(
        key,
        max_requests=settings.RATE_LIMIT_UPLOADS_PER_HOUR,
        window_seconds=3600,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Upload rate limit exceeded ({settings.RATE_LIMIT_UPLOADS_PER_HOUR}/hour). Try again in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )
    return visitor_id


def enforce_chat_rate_limit(
    request: Request,
    visitor_id: str = Depends(get_current_visitor_id),
) -> str:
    """Enforce per-visitor chat rate limit and return validated visitor_id."""
    client_ip = request.client.host if request.client else "unknown"
    key = f"chat:{visitor_id}:{client_ip}"
    allowed, retry_after = rate_limiter.check_and_record(
        key,
        max_requests=settings.RATE_LIMIT_CHAT_PER_MINUTE,
        window_seconds=60,
    )
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=f"Chat rate limit exceeded ({settings.RATE_LIMIT_CHAT_PER_MINUTE}/minute). Try again in {retry_after}s.",
            headers={"Retry-After": str(retry_after)},
        )
    return visitor_id
