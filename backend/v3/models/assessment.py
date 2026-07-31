"""Assessment + Question Response models.

Sprint 1 ships only the shapes needed for the shell:
  - AssessmentSession: lifecycle state per attempt (in-progress / completed)
  - QuestionResponse: per-answer record, append-only (DCP-039)

DerivedScore / DerivedInsight / ReportSnapshot / AssessmentResult arrive in
Sprints 3-6. The placeholder questions in Sprint 1 produce QuestionResponse
records with no scoring fields populated.
"""
from typing import List, Optional
from pydantic import Field

from .base import BaseDocument, utcnow_iso


# ---------------------------------------------------------------------------
# Per-assessment session — mutable lifecycle state
# ---------------------------------------------------------------------------
class AssessmentSession(BaseDocument):
    """One assessment attempt by one user agent (cookie/email/mobile/auth).

    Sprint 1: created on landing-start, updated on each question, completed
    on Done screen. Version Ledger fields are nullable here; they'll be
    populated as configs land in Sprint 2+.
    """
    assessment_id: str = Field(..., description="Public-facing UUID for this assessment.")
    trace_id: str = Field(..., description="Runtime trace correlation ID.")
    session_id: str = Field(..., description="Browser session correlation ID.")

    # Identity resolution priority per DCP-040 (auth > email > mobile > cookie/device)
    # Sprint 1 only carries cookie/device. Email + mobile + auth land in Sprint 6.
    identity_tier: str = Field(default="cookie", description="auth | email | mobile | cookie")
    identity_ref: Optional[str] = Field(default=None, description="Hashed identifier per tier.")

    status: str = Field(default="in_progress", description="in_progress | completed | abandoned")
    current_index: int = Field(default=0, description="0-based position of next question to render.")
    progress_pct: float = Field(default=0.0, description="0-100 progress signal for the UI.")

    created_at: str = Field(default_factory=utcnow_iso)
    updated_at: str = Field(default_factory=utcnow_iso)
    completed_at: Optional[str] = Field(default=None)

    # Sprint 1 placeholder — Sprint 2 replaces with the real eligible-question count.
    eligible_question_count: Optional[int] = Field(default=None)


# ---------------------------------------------------------------------------
# Per-answer record — append-only history per DCP-039
# ---------------------------------------------------------------------------
class QuestionResponse(BaseDocument):
    """One response to one question.

    DCP-039: append-only. Re-answering a question creates a new record with
    incremented version_seq. The "current" answer is materialized by latest
    version_seq per (assessment_id, question_id).
    """
    assessment_id: str = Field(..., description="Parent AssessmentSession.assessment_id")
    trace_id: str = Field(...)
    question_id: str = Field(..., description="Question's stable ID from FFQ Master (Sprint 2+).")
    version_seq: int = Field(default=1, description="Append-only sequence per (assessment, question).")

    raw_value: Optional[str] = Field(default=None, description="Original UI value as selected.")
    is_na: bool = Field(default=False, description="True when user chose Not Applicable.")
    excluded_from_scoring: bool = Field(default=False, description="N/A or routing-skipped.")
    na_reason: Optional[str] = Field(default=None, description="DCP-aligned: flag-only in V1 (F4).")

    created_at: str = Field(default_factory=utcnow_iso)
