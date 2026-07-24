"""RC-1 Stabilization · security dependencies (bearer auth + rate limiting).

Zero-dependency, in-process implementations. Kept intentionally simple so
they can be reviewed line-by-line before public launch.
"""
from __future__ import annotations

import hmac
import os
import time
from collections import deque
from typing import Deque, Dict, Optional, Tuple

from fastapi import Depends, HTTPException, Request, status


# ---------------------------------------------------------------------------
# Admin bearer authentication
# ---------------------------------------------------------------------------
_ADMIN_ENV = "V3_ADMIN_TOKEN"


def _admin_token() -> Optional[str]:
    tok = (os.environ.get(_ADMIN_ENV) or "").strip()
    return tok or None


def require_admin(request: Request) -> None:
    """FastAPI dependency for admin-only routes.

    Contract:
      - If V3_ADMIN_TOKEN is unset in the environment, the endpoint is
        SEALED (returns 503). This is a fail-closed posture: we never
        expose an admin route unauthenticated by accident.
      - Otherwise the Authorization header MUST be
        `Bearer <V3_ADMIN_TOKEN>` (constant-time compared).

    On failure, returns machine-readable 401 / 503 responses.
    """
    expected = _admin_token()
    if expected is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail={"code": "admin_sealed",
                    "message": "Admin surface is disabled: V3_ADMIN_TOKEN is not configured."},
        )
    header = request.headers.get("authorization") or ""
    scheme, _, presented = header.partition(" ")
    if scheme.lower() != "bearer" or not presented:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "admin_auth_required"},
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not hmac.compare_digest(presented.strip(), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "admin_auth_invalid"},
            headers={"WWW-Authenticate": "Bearer"},
        )


# ---------------------------------------------------------------------------
# In-process per-IP rate limiter (token-bucket-ish sliding window)
# ---------------------------------------------------------------------------
class _Bucket:
    __slots__ = ("hits", "limit", "window_s")

    def __init__(self, limit: int, window_s: float):
        self.hits: Deque[float] = deque()
        self.limit = limit
        self.window_s = window_s

    def check(self, now: float) -> Tuple[bool, int, float]:
        """Returns (allowed, remaining, retry_after_seconds)."""
        cutoff = now - self.window_s
        while self.hits and self.hits[0] < cutoff:
            self.hits.popleft()
        if len(self.hits) >= self.limit:
            oldest = self.hits[0]
            return False, 0, max(0.0, (oldest + self.window_s) - now)
        self.hits.append(now)
        return True, self.limit - len(self.hits), 0.0


_LIMITER_STATE: Dict[Tuple[str, str], _Bucket] = {}
_LIMITER_MAX_KEYS = 20000  # trivial LRU-ish cap so the dict cannot grow unbounded


def _client_ip(request: Request) -> str:
    """Trust the leftmost X-Forwarded-For hop when present (Kubernetes
    ingress sets it). Fall back to the direct client address."""
    xff = request.headers.get("x-forwarded-for") or ""
    if xff:
        return xff.split(",")[0].strip()
    return (request.client.host if request.client else "unknown") or "unknown"


def reset_rate_limits() -> None:
    """Test-only helper. Clears in-process buckets."""
    _LIMITER_STATE.clear()


def rate_limit(*, key: str, limit: int, window_s: float, per: str = "ip"):
    """Factory: returns a FastAPI dependency that enforces N requests per
    window_s on identifier `per` (currently only 'ip'). `key` scopes the
    bucket to a single endpoint so different endpoints keep independent
    quotas.

    Usage:
        @router.post("/foo",
                     dependencies=[Depends(rate_limit(key="foo", limit=5, window_s=60))])
    """
    if limit < 1 or window_s <= 0:
        raise ValueError("limit >= 1 and window_s > 0 required")

    async def _dep(request: Request):
        # Test / bypass hatch — set X-Rate-Limit-Bypass to a known secret if you
        # need to disable this in-process (e.g. for load testing under an ops
        # window). Not exposed publicly.
        bypass = (os.environ.get("V3_RATELIMIT_BYPASS") or "").strip()
        if bypass and request.headers.get("x-rate-limit-bypass") == bypass:
            return
        if per == "ip":
            ident = _client_ip(request)
        else:
            raise ValueError(f"unknown 'per': {per!r}")
        bkey = (key, ident)
        # Trivial cap: if we hit MAX_KEYS, drop the least-recently-touched.
        if bkey not in _LIMITER_STATE:
            if len(_LIMITER_STATE) >= _LIMITER_MAX_KEYS:
                try:
                    _LIMITER_STATE.pop(next(iter(_LIMITER_STATE)))
                except StopIteration:
                    pass
            _LIMITER_STATE[bkey] = _Bucket(limit=limit, window_s=window_s)
        bucket = _LIMITER_STATE[bkey]
        allowed, remaining, retry_after = bucket.check(time.time())
        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail={"code": "rate_limited",
                        "retry_after_seconds": round(retry_after, 2)},
                headers={
                    "Retry-After": str(max(1, int(retry_after) + 1)),
                    "X-RateLimit-Limit": str(limit),
                    "X-RateLimit-Remaining": "0",
                },
            )

    return _dep
