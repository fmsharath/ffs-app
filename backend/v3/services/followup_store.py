"""Sprint 4 — Follow-up Response Store (enrichment only).

Per Architecture Council directive:
  - Follow-ups NEVER change canonical outputs (Identity, Age, FLN,
    Reflection Gaps, Score, ATTR Store).
  - Follow-ups enrich downstream: lead quality, coaching, advisor context.
  - The pipeline accepts a derived `followup_signals_by_qid: {qid: bool}`
    map alongside primary responses. Triggers on this map produce ADDITIVE
    fired entries with `fired_by_followup_only=True` flags so downstream
    consumers (CRM, advisor view) can see them, but canonical outputs are
    derived from the primary score path.

Storage: append-only `v3_followup_responses` collection. Each document is
keyed by (assessment_id, question_id, followup_version_seq).
"""
from __future__ import annotations

from typing import Dict, List, Optional
from pydantic import Field

from ..models.base import BaseDocument, utcnow_iso


class FollowupResponse(BaseDocument):
    """One follow-up response. Append-only; never overwritten."""
    assessment_id: str = Field(...)
    question_id:   str = Field(..., description="Q-id this follow-up enriches.")
    followup_version_seq: int = Field(default=1)
    signal_label:  Optional[str] = Field(
        default=None,
        description="Free-form label of the selected follow-up signal (e.g. 'Borrowing or credit'). "
                    "NEVER consumed as a deterministic condition — used as enrichment context only.",
    )
    signal_value:  Optional[bool] = Field(
        default=None,
        description="Whether this follow-up qualifies as a triggering enrichment signal.",
    )
    payload: Dict[str, Optional[str]] = Field(
        default_factory=dict,
        description="Free-form additional context (advisor notes, family/goal modules).",
    )
    captured_at: str = Field(default_factory=utcnow_iso)
