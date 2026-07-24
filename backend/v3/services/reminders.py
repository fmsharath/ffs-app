"""RC-1.1 · Snapshot reminder infrastructure.

Deterministic reminder scheduling and dispatch for FFQ V3.

Scope of this module:
- Data model + collection helpers for `v3_snapshot_reminders`.
- Deterministic email template rendering — the reminder body references
  ONLY certified narrative blocks (block_key + prose from AINC) and never
  invents copy.
- Dispatch via the existing Resend integration (`RESEND_API_KEY`).
- Idempotent: a reminder row moves through {scheduled → sent → skipped/failed}
  and is never re-sent once terminal.

Explicitly NOT in scope (deferred to RC-1.2+):
- Automatic cron/worker triggering dispatch (this module exposes a callable
  and an admin route; wiring to a scheduler is a launch decision).
- Behavioural profiling based on which reminders users open.
- Any AI-driven personalization of the reminder subject or body.
"""
from __future__ import annotations

import hashlib
import logging
import os
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

from motor.motor_asyncio import AsyncIOMotorClient

_log = logging.getLogger("ffq.v3.reminders")

# Reminder kinds — the two moments we surface.
KIND_7D  = "day_7"
KIND_30D = "day_30"
VALID_KINDS = {KIND_7D, KIND_30D}

# Terminal statuses.
STATUS_SCHEDULED = "scheduled"
STATUS_SENT      = "sent"
STATUS_SKIPPED   = "skipped"
STATUS_FAILED    = "failed"

_db = None


def _get_db():
    global _db
    if _db is None:
        client = AsyncIOMotorClient(os.environ["MONGO_URL"])
        _db = client[os.environ["DB_NAME"]]
    return _db


def col_reminders():
    return _get_db()["v3_snapshot_reminders"]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _iso(dt: datetime) -> str:
    return dt.isoformat(timespec="seconds")


def _now_utc() -> datetime:
    return datetime.now(timezone.utc)


def offset_for_kind(kind: str) -> timedelta:
    if kind == KIND_7D:
        return timedelta(days=7)
    if kind == KIND_30D:
        return timedelta(days=30)
    raise ValueError(f"unknown reminder kind: {kind!r}")


def message_sha(*, kind: str, assessment_id: str, template_version: str) -> str:
    """Deterministic message identity — same (kind, assessment_id, template)
    tuple always hashes to the same SHA. Used for idempotency + audit."""
    src = f"{template_version}|{kind}|{assessment_id}".encode("utf-8")
    return hashlib.sha256(src).hexdigest()


# ---------------------------------------------------------------------------
# Scheduling
# ---------------------------------------------------------------------------
TEMPLATE_VERSION = "1.0.0"


async def schedule_snapshot_reminders(
    *,
    assessment_id: str,
    email: str,
    reference_at: Optional[datetime] = None,
) -> List[Dict[str, Any]]:
    """Insert 7-day and 30-day reminder rows for an assessment. Idempotent:
    if a row already exists for (assessment_id, kind, email), it is left
    untouched.

    Fail-closed on missing inputs. Never sends immediately — that's the
    dispatcher's job.
    """
    if not assessment_id or not email:
        raise ValueError("assessment_id and email are required")
    ref = reference_at or _now_utc()

    inserted: List[Dict[str, Any]] = []
    for kind in (KIND_7D, KIND_30D):
        scheduled_at = _iso(ref + offset_for_kind(kind))
        doc: Dict[str, Any] = {
            "assessment_id": assessment_id,
            "email": email.strip().lower(),
            "kind": kind,
            "template_version": TEMPLATE_VERSION,
            "message_sha": message_sha(
                kind=kind,
                assessment_id=assessment_id,
                template_version=TEMPLATE_VERSION,
            ),
            "reference_at": _iso(ref),
            "scheduled_at": scheduled_at,
            "status": STATUS_SCHEDULED,
            "created_at": _iso(_now_utc()),
            "sent_at": None,
            "failure_reason": None,
        }
        existing = await col_reminders().find_one({
            "assessment_id": assessment_id,
            "email": doc["email"],
            "kind": kind,
        })
        if existing:
            continue
        await col_reminders().insert_one(doc)
        inserted.append(doc)
    return inserted


