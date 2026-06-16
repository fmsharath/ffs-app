"""AINC narrative engine scaffold — fail-closed contract."""
from __future__ import annotations

from typing import Any

from backend.v3.services import canonical_hash, runtime_hash
from backend.v3.routes.ainc import (
    _build_narrative,
    _NARRATIVE_BLOCKS,
    AINC_ENGINE_VERSION,
    AINC_PENDING_REASON,
)


def _row() -> dict[str, Any]:
    co = {"overall_ffq": {"status": "OK"}, "score_band": "Solid"}
    coh = canonical_hash.hash_canonical(co)
    rh = runtime_hash.compute_v1_0_0(
        manifest_sha="m" * 64, artifact_shas=["a" * 64],
        engine_versions=[("scoring_pipeline", "1.0.0")],
        canonical_outputs_hash=coh,
    )
    return {
        "assessment_id": "asmt-ainc-1",
        "pipeline_run_id": "run-ainc-1",
        "derivation_seq": 1,
        "canonical_outputs": co,
        "canonical_outputs_hash": coh,
        "runtime_hash": rh,
        "runtime_hash_version": "1.0.0",
    }


class TestAincStubContract:
    def test_engine_version_is_stub(self):
        # Anti-drift: AINC remains 0.0.0-stub until certified narrative
        # spec activates it via governance.
        assert AINC_ENGINE_VERSION == "0.0.0-stub"

    def test_pending_reason_is_locked(self):
        assert AINC_PENDING_REASON == "pending_artifact:narrative_spec"

    def test_every_block_is_fail_closed(self):
        resp = _build_narrative(_row())
        assert resp.executable is False
        assert resp.reason == AINC_PENDING_REASON
        for block in resp.blocks:
            assert block.prose is None, f"block {block.block_key} emitted prose pre-activation"
            assert block.pending_reason == AINC_PENDING_REASON

    def test_block_taxonomy_locked(self):
        """The block taxonomy is part of the governance contract — the
        narrative-spec author maps prose against these block_keys."""
        keys_in_taxonomy = [k for k, _ in _NARRATIVE_BLOCKS]
        assert keys_in_taxonomy == [
            "opening", "age_and_readiness", "strengths",
            "growth_edges", "primary_fln", "opportunities", "closing",
        ]

    def test_block_canonical_output_keys_present(self):
        """Each block declares which canonical_outputs it verbalises. This
        mapping is the contract between AINC and the rules engine — any
        change requires governance approval."""
        expected = {
            "opening": ["financial_identity", "archetype", "overall_ffq"],
            "age_and_readiness": ["financial_age", "financial_age_confidence",
                                 "readiness", "behavioural_readiness"],
            "strengths": ["pillar_scores", "score_band"],
            "growth_edges": ["contradictions", "reflection_gaps"],
            "primary_fln": ["primary_fln"],
            "opportunities": ["opportunities"],
            "closing": ["lead_signals"],
        }
        resp = _build_narrative(_row())
        actual = {b.block_key: b.canonical_output_keys for b in resp.blocks}
        assert actual == expected

    def test_integrity_envelope_propagated(self):
        row = _row()
        resp = _build_narrative(row)
        assert resp.canonical_outputs_hash == row["canonical_outputs_hash"]
        assert resp.runtime_hash == row["runtime_hash"]
        assert resp.runtime_hash_version == row["runtime_hash_version"]

    def test_no_prose_substitution_under_any_input(self):
        """Even with rich canonical_outputs available, the stub MUST NOT
        emit any prose. This guards against accidental LLM/heuristic
        activation before the certified spec lands."""
        row = _row()
        # Pretend Sprint 5 activated and produced rich outputs
        row["canonical_outputs"] = {
            "overall_ffq": {"status": "OK"},
            "financial_identity": "The Disciplined Builder",
            "archetype": "Growth Steward",
            "financial_age": 38,
        }
        # Regenerate hash to satisfy integrity
        row["canonical_outputs_hash"] = canonical_hash.hash_canonical(row["canonical_outputs"])
        resp = _build_narrative(row)
        for block in resp.blocks:
            assert block.prose is None, "stub leaked prose given rich inputs"
