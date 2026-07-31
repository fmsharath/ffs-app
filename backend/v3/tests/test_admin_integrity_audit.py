"""Admin integrity-audit endpoint — pure classifier tests."""
from __future__ import annotations

import copy
from typing import Any

from backend.v3.services import canonical_hash, runtime_hash
from backend.v3.routes.admin import _classify_row


def _row(assessment_id: str = "asmt-1") -> dict[str, Any]:
    co = {"overall_ffq": {"status": "OK"}, "score_band": "Solid"}
    coh = canonical_hash.hash_canonical(co)
    rh = runtime_hash.compute_v1_0_0(
        manifest_sha="m" * 64,
        artifact_shas=["a" * 64],
        engine_versions=[("scoring_pipeline", "1.0.0")],
        canonical_outputs_hash=coh,
    )
    return {
        "assessment_id": assessment_id,
        "pipeline_run_id": "run-" + assessment_id,
        "derivation_seq": 1,
        "canonical_outputs": co,
        "canonical_outputs_hash": coh,
        "runtime_hash": rh,
        "runtime_hash_version": "1.0.0",
    }


class TestClassifyRow:
    def test_good_row_is_verified(self):
        assert _classify_row(_row()) == "verified"

    def test_missing_canonical_outputs_is_pre_hash(self):
        r = _row()
        r["canonical_outputs"] = None
        assert _classify_row(r) == "pre_hash_infrastructure"

    def test_missing_hash_field_is_pre_hash(self):
        r = _row()
        del r["canonical_outputs_hash"]
        # `.get()` returns None for missing, triggers pre_hash branch
        assert _classify_row(r) == "pre_hash_infrastructure"

    def test_tampered_canonical_outputs_is_violation(self):
        r = _row()
        r["canonical_outputs"] = copy.deepcopy(r["canonical_outputs"])
        r["canonical_outputs"]["overall_ffq"] = {"tampered": True}
        assert _classify_row(r) == "canonical_outputs_integrity_violation"

    def test_unknown_version_is_unsupported(self):
        r = _row()
        r["runtime_hash_version"] = "9.9.9"
        assert _classify_row(r) == "runtime_hash_version_unsupported"

    def test_pre_hash_takes_precedence_over_violation(self):
        """If hash field is missing, that's the diagnostic — we don't compute
        a tampered-hash result against a non-existent stored hash."""
        r = _row()
        r["canonical_outputs_hash"] = None
        # canonical_outputs is intact; we shouldn't reach the violation check.
        assert _classify_row(r) == "pre_hash_infrastructure"

    def test_violation_takes_precedence_over_unsupported_version(self):
        """If canonical_outputs is tampered AND version is unknown, the
        tamper diagnosis fires first — content integrity is the higher
        priority signal."""
        r = _row()
        r["canonical_outputs"] = copy.deepcopy(r["canonical_outputs"])
        r["canonical_outputs"]["overall_ffq"] = {"tampered": True}
        r["runtime_hash_version"] = "9.9.9"
        assert _classify_row(r) == "canonical_outputs_integrity_violation"
