"""RC-1 Stabilization · production env validator (fail-fast).

Called at backend boot BEFORE any request is served. If required env vars
are missing, the process refuses to start — matching the fail-closed
posture of `config/loader.py`.
"""
from __future__ import annotations

import logging
import os
from typing import List, Tuple

_log = logging.getLogger("ffq.v3.env")


class EnvValidationError(RuntimeError):
    """Raised when required env vars are missing. Never caught inside V3 —
    the process should exit."""


# Vars that MUST exist for the pod to serve any traffic at all.
REQUIRED_ALWAYS: Tuple[str, ...] = (
    "MONGO_URL",
    "DB_NAME",
)

# Vars that MUST exist only when APP_ENV == "production" (or when explicitly
# demanded by V3_STRICT_ENV=1). Missing values fail boot in production; in
# preview/dev they log a WARNING and continue.
REQUIRED_IN_PRODUCTION: Tuple[str, ...] = (
    "V3_ADMIN_TOKEN",     # admin surface must be gated
    "PUBLIC_APP_URL",     # reminder emails, preview HTML canonical links
    "SENDER_EMAIL",       # Resend "from" — sandbox default is unsafe in prod
    "RESEND_API_KEY",     # reminder dispatch
    "CORS_ORIGINS",       # never leave wildcard in prod
)

# Vars that are optional everywhere but we log their presence for ops
# visibility.
OPTIONAL_VISIBILITY: Tuple[str, ...] = (
    "SENTRY_DSN",
    "V3_RATELIMIT_BYPASS",
    "APP_ENV",
)


def _present(name: str) -> bool:
    return bool((os.environ.get(name) or "").strip())


def _is_production() -> bool:
    env = (os.environ.get("APP_ENV") or "").strip().lower()
    strict = (os.environ.get("V3_STRICT_ENV") or "").strip() == "1"
    return env == "production" or strict


def validate_or_die() -> None:
    """Fail-fast startup validation. Idempotent."""
    missing_always: List[str] = [k for k in REQUIRED_ALWAYS if not _present(k)]
    if missing_always:
        raise EnvValidationError(
            f"ENV_VALIDATION_FAILED: required env vars missing: {missing_always}"
        )

    if _is_production():
        missing_prod: List[str] = [k for k in REQUIRED_IN_PRODUCTION if not _present(k)]
        if missing_prod:
            raise EnvValidationError(
                f"ENV_VALIDATION_FAILED: production env vars missing: {missing_prod}. "
                "Set APP_ENV=production only after all listed vars are configured."
            )
        # In production, wildcard CORS is unsafe.
        cors = (os.environ.get("CORS_ORIGINS") or "").strip()
        if cors == "*":
            raise EnvValidationError(
                "ENV_VALIDATION_FAILED: CORS_ORIGINS='*' is not allowed in production. "
                "Set CORS_ORIGINS to a comma-separated list of allowed hostnames."
            )
    else:
        for k in REQUIRED_IN_PRODUCTION:
            if not _present(k):
                _log.warning("ENV_ADVISORY: %s is unset (fine in preview/dev; required in production)", k)

    for k in OPTIONAL_VISIBILITY:
        _log.info("ENV: %s=%s", k, "set" if _present(k) else "unset")

    _log.info("ffq.v3.env validate_or_die OK · production=%s", _is_production())
