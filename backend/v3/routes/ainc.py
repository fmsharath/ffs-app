"""Sprint 6 — AINC Narrative Engine scaffold (governed; Backward Compatible).

AINC (AI Narrative Composer) verbalises pre-calculated deterministic
canonical_outputs into human-readable prose. Per V3 product directive,
AINC is the ONLY system component allowed to render narrative — and it is
strictly forbidden from deriving behavioural truth.

This PR scaffolds the consumer interface only. The actual verbalisation
engine is a fail-closed stub awaiting:
- Certified narrative templates artifact
- Per-canonical-output verbalisation rules
- Tone / register / length specs

No narrative generation. No LLM call. No derivation. Fail-closed by design.
"""
from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel

from ..services import observability
from ..services.integrity_verifier import verify_pipeline_run_or_fail

_log = logging.getLogger("ffq.v3.ainc")

router = APIRouter(tags=["v3-ainc"])

# Lazy Mongo binding (same rationale as routes/replay.py).
_db = None


def _get_db():
    global _db
    if _db is None:
        client = AsyncIOMotorClient(os.environ["MONGO_URL"])
        _db = client[os.environ["DB_NAME"]]
    return _db


def _col_pipeline_runs():
    return _get_db()["v3_pipeline_runs"]


# AINC engine version — bumped only via governance when narrative spec arrives.
AINC_ENGINE_VERSION: str = "0.0.0-stub"

# Pending-artifact reason — surfaced on every narrative slot until the
# certified narrative-spec artifact is delivered. This is the AINC equivalent
# of the Sprint 5 engine stubs' `pending_artifact:*` reason codes.
AINC_PENDING_REASON: str = "pending_artifact:narrative_spec"


class NarrativeBlock(BaseModel):
    """One narrative block. `prose` is None until AINC activates with a
    certified narrative spec. Consumers MUST NOT substitute prose from any
    other source."""
    block_key: str
    canonical_output_keys: list[str]
    prose: str | None
    pending_reason: str | None


class NarrativeResponse(BaseModel):
    ainc_engine_version: str
    assessment_id: str
    pipeline_run_id: str
    derivation_seq: int

    # Integrity envelope — re-emitted so consumers can independently verify
    # before any rendering.
    canonical_outputs_hash: str
    runtime_hash: str
    runtime_hash_version: str

    # Narrative blocks. While AINC is fail-closed (no certified spec), every
    # block's `prose` is None and `pending_reason` carries the diagnostic.
    blocks: list[NarrativeBlock]
    executable: bool
    reason: str | None


# Block taxonomy — locked structure that future narrative spec will fill in.
# This taxonomy is governance-mandated: blocks define which canonical_outputs
# each prose chunk verbalises, so the spec author can map 1:1 without renaming.
_NARRATIVE_BLOCKS: tuple[tuple[str, tuple[str, ...]], ...] = (
    ("opening", ("financial_identity", "archetype", "overall_ffq")),
    ("age_and_readiness", ("financial_age", "financial_age_confidence",
                          "readiness", "behavioural_readiness")),
    ("strengths", ("pillar_scores", "score_band")),
    ("growth_edges", ("contradictions", "reflection_gaps")),
    ("primary_fln", ("primary_fln",)),
    ("opportunities", ("opportunities",)),
    ("closing", ("lead_signals",)),
)


def _build_narrative(row: dict[str, Any]) -> NarrativeResponse:
    """Stub builder. Every block is fail-closed — prose=None, pending_reason
    set. The structural taxonomy IS returned (block_key + which canonical
    outputs feed each block) so downstream consumers can wire layout while
    AINC remains pending.
    """
    blocks = [
        NarrativeBlock(
            block_key=key,
            canonical_output_keys=list(co_keys),
            prose=None,
            pending_reason=AINC_PENDING_REASON,
        )
        for key, co_keys in _NARRATIVE_BLOCKS
    ]
    return NarrativeResponse(
        ainc_engine_version=AINC_ENGINE_VERSION,
        assessment_id=row["assessment_id"],
        pipeline_run_id=row["pipeline_run_id"],
        derivation_seq=row["derivation_seq"],
        canonical_outputs_hash=row["canonical_outputs_hash"],
        runtime_hash=row["runtime_hash"],
        runtime_hash_version=row["runtime_hash_version"],
        blocks=blocks,
        executable=False,
        reason=AINC_PENDING_REASON,
    )


@router.get(
    "/assessments/{assessment_id}/narrative",
    response_model=NarrativeResponse,
    summary="AINC narrative composition (fail-closed stub; integrity-verified)",
)
async def narrative_latest(assessment_id: str) -> NarrativeResponse:
    """Returns the narrative payload for the latest derivation_seq row.

    Currently fail-closed: every block returns prose=None with
    pending_reason="pending_artifact:narrative_spec". The structural
    taxonomy IS returned so consumers can scaffold layout against the
    final shape ahead of AINC activation.

    Integrity is verified BEFORE the response is built. On violation,
    fails closed with 500 — no partial narrative returned.
    """
    with observability.time_block("v3.narrative.ms",
                                  assessment_id=assessment_id) as obs:
        row = await _col_pipeline_runs().find_one(
            {"assessment_id": assessment_id},
            sort=[("derivation_seq", -1)],
        )
        if not row:
            observability.increment("v3.narrative.not_found")
            obs["outcome"] = "not_found"
            raise HTTPException(status_code=404, detail="no_pipeline_run_for_assessment")
        try:
            verify_pipeline_run_or_fail(row)
        except HTTPException as e:
            observability.increment(
                f"v3.narrative.verify_fail.{(e.detail or {}).get('code', 'unknown') if isinstance(e.detail, dict) else 'unknown'}"
            )
            obs["outcome"] = "verify_fail"
            raise
        observability.increment("v3.narrative.served")
        obs["outcome"] = "served"
        obs["executable"] = False  # AINC currently fail-closed
        return _build_narrative(row)