# ---------------------------------------------------------------------------
# Template — deterministic. References ONLY certified narrative blocks.
# ---------------------------------------------------------------------------
SUBJECT_BY_KIND: Dict[str, str] = {
    KIND_7D:  "A quiet check-in on your FFQ reflection",
    KIND_30D: "Your FFQ reflection, one month on",
}

BODY_INTRO_BY_KIND: Dict[str, str] = {
    KIND_7D: (
        "It's been a week since you finished your Financial Fitness Quotient "
        "reflection. If it helped clarify a thought or two, that's the whole point. "
        "If you'd like to look through it again, the link below opens the same view."
    ),
    KIND_30D: (
        "A month on from your Financial Fitness Quotient reflection. "
        "Money habits shift quietly — sometimes it's useful to compare where you were "
        "then to how you feel now. The link below opens your original reflection."
    ),
}


def render_reminder_email(
    *,
    kind: str,
    assessment_id: str,
    active_block_titles: List[str],
    reflection_url: str,
) -> Dict[str, str]:
    """Deterministic subject + plain-text/html body composer.

    `active_block_titles` MUST be the human titles of CERTIFIED narrative
    blocks (e.g. ["Overall score", "Financial age", "Behavioural readiness"]).
    Never pass invented copy, ATTR internals, or pending-block labels.

    Returns { subject, text, html } — pure strings, deterministic given
    inputs.
    """
    if kind not in VALID_KINDS:
        raise ValueError(f"unknown kind: {kind!r}")
    subject = SUBJECT_BY_KIND[kind]
    intro = BODY_INTRO_BY_KIND[kind]

    # Bullet the certified block titles verbatim — no rewording.
    bullets = [t for t in active_block_titles if isinstance(t, str) and t.strip()]
    text_lines = [intro, ""]
    if bullets:
        text_lines.append("What's in your reflection today:")
        for b in bullets:
            text_lines.append(f"  · {b}")
        text_lines.append("")
    text_lines.append(f"Open your reflection: {reflection_url}")
    text_lines.append("")
    text_lines.append(
        "Every line in your reflection comes from a deterministic model — "
        "no AI-written prose."
    )
    text_lines.append("")
    text_lines.append(f"Reference: {assessment_id[:12]}")
    text_body = "\n".join(text_lines)

    from html import escape
    li_html = "".join(f"<li>{escape(b)}</li>" for b in bullets)
    html_body = f"""<!doctype html>
<html><body style="margin:0;font:15px/1.6 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:#0F1E47;background:#F9F8F6;padding:24px">
  <div style="max-width:560px;margin:0 auto;padding:32px;border:1px solid #D8D6D0;border-radius:16px;background:white">
    <div style="font-size:11px;letter-spacing:.24em;text-transform:uppercase;color:#C6A052;font-weight:700;margin-bottom:12px">FFQ · A gentle check-in</div>
    <p style="font-size:15px;color:#0F1E47">{escape(intro)}</p>
    {f'<p style="font-size:13px;color:#606D71;margin-top:20px">What&#39;s in your reflection today:</p><ul style="color:#0F1E47">{li_html}</ul>' if bullets else ''}
    <p style="margin-top:24px"><a href="{escape(reflection_url, quote=True)}" style="display:inline-block;padding:10px 18px;background:#0F1E47;color:white;text-decoration:none;border-radius:8px;font-weight:700;font-size:13px;letter-spacing:.06em">Open my reflection</a></p>
    <p style="margin-top:32px;font-size:12px;color:#A1A39D">Every line in your reflection comes from a deterministic model — no AI-written prose.</p>
    <p style="margin-top:8px;font-size:11px;color:#A1A39D">Reference: <code>{escape(assessment_id[:12])}</code></p>
  </div>
</body></html>
"""
    return {"subject": subject, "text": text_body, "html": html_body}


# ---------------------------------------------------------------------------
# Dispatch
# ---------------------------------------------------------------------------
class ReminderNotConfiguredError(RuntimeError):
    """Raised when the caller tries to dispatch without a configured
    RESEND_API_KEY. Kept explicit so ops can distinguish "not configured"
    from real dispatch failures."""


def _resend_configured() -> Tuple[Optional[str], Optional[str]]:
    api_key = (os.environ.get("RESEND_API_KEY") or "").strip()
    sender  = (os.environ.get("SENDER_EMAIL") or "onboarding@resend.dev").strip()
    if not api_key:
        return None, None
    return api_key, sender


