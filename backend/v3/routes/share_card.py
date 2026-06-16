"""Sprint 6 — Share-card framework scaffold (governed; Backward Compatible).

Read-only renderer that consumes a stored `v3_pipeline_runs` row, verifies
its content-addressable integrity (fail-closed), then returns a structured
share-card payload.

Scope of this PR:
- Wire the integrity-verify-before-read contract.
- Return the SHAPE of a share card: which fields, their types, layout slots.
- Return EMPTY identity-first layout slots (no narrative, no design).

Out of scope (deferred to AINC narrative engine activation + design pass):
- Narrative copy / verbalisation of canonical_outputs.
- Visual design (HTML/CSS/image rendering).
- OG-image generation.
- Public unauthenticated share routes (this is the authoring API only).

No derivation logic. No narrative generation. No mutation.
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

_log = logging.getLogger("ffq.v3.share_card")

router = APIRouter(tags=["v3-share-card"])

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


# Identity-first layout: the share card foregrounds the Financial Identity
# label (Sprint 5 stub at present, certified output later). Surrounding
# slots carry score band, age band, archetype, and primary FLN. Every slot
# is fail-closed: if the underlying canonical_output is missing (because the
# engine is a stub), the slot value is `None` and the renderer treats it as
# "pending_artifact" — never substitutes placeholder narrative.
SHARE_CARD_LAYOUT_VERSION: str = "1.0.0"


class ShareCardSlot(BaseModel):
    """One renderable slot. `value` is None when the underlying engine is
    fail-closed (stub) — the consumer MUST treat None as "pending_artifact"
    and surface no fabricated content.
    """
    key: str
    label: str
    value: Any | None
    pending_reason: str | None = None


class ShareCardResponse(BaseModel):
    layout_version: str
    assessment_id: str
    pipeline_run_id: str
    derivation_seq: int

    # Integrity envelope — re-emitted so consumers can independently verify
    # before any rendering occurs.
    canonical_outputs_hash: str
    runtime_hash: str
    runtime_hash_version: str

    # Identity-first slot order. Position [0] is the hero slot.
    slots: list[ShareCardSlot]


def _slot(co: dict[str, Any], key: str, label: str) -> ShareCardSlot:
    """Build a slot from a canonical_outputs field.

    Conventions:
    - If the field is absent → pending_reason = "not_yet_persisted"
    - If the field is a Sprint-5 stub block with `executable: false` →
      pending_reason = the stub's `reason` (e.g. "pending_artifact:...")
    - Otherwise → value = the raw canonical_output (no transformation)
    """
    raw = co.get(key)
    if raw is None:
        return ShareCardSlot(key=key, label=label, value=None,
                             pending_reason="not_yet_persisted")
    if isinstance(raw, dict) and raw.get("executable") is False:
        return ShareCardSlot(key=key, label=label, value=None,
                             pending_reason=str(raw.get("reason", "pending_artifact")))
    return ShareCardSlot(key=key, label=label, value=raw, pending_reason=None)


def _build_share_card(row: dict[str, Any]) -> ShareCardResponse:
    co = row["canonical_outputs"]
    slots = [
        # Hero slot — identity-first per V3 product directive.
        _slot(co, "financial_identity", "Financial Identity"),
        _slot(co, "archetype", "Archetype"),
        _slot(co, "overall_ffq", "Overall FFQ"),
        _slot(co, "score_band", "Score Band"),
        _slot(co, "financial_age", "Financial Age"),
        _slot(co, "financial_age_confidence", "Age Confidence"),
        _slot(co, "primary_fln", "Primary FLN"),
        _slot(co, "readiness", "Readiness"),
        _slot(co, "behavioural_readiness", "Behavioural Readiness"),
    ]
    return ShareCardResponse(
        layout_version=SHARE_CARD_LAYOUT_VERSION,
        assessment_id=row["assessment_id"],
        pipeline_run_id=row["pipeline_run_id"],
        derivation_seq=row["derivation_seq"],
        canonical_outputs_hash=row["canonical_outputs_hash"],
        runtime_hash=row["runtime_hash"],
        runtime_hash_version=row["runtime_hash_version"],
        slots=slots,
    )


@router.get(
    "/assessments/{assessment_id}/share-card",
    response_model=ShareCardResponse,
    summary="Build the share-card structured payload (integrity-verified)",
)
async def share_card_latest(assessment_id: str) -> ShareCardResponse:
    """Returns the share-card payload for the latest derivation_seq row.

    Verifies canonical_outputs_hash BEFORE building the response. On
    integrity violation, fails closed (no partial card returned).
    """
    with observability.time_block("v3.share_card.ms",
                                  assessment_id=assessment_id) as obs:
        row = await _col_pipeline_runs().find_one(
            {"assessment_id": assessment_id},
            sort=[("derivation_seq", -1)],
        )
        if not row:
            observability.increment("v3.share_card.not_found")
            obs["outcome"] = "not_found"
            raise HTTPException(status_code=404, detail="no_pipeline_run_for_assessment")
        try:
            verify_pipeline_run_or_fail(row)
        except HTTPException as e:
            observability.increment(
                f"v3.share_card.verify_fail.{(e.detail or {}).get('code', 'unknown') if isinstance(e.detail, dict) else 'unknown'}"
            )
            obs["outcome"] = "verify_fail"
            raise
        observability.increment("v3.share_card.served")
        obs["outcome"] = "served"
        return _build_share_card(row)
