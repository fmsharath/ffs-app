"""Runtime Trace — the auditable journal of every assessment.

Per Sprint 7 + DCP-045, every behavioural decision is replayable end-to-end.
Sprint 1 emits the foundational 5 events (assessment_started, session_created,
question_viewed, response_saved, assessment_progress_updated). Subsequent
sprints append their own event types — no event ever deleted.
"""
from typing import Any, Dict, Optional
from pydantic import Field

from .base import BaseDocument, utcnow_iso


# Canonical Sprint 1 event catalog. Sprint 2+ extend this without redefining.
SPRINT1_EVENTS = {
    "assessment_started",
    "session_created",
    "question_viewed",
    "response_saved",
    "assessment_progress_updated",
    "session_resumed",  # Sprint 1 already needs this for the resume flow.
}

# Sprint 2 — config + engine + render events. Accepted alongside Sprint 1 set.
SPRINT2_EVENTS = {
    "config_loaded",
    "question_config_validated",
    "question_rendered",
    "response_recorded",
    "response_normalized",
    "n_a_selected",
    "route_evaluated",
    "follow_up_trigger_checked",
    "progress_updated",
    "metadata_warning",
}

ACCEPTED_TRACE_EVENTS = SPRINT1_EVENTS | SPRINT2_EVENTS


class RuntimeTrace(BaseDocument):
    """One event in the runtime trace.

    Append-only. The full trace for an assessment is the time-ordered query
    on (assessment_id, created_at).
    """
    assessment_id: str = Field(...)
    trace_id: str = Field(...)
    event_type: str = Field(..., description="From SPRINT*_EVENTS catalogs.")
    payload: Dict[str, Any] = Field(default_factory=dict, description="Event-specific structured data.")
    source: str = Field(default="frontend", description="frontend | backend | engine")
    created_at: str = Field(default_factory=utcnow_iso)
