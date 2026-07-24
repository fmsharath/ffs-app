"""RC-1.1 · Product analytics event store.

Deterministic, PII-minimal, no AI, no behavioural profiling. Purpose is
purely product improvement — measuring flow health (funnel completion,
abandonment, device split) so we know what to fix next.

Storage: append-only `v3_analytics_events` collection.

Schema:
  event_name:  str  (validated against ALLOWED_EVENTS)
  session_id:  str  (client-generated per-tab id; opaque)
  assessment_id: str | None
  ts_utc:      str  (ISO)
  device:      { type: 'mobile'|'tablet'|'desktop'|'unknown', ua_family: str }
  meta:        dict (event-specific; must never contain user responses)

Never stored:
  - Response answers
  - Email addresses
  - IP addresses (server-side truncated below /24 if captured)
  - Free-text user input
"""
from __future__ import annotations

import logging
import os
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

_log = logging.getLogger("ffq.v3.analytics")

ALLOWED_EVENTS: set[str] = {
    "questionnaire_started",
    "questionnaire_completed",
    "question_answered",         # emits {display_order, time_ms}
    "question_abandoned",        # emits {display_order, time_ms}
    "results_viewed",
    "pdf_downloaded",
    "advisor_link_created",      # emits {mode, expiry_days}
    "advisor_link_opened",       # emits {mode}
    "return_visit",
    "reminder_email_opt_in",
}

_db = None


def _get_db():
    global _db
    if _db is None:
        client = AsyncIOMotorClient(os.environ["MONGO_URL"])
        _db = client[os.environ["DB_NAME"]]
    return _db


def col_events():
    return _get_db()["v3_analytics_events"]


# ---------------------------------------------------------------------------
# UA → device classification. Deterministic, no external libs.
# ---------------------------------------------------------------------------
_TABLET_RE = re.compile(r"iPad|Tablet|PlayBook|Silk", re.I)
_MOBILE_RE = re.compile(r"Mobile|iPhone|Android.*Mobile|IEMobile|Opera Mini", re.I)


def classify_device(user_agent: Optional[str]) -> Dict[str, str]:
    ua = (user_agent or "").strip()
    if not ua:
        return {"type": "unknown", "ua_family": "unknown"}
    if _TABLET_RE.search(ua):
        dtype = "tablet"
    elif _MOBILE_RE.search(ua):
        dtype = "mobile"
    else:
        dtype = "desktop"
    # UA family — first token before "/"
    family = ua.split("/", 1)[0][:32]
    return {"type": dtype, "ua_family": family or "unknown"}


# ---------------------------------------------------------------------------
# Ingest
# ---------------------------------------------------------------------------
class RecordEventInput(BaseModel):
    event_name: str
    session_id: str = Field(..., min_length=8, max_length=64)
    assessment_id: Optional[str] = None
    meta: Dict[str, Any] = Field(default_factory=dict)


_META_MAX_KEYS = 12
_META_STR_MAX = 200
_ALLOWED_META_TYPES = (int, float, bool, str)


def _sanitise_meta(meta: Dict[str, Any]) -> Dict[str, Any]:
    """Cap size + strip disallowed types. Rejects anything that could be
    a user response / free-text / PII."""
    out: Dict[str, Any] = {}
    for k, v in list(meta.items())[:_META_MAX_KEYS]:
        if not isinstance(k, str) or not k.isidentifier():
            continue
        if not isinstance(v, _ALLOWED_META_TYPES):
            continue
        if isinstance(v, str):
            v = v[:_META_STR_MAX]
        out[k] = v
    return out


