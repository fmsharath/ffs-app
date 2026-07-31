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
from ..services import ainc_renderer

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


# AINC engine version — bumped when the renderer changes behaviour.
# 0.1.0-scaffold: deterministic renderer for currently-certified engines
# (Sprint 3 overall/pillars/financial_age + Sprint 5 behavioural_readiness).
# Stub engines' blocks return pending_reason. Backward Compatible.
AINC_ENGINE_VERSION: str = "0.1.0-scaffold"

# Top-level pending reason surfaced when NO block can render prose.
# (Once at least one block renders, the top-level executable flips true
# and this reason is None.)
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


# Block taxonomy is now owned by services/ainc_renderer.py (BLOCK_SPECS,
# BLOCK_ORDER). The route is a thin wrapper: read persisted canonical_outputs,
# delegate to renderer, wrap in the response envelope. The renderer is
# purely deterministic; adding new engines simply flips their blocks from
# pending_reason → prose without any API change.


def _build_narrative(row: dict[str, Any]) -> NarrativeResponse:
    """Deterministic narrative builder over the persisted canonical_outputs.

    Blocks whose upstream engines are certified emit prose; blocks whose
    upstream engines are still stubs emit `pending_reason` with `prose=None`.
    The top-level `executable` flag is True when at least one block renders.
    """
    canonical_outputs = row.get("canonical_outputs") or {}
    rendered = ainc_renderer.render_narrative(canonical_outputs)
    any_executable = any(b["prose"] is not None for b in rendered)
    blocks = [
        NarrativeBlock(
            block_key=b["block_key"],
            canonical_output_keys=b["canonical_output_keys"],
            prose=b["prose"],
            pending_reason=b["pending_reason"],
        )
        for b in rendered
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
        executable=any_executable,
        reason=None if any_executable else AINC_PENDING_REASON,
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
        response = _build_narrative(row)
        obs["executable"] = response.executable
        return response