async def dispatch_due_reminders(
    *,
    fetch_active_block_titles,
    build_reflection_url,
    limit: int = 100,
    dry_run: bool = False,
) -> Dict[str, Any]:
    """Send scheduled reminders whose `scheduled_at <= now` and status is
    SCHEDULED.

    Callbacks (kept as function parameters so unit tests can drive dispatch
    without importing async DB modules):
      fetch_active_block_titles(assessment_id) -> list[str]
      build_reflection_url(assessment_id) -> str

    Returns { sent, skipped, failed, results } — a dispatch summary.
    """
    api_key, sender = _resend_configured()

    now_iso = _iso(_now_utc())
    cursor = col_reminders().find({
        "status": STATUS_SCHEDULED,
        "scheduled_at": {"$lte": now_iso},
    }).limit(limit)

    sent = 0
    skipped = 0
    failed = 0
    results: List[Dict[str, Any]] = []

    async for row in cursor:
        rid = str(row["_id"])
        try:
            titles = await _maybe_await(fetch_active_block_titles(row["assessment_id"]))
        except Exception as e:
            failed += 1
            await col_reminders().update_one(
                {"_id": row["_id"]},
                {"$set": {"status": STATUS_FAILED,
                          "failure_reason": f"fetch_titles: {e!s}"[:500],
                          "sent_at": None}},
            )
            results.append({"id": rid, "status": STATUS_FAILED, "reason": "fetch_titles"})
            continue

        # Gate: if there are no active blocks, skip — the reminder body
        # would have nothing certified to reference. Never fabricate.
        if not titles:
            skipped += 1
            await col_reminders().update_one(
                {"_id": row["_id"]},
                {"$set": {"status": STATUS_SKIPPED,
                          "failure_reason": "no_active_blocks",
                          "sent_at": None}},
            )
            results.append({"id": rid, "status": STATUS_SKIPPED, "reason": "no_active_blocks"})
            continue

        try:
            url = await _maybe_await(build_reflection_url(row["assessment_id"]))
            payload = render_reminder_email(
                kind=row["kind"],
                assessment_id=row["assessment_id"],
                active_block_titles=titles,
                reflection_url=url,
            )
        except Exception as e:
            failed += 1
            await col_reminders().update_one(
                {"_id": row["_id"]},
                {"$set": {"status": STATUS_FAILED,
                          "failure_reason": f"render: {e!s}"[:500],
                          "sent_at": None}},
            )
            results.append({"id": rid, "status": STATUS_FAILED, "reason": "render"})
            continue

        if dry_run or not api_key:
            skipped += 1
            reason = "dry_run" if dry_run else "resend_not_configured"
            await col_reminders().update_one(
                {"_id": row["_id"]},
                {"$set": {"status": STATUS_SKIPPED,
                          "failure_reason": reason,
                          "sent_at": None}},
            )
            results.append({"id": rid, "status": STATUS_SKIPPED, "reason": reason})
            continue

        try:
            await _send_via_resend(
                api_key=api_key,
                sender=sender,
                to=row["email"],
                subject=payload["subject"],
                text=payload["text"],
                html=payload["html"],
            )
        except Exception as e:
            failed += 1
            await col_reminders().update_one(
                {"_id": row["_id"]},
                {"$set": {"status": STATUS_FAILED,
                          "failure_reason": f"resend: {e!s}"[:500],
                          "sent_at": None}},
            )
            results.append({"id": rid, "status": STATUS_FAILED, "reason": "resend"})
            continue

        sent += 1
        await col_reminders().update_one(
            {"_id": row["_id"]},
            {"$set": {"status": STATUS_SENT,
                      "sent_at": _iso(_now_utc()),
                      "failure_reason": None}},
        )
        results.append({"id": rid, "status": STATUS_SENT})

    return {"sent": sent, "skipped": skipped, "failed": failed, "results": results}


async def _maybe_await(value):
    """Allow the callbacks to be sync or async without doubling the API."""
    if hasattr(value, "__await__"):
        return await value
    return value


async def _send_via_resend(*, api_key: str, sender: str, to: str,
                           subject: str, text: str, html: str) -> None:
    """Thin wrapper over the resend SDK. Kept sync-in-thread to match the
    V1 pattern in backend/server.py."""
    import asyncio
    import resend  # type: ignore
    resend.api_key = api_key
    params = {
        "from": sender,
        "to": [to],
        "subject": subject,
        "text": text,
        "html": html,
    }
    await asyncio.to_thread(resend.Emails.send, params)
