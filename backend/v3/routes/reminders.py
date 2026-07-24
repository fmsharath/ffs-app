"""RC-1.1 · Snapshot-reminder HTTP surface.

Endpoints:
  POST /api/v3/assessments/{id}/reminders          — opt-in + schedule 7d + 30d
  GET  /api/v3/assessments/{id}/reminders          — status per kind
  POST /api/v3/admin/reminders/dispatch            — process due reminders
  GET  /api/v3/admin/reminders/pending             — inspect the queue

All fail-closed on missing pipeline_run + integrity failure — same posture
as `share.py` / `ainc.py`.
"""
from __future__ import annotations

import logging
import os
from typing import Any, List, Optional

from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field

from ..security import rate_limit, require_admin
from ..services import observability, reminders as reminder_svc
from ..services import ainc_renderer
from ..services.integrity_verifier import verify_pipeline_run_or_fail

_log = logging.getLogger("ffq.v3.reminders_route")

router = APIRouter(tags=["v3-reminders"])

_db = None


def _get_db():
    global _db
    if _db is None:
        client = AsyncIOMotorClient(os.environ["MONGO_URL"])
        _db = client[os.environ["DB_NAME"]]
    return _db


def _col_pipeline_runs():
    return _get_db()["v3_pipeline_runs"]


# ---------------------------------------------------------------------------
# Models
# ---------------------------------------------------------------------------
class OptInRequest(BaseModel):
    email: EmailStr
    consent: bool = Field(..., description="Must be true — explicit opt-in")


class ReminderRow(BaseModel):
    kind: str
    scheduled_at: str
    status: str
    sent_at: Optional[str]
    failure_reason: Optional[str]
    message_sha: str


class OptInResponse(BaseModel):
    assessment_id: str
    scheduled: List[ReminderRow]


class ListRemindersResponse(BaseModel):
    assessment_id: str
    reminders: List[ReminderRow]


class DispatchResponse(BaseModel):
    sent: int
    skipped: int
    failed: int
    results: List[dict]


# ---------------------------------------------------------------------------
# Deterministic helpers (used by dispatcher callbacks)
# ---------------------------------------------------------------------------
async def _active_block_titles_for(assessment_id: str) -> List[str]:
    """Look up the assessment's latest pipeline_run and derive the human
    titles of its ACTIVE narrative blocks. Deterministic — always the same
    output for the same pipeline_run."""
    row = await _col_pipeline_runs().find_one(
        {"assessment_id": assessment_id},
        sort=[("derivation_seq", -1)],
    )
    if not row:
        return []
    verify_pipeline_run_or_fail(row)
    rendered = ainc_renderer.render_narrative(row.get("canonical_outputs") or {})
    titles: List[str] = []
    from ..services.ainc_renderer import BLOCK_SPECS
    for b in rendered:
        if b.get("prose"):
            spec = BLOCK_SPECS.get(b["block_key"]) if isinstance(BLOCK_SPECS, dict) else None
            # Fall back to a title map that mirrors the frontend V3Reflection
            titles.append(_frontend_title_for(b["block_key"], spec))
    return titles


_FRONTEND_TITLES = {
    "overall_score":         "Overall score",
    "opening_identity":      "Financial identity",
    "financial_age":         "Financial age",
    "age_confidence":        "Age confidence",
    "pillar_strengths":      "Pillar strengths",
    "behavioural_readiness": "Behavioural readiness",
    "primary_fln":           "Primary reflection",
    "growth_edges":          "Growth edges",
}


def _frontend_title_for(block_key: str, _spec: Any) -> str:
    return _FRONTEND_TITLES.get(block_key, block_key)


def _reflection_url_for(assessment_id: str) -> str:
    """Absolute owner-facing reflection URL. Public base pulled from
    PUBLIC_APP_URL (preferred) or falls back to REACT_APP_BACKEND_URL."""
    base = os.environ.get("PUBLIC_APP_URL") or os.environ.get("REACT_APP_BACKEND_URL") or ""
    base = base.rstrip("/")
    return f"{base}/v3/results/{assessment_id}"


