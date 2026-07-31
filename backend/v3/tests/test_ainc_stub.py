"""AINC route contract — Sprint 6 executable scaffold.

Verifies the route-level contract:
  - Engine version stamp
  - Executable flag when Sprint 3 + Sprint 5 readiness are active
  - Block plumbing to the deterministic renderer
  - Integrity envelope propagation

Detailed renderer coverage lives in test_ainc_renderer.py.
"""
from __future__ import annotations

from typing import Any

from backend.v3.services import canonical_hash, runtime_hash
from backend.v3.routes.ainc import (
    _build_narrative,
    AINC_ENGINE_VERSION,
    AINC_PENDING_REASON,
)
from backend.v3.services import ainc_renderer


def _row(canonical_outputs: dict[str, Any]) -> dict[str, Any]:
    coh = canonical_hash.hash_canonical(canonical_outputs)
    rh = runtime_hash.compute_v1_0_0(
        manifest_sha="m" * 64, artifact_shas=["a" * 64],
        engine_versions=[("scoring_pipeline", "1.0.0")],
        canonical_outputs_hash=coh,
    )
    return {
        "assessment_id": "asmt-ainc-1",
        "pipeline_run_id": "run-ainc-1",
        "derivation_seq": 1,
        "canonical_outputs": canonical_outputs,
        "canonical_outputs_hash": coh,
        "runtime_hash": rh,
        "runtime_hash_version": "1.0.0",
    }


def _all_stub_canonical_outputs() -> dict[str, Any]:
    """Canonical outputs where NO engine renders — all Sprint 5 stubs."""
    return {
        "overall_ffq":              {"status": "INSUFFICIENT_INFORMATION"},
        "pillar_scores":            [],
        "financial_age":            {"status": "INSUFFICIENT_INFORMATION"},
        "behavioural_readiness":    {"executable": False, "reason": "pending_artifact:x"},
        "financial_identity":       {"executable": False, "reason": "pending_artifact:x"},
        "archetype":                {"executable": False, "reason": "pending_artifact:x"},
        "primary_fln":              {"executable": False, "reason": "pending_artifact:x"},
        "financial_age_confidence": {"executable": False, "reason": "pending_artifact:x"},
    }


class TestAincScaffoldContract:
    def test_engine_version_current(self):
        # 0.1.0-scaffold: deterministic renderer for currently-certified engines.
        assert AINC_ENGINE_VERSION == "0.1.0-scaffold"

    def test_pending_reason_is_locked(self):
        assert AINC_PENDING_REASON == "pending_artifact:narrative_spec"

    def test_executable_when_at_least_one_block_renders(self):
        # Even minimal Sprint 3 output (overall_ffq VALID) is enough to
        # produce an executable narrative.
        co = {
            "overall_ffq": {"status": "VALID", "overall_ffq_score": 42.0,
                            "valid_pillar_count": 6, "total_pillar_count": 6},
            "pillar_scores": [],
            "financial_age": {"status": "INSUFFICIENT_INFORMATION"},
        }
        resp = _build_narrative(_row(co))
        assert resp.executable is True
        assert resp.reason is None

    def test_fail_closed_when_no_block_renders(self):
        resp = _build_narrative(_row(_all_stub_canonical_outputs()))
        assert resp.executable is False
        assert resp.reason == AINC_PENDING_REASON
        for block in resp.blocks:
            assert block.prose is None
            assert block.pending_reason is not None

    def test_block_taxonomy_matches_renderer_order(self):
        resp = _build_narrative(_row(_all_stub_canonical_outputs()))
        keys = [b.block_key for b in resp.blocks]
        assert keys == list(ainc_renderer.BLOCK_ORDER)

    def test_block_canonical_output_keys_match_renderer_spec(self):
        resp = _build_narrative(_row(_all_stub_canonical_outputs()))
        for b in resp.blocks:
            spec = ainc_renderer.BLOCK_SPECS[b.block_key]
            assert b.canonical_output_keys == list(spec["canonical_output_keys"])

    def test_integrity_envelope_propagated(self):
        row = _row(_all_stub_canonical_outputs())
        resp = _build_narrative(row)
        assert resp.canonical_outputs_hash == row["canonical_outputs_hash"]
        assert resp.runtime_hash == row["runtime_hash"]
        assert resp.runtime_hash_version == row["runtime_hash_version"]

    def test_stub_engines_never_produce_prose(self):
        """Even under a rich synthetic canonical_outputs blob, stub-gated
        blocks MUST return pending_reason and never invent prose.
        """
        co = {
            "overall_ffq": {"status": "INSUFFICIENT_INFORMATION"},
            "primary_fln": {"executable": False,
                            "reason": "pending_artifact:reflection_gap_fln_mapping_v1.json"},
            "financial_identity": {"executable": False, "reason": "pending_artifact:x"},
            "archetype": {"executable": False, "reason": "pending_artifact:x"},
            "financial_age_confidence": {"executable": False, "reason": "pending_artifact:x"},
        }
        resp = _build_narrative(_row(co))
        stub_gated = {"opening_identity", "primary_fln", "growth_edges", "age_confidence"}
        for b in resp.blocks:
            if b.block_key in stub_gated:
                assert b.prose is None
                assert b.pending_reason is not None
