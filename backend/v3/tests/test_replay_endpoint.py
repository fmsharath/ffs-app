"""Sprint 7 replay endpoint — fail-closed integrity verification.

Backward Compatible scaffold. No derivation logic. Tests the verify-before-
serve contract on all paths.
"""
from __future__ import annotations

import copy
from typing import Any

import pytest

from backend.v3.services import canonical_hash, runtime_hash
from backend.v3.routes.replay import _verify_or_fail, _row_to_response


def _good_row(assessment_id: str = "asmt-abc") -> dict[str, Any]:
    """Build a fully-valid pipeline_runs row for verification tests."""
    co = {
        "overall_ffq": {"status": "OK"},
        "score_band": "Solid",
        "pillar_scores": {"P1": 80, "P2": 70},
    }
    coh = canonical_hash.hash_canonical(co)
    rh = runtime_hash.compute_v1_0_0(
        manifest_sha="m" * 64,
        artifact_shas=["a" * 64],
        engine_versions=[("scoring_pipeline", "1.0.0")],
        canonical_outputs_hash=coh,
    )
    return {
        "assessment_id": assessment_id,
        "pipeline_run_id": "run-1",
        "derivation_seq": 1,
        "canonical_outputs": co,
        "canonical_outputs_hash": coh,
        "runtime_hash": rh,
        "runtime_hash_version": "1.0.0",
        "assessment_runtime_hash": "legacy_" + "0" * 58,
        "replay_fingerprint": "fp_" + "0" * 61,
        "contradiction_coverage": "executable_subset_only",
    }


class TestVerifyOrFail:
    def test_good_row_passes(self):
        # Returns None on success; raises on failure.
        assert _verify_or_fail(_good_row()) is None

    def test_missing_canonical_outputs_409(self):
        row = _good_row()
        del row["canonical_outputs"]
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        # FastAPI HTTPException
        assert getattr(exc.value, "status_code", None) == 409
        assert exc.value.detail["code"] == "pre_hash_infrastructure_row"
        assert "canonical_outputs" in exc.value.detail["missing_fields"]

    def test_missing_canonical_outputs_hash_409(self):
        row = _good_row()
        del row["canonical_outputs_hash"]
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 409

    def test_missing_runtime_hash_409(self):
        row = _good_row()
        del row["runtime_hash"]
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 409

    def test_missing_runtime_hash_version_409(self):
        row = _good_row()
        del row["runtime_hash_version"]
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 409

    def test_null_field_treated_as_missing(self):
        row = _good_row()
        row["canonical_outputs_hash"] = None
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 409

    def test_tampered_canonical_outputs_500(self):
        row = _good_row()
        row["canonical_outputs"] = copy.deepcopy(row["canonical_outputs"])
        row["canonical_outputs"]["overall_ffq"] = {"tampered": True}
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 500
        assert exc.value.detail["code"] == "canonical_outputs_integrity_violation"

    def test_tampered_hash_500(self):
        row = _good_row()
        row["canonical_outputs_hash"] = "f" * 64  # different hash
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 500
        assert exc.value.detail["code"] == "canonical_outputs_integrity_violation"

    def test_unknown_runtime_hash_version_500(self):
        row = _good_row()
        row["runtime_hash_version"] = "9.9.9"
        with pytest.raises(Exception) as exc:
            _verify_or_fail(row)
        assert exc.value.status_code == 500
        assert exc.value.detail["code"] == "runtime_hash_version_unsupported"


class TestRowToResponse:
    def test_response_emits_all_integrity_fields(self):
        row = _good_row()
        resp = _row_to_response(row)
        # Required for verifier round-trip
        assert resp.canonical_outputs == row["canonical_outputs"]
        assert resp.canonical_outputs_hash == row["canonical_outputs_hash"]
        assert resp.runtime_hash == row["runtime_hash"]
        assert resp.runtime_hash_version == row["runtime_hash_version"]
        # Provenance
        assert resp.assessment_id == row["assessment_id"]
        assert resp.derivation_seq == row["derivation_seq"]

    def test_response_round_trip_verifies(self):
        """Consumer pattern: read response, recompute canonical_outputs_hash,
        verify == stored, then verify runtime_hash under stored recipe version.
        """
        row = _good_row()
        resp = _row_to_response(row)
        # Consumer recomputes canonical_outputs_hash
        recomputed = canonical_hash.hash_canonical(resp.canonical_outputs)
        assert recomputed == resp.canonical_outputs_hash
        # Consumer verifies runtime_hash under stored version
        assert runtime_hash.verify(
            runtime_hash_version=resp.runtime_hash_version,
            expected=resp.runtime_hash,
            manifest_sha="m" * 64,
            artifact_shas=["a" * 64],
            engine_versions=[("scoring_pipeline", "1.0.0")],
            canonical_outputs_hash=resp.canonical_outputs_hash,
        )

    def test_response_legacy_fields_optional(self):
        row = _good_row()
        del row["replay_fingerprint"]
        del row["assessment_runtime_hash"]
        resp = _row_to_response(row)
        assert resp.replay_fingerprint is None
        assert resp.assessment_runtime_hash is None