# ---------------------------------------------------------------------------
# Owner-facing endpoints
# ---------------------------------------------------------------------------
@router.post(
    "/assessments/{assessment_id}/reminders",
    response_model=OptInResponse,
    dependencies=[Depends(rate_limit(key="reminders_optin", limit=5, window_s=3600))],
    summary="Opt-in and schedule 7-day + 30-day reminders",
)
async def opt_in_reminders(assessment_id: str, payload: OptInRequest) -> OptInResponse:
    if not payload.consent:
        raise HTTPException(status_code=400,
                            detail={"code": "consent_required"})
    # Guard: pipeline_run must exist + verify. Same fail-closed pattern.
    row = await _col_pipeline_runs().find_one(
        {"assessment_id": assessment_id},
        sort=[("derivation_seq", -1)],
    )
    if not row:
        raise HTTPException(status_code=404,
                            detail={"code": "no_pipeline_run_for_assessment"})
    verify_pipeline_run_or_fail(row)

    with observability.time_block("v3.reminders.optin_ms",
                                  assessment_id=assessment_id):
        try:
            inserted = await reminder_svc.schedule_snapshot_reminders(
                assessment_id=assessment_id,
                email=str(payload.email),
            )
        except ValueError as e:
            raise HTTPException(status_code=400,
                                detail={"code": "invalid_input", "message": str(e)})
        observability.increment("v3.reminders.scheduled")

    # Return the current view (union of newly-inserted + any pre-existing).
    cursor = reminder_svc.col_reminders().find({
        "assessment_id": assessment_id,
        "email": str(payload.email).strip().lower(),
    })
    rows: List[ReminderRow] = []
    async for r in cursor:
        rows.append(ReminderRow(
            kind=r["kind"],
            scheduled_at=r["scheduled_at"],
            status=r["status"],
            sent_at=r.get("sent_at"),
            failure_reason=r.get("failure_reason"),
            message_sha=r["message_sha"],
        ))
    return OptInResponse(assessment_id=assessment_id, scheduled=rows)


@router.get(
    "/assessments/{assessment_id}/reminders",
    response_model=ListRemindersResponse,
    summary="List reminder rows for an assessment",
)
async def list_reminders(assessment_id: str) -> ListRemindersResponse:
    cursor = reminder_svc.col_reminders().find({"assessment_id": assessment_id})
    rows: List[ReminderRow] = []
    async for r in cursor:
        rows.append(ReminderRow(
            kind=r["kind"],
            scheduled_at=r["scheduled_at"],
            status=r["status"],
            sent_at=r.get("sent_at"),
            failure_reason=r.get("failure_reason"),
            message_sha=r["message_sha"],
        ))
    return ListRemindersResponse(assessment_id=assessment_id, reminders=rows)


# ---------------------------------------------------------------------------
# Admin endpoints
# ---------------------------------------------------------------------------
@router.get(
    "/admin/reminders/pending",
    dependencies=[Depends(require_admin)],
    summary="Inspect the reminder queue (counts + up to 100 due rows)",
)
async def admin_reminders_pending():
    from datetime import datetime, timezone
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    col = reminder_svc.col_reminders()
    counts = {}
    for status in (reminder_svc.STATUS_SCHEDULED, reminder_svc.STATUS_SENT,
                   reminder_svc.STATUS_SKIPPED, reminder_svc.STATUS_FAILED):
        counts[status] = await col.count_documents({"status": status})
    due = await col.find({
        "status": reminder_svc.STATUS_SCHEDULED,
        "scheduled_at": {"$lte": now_iso},
    }).limit(100).to_list(length=100)
    return {
        "counts": counts,
        "due_now": [
            {
                "assessment_id": r["assessment_id"],
                "kind": r["kind"],
                "scheduled_at": r["scheduled_at"],
                "message_sha": r["message_sha"],
            }
            for r in due
        ],
    }


@router.post(
    "/admin/reminders/dispatch",
    response_model=DispatchResponse,
    dependencies=[Depends(require_admin)],
    summary="Process due reminders (7d/30d). Idempotent per message_sha.",
)
async def admin_reminders_dispatch(limit: int = 100, dry_run: bool = False) -> DispatchResponse:
    summary = await reminder_svc.dispatch_due_reminders(
        fetch_active_block_titles=_active_block_titles_for,
        build_reflection_url=_reflection_url_for,
        limit=limit,
        dry_run=dry_run,
    )
    observability.increment("v3.reminders.dispatch.runs")
    return DispatchResponse(**summary)
