"""Pure integrity-verifier helpers used by route consumers.

Extracted from `routes/replay.py` so tests can exercise the fail-closed
verification logic without instantiating a Mongo client (the route module
opens a connection at import time).

No I/O. No mutation. Read-only verification.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import HTTPException

from . import canonical_hash, runtime_hash

_log = logging.getLogger("ffq.v3.integrity")


REQUIRED_INTEGRITY_FIELDS: tuple[str, ...] = (
    "canonical_outputs",
    "canonical_outputs_hash",
    "runtime_hash",
    "runtime_hash_version",
)


def verify_pipeline_run_or_fail(row: dict[str, Any]) -> None:
    """Fail-closed verification of a `v3_pipeline_runs` row.

    Raises:
        HTTPException(409) — `pre_hash_infrastructure_row` if required hash
            fields are missing or null.
        HTTPException(500) — `canonical_outputs_integrity_violation` if the
            stored `canonical_outputs` does not hash to the persisted
            `canonical_outputs_hash`.
        HTTPException(500) — `runtime_hash_version_unsupported` if the
            stored recipe version is not implemented by this runtime.

    Returns None on full verification.
    """
    missing = [k for k in REQUIRED_INTEGRITY_FIELDS if k not in row or row[k] is None]
    if missing:
        _log.warning(
            "pre_hash_infrastructure_row: assessment_id=%s missing=%s",
            row.get("assessment_id"), missing,
        )
        raise HTTPException(
            status_code=409,
            detail={
                "code": "pre_hash_infrastructure_row",
                "missing_fields": missing,
                "remediation": "row predates hash infrastructure; re-finalise to upgrade",
            },
        )

    recomputed = canonical_hash.hash_canonical(row["canonical_outputs"])
    if recomputed != row["canonical_outputs_hash"]:
        _log.error(
            "canonical_outputs_integrity_violation: assessment_id=%s "
            "stored=%s recomputed=%s",
            row.get("assessment_id"), row["canonical_outputs_hash"], recomputed,
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "canonical_outputs_integrity_violation",
                "assessment_id": row.get("assessment_id"),
                "pipeline_run_id": row.get("pipeline_run_id"),
            },
        )

    if row["runtime_hash_version"] not in runtime_hash._RECIPES:
        _log.error(
            "runtime_hash_version_unsupported: assessment_id=%s version=%s",
            row.get("assessment_id"), row["runtime_hash_version"],
        )
        raise HTTPException(
            status_code=500,
            detail={
                "code": "runtime_hash_version_unsupported",
                "runtime_hash_version": row["runtime_hash_version"],
            },
        )
