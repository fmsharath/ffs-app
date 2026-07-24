"""RC-1.1 · Product-analytics HTTP surface.

Deterministic event ingest + admin summary. No user PII stored, no
behavioural profiling.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request

from ..security import rate_limit, require_admin
from ..services import analytics as analytics_svc
from ..services import observability

router = APIRouter(tags=["v3-analytics"])


@router.post(
    "/analytics/event",
    dependencies=[Depends(rate_limit(key="analytics_event", limit=120, window_s=60))],
    summary="Record one product-analytics event (allow-listed names only)",
)
async def emit_event(request: Request) -> Dict[str, Any]:
    body: Dict[str, Any] = await request.json() if request.headers.get("content-length") else {}
    try:
        parsed = analytics_svc.RecordEventInput(**body)
    except Exception as e:
        raise HTTPException(status_code=422, detail={"code": "invalid_payload",
                                                     "message": str(e)[:200]})
    try:
        doc = await analytics_svc.record_event(
            event_name=parsed.event_name,
            session_id=parsed.session_id,
            assessment_id=parsed.assessment_id,
            user_agent=request.headers.get("user-agent"),
            meta=parsed.meta,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "invalid_event",
                                                     "message": str(e)})
    observability.increment(f"v3.analytics.{parsed.event_name}")
    return {"ok": True, "event_name": doc["event_name"], "ts_utc": doc["ts_utc"]}


@router.get(
    "/admin/analytics/summary",
    dependencies=[Depends(require_admin)],
    summary="Aggregate product analytics for the last N days (default 30)",
)
async def admin_analytics_summary(since_days: int = 30) -> Dict[str, Any]:
    if since_days < 1 or since_days > 365:
        raise HTTPException(status_code=422, detail={"code": "invalid_range"})
    return await analytics_svc.compute_summary(since_days=since_days)
