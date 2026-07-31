"""Sprint 7 — Replay endpoint scaffold (governed; Backward Compatible).

Read-only endpoint that returns a persisted pipeline_run snapshot. Every
response carries the row's `canonical_outputs_hash`, `runtime_hash`, and
`runtime_hash_version` so external consumers can re-verify integrity
independently.

CRITICAL — fail-closed semantics:
- Before returning ANY row, the handler recomputes `canonical_outputs_hash`
  from the stored `canonical_outputs` object and compares it to the
  persisted hash. On mismatch, returns HTTP 500 with
  `canonical_outputs_integrity_violation` — no silent recovery.
- If the stored `runtime_hash_version` is not recognised by this runtime,
  returns HTTP 500 with `runtime_hash_version_unsupported` — no fallback.
- If the row is missing required hash fields (legacy rows pre-#1+#2 PR),
  returns HTTP 409 with `pre_hash_infrastructure_row`. Such rows MUST be
  re-finalised under the new schema; they cannot be served via replay.

No derivation logic. No mutation. Read-only.
"""
from __future__ import annotations

import logging
import os
from typing import Any

from fastapi import APIRouter, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel

from ..services import canonical_hash, runtime_hash, observability
from ..services.integrity_verifier import verify_pipeline_run_or_fail

_log = logging.getLogger("ffq.v3.replay")

router = APIRouter(tags=["v3-replay"])

# Lazy Mongo binding — avoids env-var KeyError at import time in test envs
# that import this module without MONGO_URL set. Production sets MONGO_URL
# globally so the first request initialises the client transparently.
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
# Response model — emits everything a verifier needs to re-prove integrity.
# ---------------------------------------------------------------------------
class ReplayResponse(BaseModel):
    assessment_id: str
    pipeline_run_id: str
    derivation_seq: int

    # Canonical outputs — write-once snapshot of the deterministic engine
    # outputs at the time this row was committed.
    canonical_outputs: dict[str, Any]

    # Content-addressable integrity hash of canonical_outputs.
    canonical_outputs_hash: str

    # Runtime composition hash + the recipe version used to produce it.
    # External consumers verifying historical rows MUST dispatch on
    # runtime_hash_version to select the correct recipe.
    runtime_hash: str
    runtime_hash_version: str

    # Legacy provenance (preserved for backward compatibility with consumers
    # that already used these fields).
    assessment_runtime_hash: str | None = None
    replay_fingerprint: str | None = None
    contradiction_coverage: str | None = None


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------
def _verify_or_fail(row: dict[str, Any]) -> None:
    """Thin route-level wrapper around the pure verifier in services.
    Kept for test ergonomics; route handlers call this directly.
    """
    verify_pipeline_run_or_fail(row)


def _row_to_response(row: dict[str, Any]) -> ReplayResponse:
    return ReplayResponse(
        assessment_id=row["assessment_id"],
        pipeline_run_id=row["pipeline_run_id"],
        derivation_seq=row["derivation_seq"],
        canonical_outputs=row["canonical_outputs"],
        canonical_outputs_hash=row["canonical_outputs_hash"],
        runtime_hash=row["runtime_hash"],
        runtime_hash_version=row["runtime_hash_version"],
        assessment_runtime_hash=row.get("assessment_runtime_hash"),
        replay_fingerprint=row.get("replay_fingerprint"),
        contradiction_coverage=row.get("contradiction_coverage"),
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@router.get(
    "/assessments/{assessment_id}/replay",
    response_model=ReplayResponse,
    summary="Replay the latest pipeline_run snapshot (integrity-verified)",
)
async def replay_latest(assessment_id: str) -> ReplayResponse:
    """Returns the latest derivation_seq row for `assessment_id`.

    Fail-closed:
    - 404 if no row exists
    - 409 if the row predates hash infrastructure
    - 500 with `canonical_outputs_integrity_violation` if the stored
      canonical_outputs has been mutated since persistence
    - 500 with `runtime_hash_version_unsupported` if the stored recipe
      version is not implemented by this runtime
    """
    with observability.time_block("v3.replay.latest_ms",
                                  assessment_id=assessment_id) as obs:
        row = await _col_pipeline_runs().find_one(
            {"assessment_id": assessment_id},
            sort=[("derivation_seq", -1)],
        )
        if not row:
            observability.increment("v3.replay.not_found")
            obs["outcome"] = "not_found"
            raise HTTPException(status_code=404, detail="no_pipeline_run_for_assessment")
        try:
            _verify_or_fail(row)
        except HTTPException as e:
            code = (e.detail or {}).get("code", "unknown") if isinstance(e.detail, dict) else "unknown"
            observability.increment(f"v3.replay.verify_fail.{code}")
            obs["outcome"] = "verify_fail"
            raise
        observability.increment("v3.replay.served")
        obs["outcome"] = "served"
        obs["derivation_seq"] = row.get("derivation_seq")
        return _row_to_response(row)


@router.get(
    "/assessments/{assessment_id}/replay/{derivation_seq}",
    response_model=ReplayResponse,
    summary="Replay a specific derivation_seq snapshot (integrity-verified)",
)
async def replay_seq(assessment_id: str, derivation_seq: int) -> ReplayResponse:
    """Returns the specific derivation_seq row for `assessment_id`.

    Same fail-closed semantics as `replay_latest`.
    """
    with observability.time_block("v3.replay.seq_ms",
                                  assessment_id=assessment_id,
                                  derivation_seq=derivation_seq) as obs:
        row = await _col_pipeline_runs().find_one(
            {"assessment_id": assessment_id, "derivation_seq": derivation_seq},
        )
        if not row:
            observability.increment("v3.replay.seq.not_found")
            obs["outcome"] = "not_found"
            raise HTTPException(
                status_code=404,
                detail={
                    "code": "no_pipeline_run_for_derivation_seq",
                    "assessment_id": assessment_id,
                    "derivation_seq": derivation_seq,
                },
            )
        try:
            _verify_or_fail(row)
        except HTTPException as e:
            code = (e.detail or {}).get("code", "unknown") if isinstance(e.detail, dict) else "unknown"
            observability.increment(f"v3.replay.seq.verify_fail.{code}")
            obs["outcome"] = "verify_fail"
            raise
        observability.increment("v3.replay.seq.served")
        obs["outcome"] = "served"
        return _row_to_response(row)