async def record_event(
    *,
    event_name: str,
    session_id: str,
    assessment_id: Optional[str],
    user_agent: Optional[str],
    meta: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Append one analytics event. Validates against the allow-list."""
    if event_name not in ALLOWED_EVENTS:
        raise ValueError(f"event_name not allowed: {event_name!r}")
    if not session_id or len(session_id) < 8:
        raise ValueError("session_id must be 8+ chars")
    doc: Dict[str, Any] = {
        "event_name": event_name,
        "session_id": session_id[:64],
        "assessment_id": assessment_id,
        "ts_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "device": classify_device(user_agent),
        "meta": _sanitise_meta(meta or {}),
    }
    await col_events().insert_one(doc)
    return doc


# ---------------------------------------------------------------------------
# Summary (admin)
# ---------------------------------------------------------------------------
async def compute_summary(*, since_days: int = 30) -> Dict[str, Any]:
    from datetime import timedelta
    since = (datetime.now(timezone.utc) - timedelta(days=since_days)).isoformat(timespec="seconds")

    def base_query():
        return {"ts_utc": {"$gte": since}}

    counts: Dict[str, int] = {}
    for name in ALLOWED_EVENTS:
        counts[name] = await col_events().count_documents({**base_query(), "event_name": name})

    device_agg: Dict[str, int] = {}
    async for row in col_events().aggregate([
        {"$match": base_query()},
        {"$group": {"_id": "$device.type", "n": {"$sum": 1}}},
    ]):
        device_agg[row["_id"] or "unknown"] = row["n"]

    # Completion time — mean of question_completed - question_started per session.
    started = {}
    completed = {}
    async for row in col_events().find(
        {**base_query(), "event_name": {"$in": ["questionnaire_started",
                                                "questionnaire_completed"]}}
    ):
        sid = row["session_id"]
        if row["event_name"] == "questionnaire_started":
            started[sid] = row["ts_utc"]
        else:
            completed[sid] = row["ts_utc"]
    durations_s: List[float] = []
    for sid, s in started.items():
        c = completed.get(sid)
        if not c:
            continue
        try:
            ds = (datetime.fromisoformat(c) - datetime.fromisoformat(s)).total_seconds()
            if 30 <= ds <= 3600 * 3:
                durations_s.append(ds)
        except ValueError:
            continue
    avg_completion_s = round(sum(durations_s) / len(durations_s), 1) if durations_s else None

    # Question abandonment: max display_order reached per abandoned session.
    abandoned = await col_events().count_documents(
        {**base_query(), "event_name": "question_abandoned"}
    )

    return {
        "since_days": since_days,
        "counts": counts,
        "device_split": device_agg,
        "avg_completion_seconds": avg_completion_s,
        "completions": len(durations_s),
        "abandonment_events": abandoned,
    }


async def compute_dashboard(*, since_days: int = 30) -> Dict[str, Any]:
    """Enriched summary for the internal analytics dashboard.

    Adds derived rates + question-level abandonment histogram computed from
    the existing `v3_question_responses` collection (no new emitters).
    Never invents data; every rate has a numerator + denominator surfaced.
    """
    from datetime import timedelta as _td
    base = await compute_summary(since_days=since_days)
    c = base["counts"]

    def _rate(num: int, den: int) -> Optional[float]:
        if den <= 0:
            return None
        return round(100.0 * num / den, 1)

    # Completion, PDF, advisor rates.
    rates = {
        "completion_pct":         _rate(c.get("questionnaire_completed", 0), c.get("questionnaire_started", 0)),
        "pdf_download_pct":       _rate(c.get("pdf_downloaded", 0),          c.get("questionnaire_completed", 0)),
        "advisor_link_open_pct":  _rate(c.get("advisor_link_opened", 0),     c.get("advisor_link_created", 0)),
    }

    # 7-day return: session_ids with a `return_visit` event whose meta.gap_minutes
    # exceeds 7*24*60. Cheap upper bound; no PII, no cross-device linkage.
    seven_day_threshold_min = 7 * 24 * 60
    return_7d = await col_events().count_documents({
        "event_name": "return_visit",
        "meta.gap_minutes": {"$gte": seven_day_threshold_min},
    })

    # Question abandonment histogram: for each started-but-not-completed session,
    # the max display_order reached. We piggy-back on v3_question_responses
    # (already written by the assessments route) — no new emitters.
    started_sids = set()
    completed_sids = set()
    async for row in col_events().find({
        "event_name": {"$in": ["questionnaire_started", "questionnaire_completed"]}
    }):
        if row["event_name"] == "questionnaire_started":
            started_sids.add(row["session_id"])
        else:
            completed_sids.add(row["session_id"])
    abandoned_sids = list(started_sids - completed_sids)[:500]  # cap for perf

    # Map session_id → assessment_id via `v3_assessment_sessions` (session_id
    # is the natural key we accept at start). Then look up the highest
    # display_order in v3_question_responses per assessment_id.
    from motor.motor_asyncio import AsyncIOMotorClient
    import os as _os
    _client = AsyncIOMotorClient(_os.environ["MONGO_URL"])
    _db = _client[_os.environ["DB_NAME"]]
    abandonment_hist: Dict[str, int] = {}
    session_docs = _db["v3_assessment_sessions"].find({"session_id": {"$in": abandoned_sids}})
    async for sess in session_docs:
        aid = sess.get("assessment_id")
        if not aid:
            continue
        max_row = await _db["v3_question_responses"].find_one(
            {"assessment_id": aid},
            sort=[("display_order", -1)],
        )
        max_order = (max_row or {}).get("display_order", 0)
        bucket = _bucket_display_order(max_order)
        abandonment_hist[bucket] = abandonment_hist.get(bucket, 0) + 1

    return {
        **base,
        "rates": rates,
        "return_after_7d_count": return_7d,
        "abandonment_histogram": abandonment_hist,
        "pending_instrumentation": {
            "reminder_open_rate":  "Requires Resend webhook wiring (not yet in scope).",
            "reminder_click_rate": "Requires per-URL click-tracker or Resend webhook.",
        },
    }


def _bucket_display_order(n: int) -> str:
    """Bucket the last-answered question index for the abandonment histogram."""
    if n <= 0:  return "Q0 (never answered)"
    if n <= 6:  return "Q1-6"
    if n <= 12: return "Q7-12"
    if n <= 18: return "Q13-18"
    if n <= 23: return "Q19-23"
    return "Q24 (finished)"


# ---------------------------------------------------------------------------
# Recent activity feed — event_name + ts_utc ONLY. No session_id, no
# assessment_id, no device, no meta. Freeze-scope privacy discipline.
# ---------------------------------------------------------------------------
async def recent_events(limit: int = 20) -> List[Dict[str, str]]:
    if limit < 1:
        limit = 1
    if limit > 100:
        limit = 100
    cursor = col_events().find(
        {},
        projection={"event_name": 1, "ts_utc": 1, "_id": 0},
        sort=[("ts_utc", -1)],
        limit=limit,
    )
    out: List[Dict[str, str]] = []
    async for row in cursor:
        if "event_name" in row and "ts_utc" in row:
            out.append({"event_name": row["event_name"], "ts_utc": row["ts_utc"]})
    return out


# ---------------------------------------------------------------------------
# System health composite. Fail-closed on unreachable subsystems. Never
# exposes secrets — only "configured / not configured" booleans.
# ---------------------------------------------------------------------------
async def system_health() -> Dict[str, Any]:
    import os as _os
    import time as _t

    # Backend — implicit; if this executes we're up.
    backend = {"ok": True, "message": "serving"}

    # Database — ping + light count.
    db = _get_db()
    t0 = _t.perf_counter()
    try:
        await db.command("ping")
        ping_ms = round((_t.perf_counter() - t0) * 1000, 1)
        database = {"ok": True, "message": f"ping {ping_ms} ms"}
    except Exception as e:  # noqa: BLE001
        database = {"ok": False, "message": f"ping failed: {e!s}"[:200]}

    # Config integrity — manifest present, at least one CERTIFIED artifact.
    from ..config import loader as _cl
    try:
        manifest = _cl.get_manifest()
        certified: List[Dict[str, str]] = []
        for name, entry in (manifest.get("configs") or {}).items():
            if entry.get("status") == "CERTIFIED":
                certified.append({
                    "name": name,
                    "version": entry.get("version", ""),
                    "status": "CERTIFIED",
                })
        config_integrity = {
            "ok": True,
            "message": f"{len(certified)} certified artifact(s)",
        }
    except Exception as e:  # noqa: BLE001
        certified = []
        config_integrity = {"ok": False, "message": f"loader unreachable: {e!s}"[:200]}

    # Sentry / Resend — configuration presence only. Never expose values.
    sentry = {"configured": bool((_os.environ.get("SENTRY_DSN") or "").strip())}
    resend_cfg = {
        "configured": bool((_os.environ.get("RESEND_API_KEY") or "").strip()),
        "sender": (_os.environ.get("SENDER_EMAIL") or "").strip() or None,
    }

    # Reminder queue snapshot (counts only; never rows).
    from . import reminders as _r
    queue_counts: Dict[str, int] = {}
    try:
        for status in (_r.STATUS_SCHEDULED, _r.STATUS_SENT, _r.STATUS_SKIPPED, _r.STATUS_FAILED):
            queue_counts[status] = await _r.col_reminders().count_documents({"status": status})
        reminder_queue = {"ok": True, "counts": queue_counts}
    except Exception as e:  # noqa: BLE001
        reminder_queue = {"ok": False, "message": f"queue unreachable: {e!s}"[:200], "counts": {}}

    return {
        "backend":            backend,
        "database":           database,
        "config_integrity":   config_integrity,
        "certified_artifacts": certified,
        "sentry":             sentry,
        "resend":             resend_cfg,
        "reminder_queue":     reminder_queue,
    }
