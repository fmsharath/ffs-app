"""Sprint 7 — Admin integrity-audit endpoint (governed; Backward Compatible).

Sweeps `v3_pipeline_runs` and verifies the content-addressable integrity of
every row. Read-only. No mutation. No derivation logic.

Use cases:
- Forensic verification after a suspected tamper event
- Pre-deployment health check
- Periodic background audit (cron / scheduled call)

Returns:
- counts by status: verified / pre_hash_infrastructure / integrity_violation /
  runtime_hash_version_unsupported
- per-row outcomes for violation rows (capped, paginated)
"""
from __future__ import annotations

import logging
import os
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Query
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel

from ..security import require_admin
from ..services import canonical_hash, runtime_hash, observability

_log = logging.getLogger("ffq.v3.admin")

router = APIRouter(tags=["v3-admin"], dependencies=[Depends(require_admin)])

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


RowStatus = Literal[
    "verified",
    "pre_hash_infrastructure",
    "canonical_outputs_integrity_violation",
    "runtime_hash_version_unsupported",
]


def _classify_row(row: dict[str, Any]) -> RowStatus:
    """Pure classifier — no I/O, no mutation."""
    required = ("canonical_outputs", "canonical_outputs_hash",
                "runtime_hash", "runtime_hash_version")
    if any(row.get(k) is None for k in required):
        return "pre_hash_infrastructure"

    if canonical_hash.hash_canonical(row["canonical_outputs"]) != row["canonical_outputs_hash"]:
        return "canonical_outputs_integrity_violation"

    if row["runtime_hash_version"] not in runtime_hash._RECIPES:
        return "runtime_hash_version_unsupported"

    return "verified"


class RowOutcome(BaseModel):
    assessment_id: str
    pipeline_run_id: str
    derivation_seq: int
    status: RowStatus


class IntegrityAuditResponse(BaseModel):
    total_rows: int
    counts: dict[str, int]
    # Per-row outcomes only for non-verified rows (verified rows omitted to
    # keep response small). Capped at `limit`.
    issues: list[RowOutcome]
    truncated: bool


@router.get(
    "/admin/integrity-audit",
    response_model=IntegrityAuditResponse,
    summary="Sweep v3_pipeline_runs and report integrity status of every row",
)
async def integrity_audit(
    limit: int = Query(default=100, ge=1, le=1000,
                       description="Maximum non-verified rows to include in response"),
) -> IntegrityAuditResponse:
    """Verify the integrity of every persisted pipeline_run.

    Read-only. Does NOT mutate, repair, or upgrade rows. A separate governed
    process (re-finalisation under the current schema) is required to
    upgrade pre-hash-infrastructure rows. There is no auto-repair path for
    integrity_violation rows — these MUST be investigated forensically.
    """
    counts: dict[str, int] = {
        "verified": 0,
        "pre_hash_infrastructure": 0,
        "canonical_outputs_integrity_violation": 0,
        "runtime_hash_version_unsupported": 0,
    }
    issues: list[RowOutcome] = []
    truncated = False
    total = 0

    with observability.time_block("v3.admin.integrity_audit_ms") as obs:
        cursor = _col_pipeline_runs().find({}, projection=None)
        async for row in cursor:
            total += 1
            status = _classify_row(row)
            counts[status] += 1
            if status != "verified":
                if len(issues) < limit:
                    issues.append(RowOutcome(
                        assessment_id=row.get("assessment_id", "<missing>"),
                        pipeline_run_id=row.get("pipeline_run_id", "<missing>"),
                        derivation_seq=row.get("derivation_seq", -1),
                        status=status,
                    ))
                else:
                    truncated = True
        obs["total_rows"] = total
        obs["verified"] = counts["verified"]
        obs["non_verified"] = total - counts["verified"]
        observability.increment("v3.admin.integrity_audit.runs")

    return IntegrityAuditResponse(
        total_rows=total,
        counts=counts,
        issues=issues,
        truncated=truncated,
    )


class ObservabilityResponse(BaseModel):
    counters: dict[str, int]
    histograms: dict[str, dict[str, float]]


@router.get(
    "/admin/observability",
    response_model=ObservabilityResponse,
    summary="Read-only snapshot of in-process counters + timing histograms",
)
async def observability_snapshot() -> ObservabilityResponse:
    """Returns a snapshot of counters and timing histograms maintained by
    the route-layer instrumentation.

    Read-only. Diagnostic only. These metrics MUST NEVER be inputs to any
    canonical output. The behavioural pipeline is pure and deterministic;
    observability data is collected for operators, not for the engines.
    """
    return ObservabilityResponse(
        counters=observability.counters_snapshot(),
        histograms=observability.histograms_snapshot(),
    )
