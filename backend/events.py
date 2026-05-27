"""
Lightweight append-only event log.

Purpose:
- Capture meaningful user/system events into `events` collection.
- Foundation for: AI coach memory, retention/funnel analytics, B2B aggregate
  dashboards, future Score-API behavioural signals, A/B testing.

Design:
- Fire-and-forget writes (never block the request path; failures only logged).
- Pure additive — no read paths or UI yet. Safe to ignore until needed.
- Stable taxonomy via EVENTS dict; client-side `POST /events` is whitelisted
  to this set to prevent the log becoming a free-for-all.
"""
import asyncio
import logging
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, Optional

from fastapi import Request

logger = logging.getLogger("fynfit.events")

# ---- Canonical event taxonomy ------------------------------------------------
# Server-fired
QUIZ_SUBMITTED       = "quiz_submitted"
RESULT_VIEWED        = "result_viewed"
REFERRAL_SIGNUP      = "referral_signup"
COUPLE_STARTED       = "couple_started"
COUPLE_COMPLETED     = "couple_completed"
ADMIN_EXPORT         = "admin_export"

# Client-fired (whitelisted at /events)
QUIZ_STARTED         = "quiz_started"
SECTION_COMPLETED    = "section_completed"
REVEAL_COMPLETED     = "reveal_completed"
SHARE_CLICKED        = "share_clicked"
WRAPPED_DOWNLOADED   = "wrapped_downloaded"
CARD_DOWNLOADED      = "card_downloaded"
STORY_DOWNLOADED     = "story_downloaded"
PDF_DOWNLOADED       = "pdf_downloaded"
ADVISOR_BRIEF_DOWNLOADED = "advisor_brief_downloaded"
REFERRAL_COPIED      = "referral_copied"

CLIENT_EVENT_ALLOWLIST = {
    QUIZ_STARTED,
    SECTION_COMPLETED,
    REVEAL_COMPLETED,
    SHARE_CLICKED,
    WRAPPED_DOWNLOADED,
    CARD_DOWNLOADED,
    STORY_DOWNLOADED,
    PDF_DOWNLOADED,
    ADVISOR_BRIEF_DOWNLOADED,
    REFERRAL_COPIED,
}


def _truncate(s: Optional[str], n: int = 256) -> Optional[str]:
    if s is None:
        return None
    s = str(s)
    return s if len(s) <= n else s[:n]


def _client_meta(request: Optional[Request]) -> Dict[str, Any]:
    if request is None:
        return {}
    return {
        "ip": _truncate(request.headers.get("x-forwarded-for", "").split(",")[0].strip()
                        or (request.client.host if request.client else ""), 64),
        "ua": _truncate(request.headers.get("user-agent", ""), 256),
        "referer": _truncate(request.headers.get("referer", ""), 256),
    }


async def _insert(db, doc: Dict[str, Any]) -> None:
    try:
        await db.events.insert_one(doc)
    except Exception as e:  # never break the request
        logger.warning("event insert failed: %s", e)


def log_event(
    db,
    event_type: str,
    *,
    payload: Optional[Dict[str, Any]] = None,
    result_id: Optional[str] = None,
    lead_id: Optional[str] = None,
    session_id: Optional[str] = None,
    request: Optional[Request] = None,
) -> None:
    """Fire-and-forget event insert. Never raises."""
    doc = {
        "id": str(uuid.uuid4()),
        "event_type": event_type,
        "result_id": result_id,
        "lead_id": lead_id,
        "session_id": _truncate(session_id, 64),
        "payload": payload or {},
        "meta": _client_meta(request),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        asyncio.create_task(_insert(db, doc))
    except RuntimeError:
        # no running loop (extremely rare in FastAPI request path); skip silently
        logger.debug("no event loop for event=%s", event_type)


async def ensure_indexes(db) -> None:
    """Idempotent index setup; called from startup."""
    try:
        await db.events.create_index("created_at")
        await db.events.create_index("event_type")
        await db.events.create_index([("result_id", 1), ("created_at", -1)], sparse=True)
        await db.events.create_index([("lead_id", 1), ("created_at", -1)], sparse=True)
    except Exception as e:
        logger.warning("event index setup failed: %s", e)
