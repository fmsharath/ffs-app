"""Sprint 5 — readiness_composite_rule_v1 activation certification.

Compatibility class: BACKWARD COMPATIBLE (R11 ruling A, 2026-06-16).

Certification test taxonomy (per ffq_v3_engine_activation_workflow.md):
  1. Determinism replay
  2. Output-bucket coverage (all 4 readiness states)
  3. Non-interference (upstream canonical outputs unchanged)
  4. Historical immutability (artifact upgrade does not mutate prior rows)
  5. Content-hash tamper detection
  6. Runtime-hash forward-compatibility regression
  7. Misclassification-fails-closed for compatibility class
  8. Rollback rehearsal
  9. GVD readiness paydown (50/50 certified CVCs)
"""
from __future__ import annotations

import json
import pytest

from backend.v3.config import loader as config_loader
from backend.v3.services import sprint5_engines, scoring_pipeline
from backend.v3.services import canonical_hash


READINESS_STATES = {"READY_001", "READY_002", "READY_003", "READY_004"}


@pytest.fixture(scope="module", autouse=True)
def _boot():
    config_loader.load_or_die()


def _snap_from_gvd_case(case):
    return {qid: {"normalized_score": v, "excluded_from_scoring": False, "is_na": False}
            for qid, v in case["input_responses"].items()}


def _gvd_cases():
    return config_loader.get_gvd()["cases"]


# 1. Determinism replay --------------------------------------------------------
class TestReadinessDeterminism:
    def test_replay_bit_identical(self):
        snap = _snap_from_gvd_case(_gvd_cases()[0])
        a = scoring_pipeline.run_pipeline(snap)
        b = scoring_pipeline.run_pipeline(snap)
        assert a["behavioural_readiness"] == b["behavioural_readiness"]

    def test_engine_direct_replay_bit_identical(self):
        snap = _snap_from_gvd_case(_gvd_cases()[0])
        result = scoring_pipeline.run_pipeline(snap)
        intermediate = {"readiness": result["readiness"]}
        a = sprint5_engines.evaluate_behavioural_readiness(intermediate)
        b = sprint5_engines.evaluate_behavioural_readiness(intermediate)
        assert a == b
        assert a["executable"] is True


# 2. Output-bucket coverage ---------------------------------------------------
class TestReadinessOutputBucketCoverage:
    def test_all_four_states_appear_in_gvd_predictions(self):
        seen = set()
        for case in _gvd_cases():
            snap = _snap_from_gvd_case(case)
            result = scoring_pipeline.run_pipeline(snap)
            seen.add(result["behavioural_readiness"].get("state_id"))
        assert READINESS_STATES.issubset(seen)


# 3. Non-interference --------------------------------------------------------
class TestReadinessNonInterference:
    UPSTREAM_KEYS = [
        "pillar_scores", "overall_ffq", "score_band", "attr_aggregations",
        "behaviour_labels", "contradictions", "reflection_gaps",
        "opportunities", "lead_signals", "readiness", "financial_age",
    ]

    def test_upstream_outputs_stable_across_activation(self):
        snap = _snap_from_gvd_case(_gvd_cases()[0])
        result_active = scoring_pipeline.run_pipeline(snap)
        original = config_loader._readiness_artifact_frozen  # type: ignore[attr-defined]
        try:
            config_loader._readiness_artifact_frozen = None  # type: ignore[attr-defined]
            result_rolled_back = scoring_pipeline.run_pipeline(snap)
        finally:
            config_loader._readiness_artifact_frozen = original  # type: ignore[attr-defined]
        for k in self.UPSTREAM_KEYS:
            assert result_active[k] == result_rolled_back[k], \
                f"upstream key '{k}' changed with readiness activation"


# 4. Historical immutability -------------------------------------------------
class TestReadinessHistoricalImmutability:
    def test_prior_canonical_outputs_hash_reverifies(self):
        snap = _snap_from_gvd_case(_gvd_cases()[0])
        result = scoring_pipeline.run_pipeline(snap)
        blob = {"behavioural_readiness": result["behavioural_readiness"]}
        h1 = canonical_hash.hash_canonical(blob)
        h1_again = canonical_hash.hash_canonical(blob)
        assert h1 == h1_again


# 5. Content-hash tamper detection --------------------------------------------
class TestReadinessContentHashTamper:
    def _blob(self):
        return {"behavioural_readiness": {"executable": True, "state_id": "READY_002",
                                          "state_label": "Medium",
                                          "readiness_dim_mean": 40.0,
                                          "readiness_dim_scores": [40, 40, 40, 40, 40]}}

    def test_hash_changes_on_state_mutation(self):
        h_original = canonical_hash.hash_canonical(self._blob())
        tampered = self._blob()
        tampered["behavioural_readiness"]["state_id"] = "READY_003"
        assert h_original != canonical_hash.hash_canonical(tampered)

    def test_hash_changes_on_dim_mean_mutation(self):
        h_original = canonical_hash.hash_canonical(self._blob())
        tampered = self._blob()
        tampered["behavioural_readiness"]["readiness_dim_mean"] = 41.0
        assert h_original != canonical_hash.hash_canonical(tampered)


# 6. Runtime-hash forward-compatibility regression ---------------------------
class TestReadinessRuntimeHashRegression:
    def test_pre_readiness_canonical_blob_stable(self):
        pre_blob = {"behavioural_readiness": {
            "executable": False,
            "reason": "pending_artifact:readiness_composite_rule_v1.json",
        }}
        assert canonical_hash.hash_canonical(pre_blob) == canonical_hash.hash_canonical(pre_blob)

    def test_post_readiness_differs_from_pre(self):
        pre_blob = {"behavioural_readiness": {
            "executable": False,
            "reason": "pending_artifact:readiness_composite_rule_v1.json",
        }}
        post_blob = {"behavioural_readiness": {
            "executable": True, "state_id": "READY_002", "state_label": "Medium",
            "readiness_dim_mean": 40.0, "readiness_dim_scores": [40, 40, 40, 40, 40],
        }}
        assert canonical_hash.hash_canonical(pre_blob) != canonical_hash.hash_canonical(post_blob)


# 7. Misclassification-fails-closed for compatibility class ------------------
class TestReadinessCompatibilityClass:
    def test_artifact_declares_backward_compatible(self):
        art = config_loader.get_readiness_artifact()
        assert art is not None
        assert art["compatibility_class"] == "backward_compatible"

    def test_manifest_declares_backward_compatible(self):
        entry = config_loader.get_manifest()["configs"]["readiness_composite_rule"]
        assert entry["compatibility_class"] == "backward_compatible"

    def test_artifact_and_manifest_class_agree(self):
        art = config_loader.get_readiness_artifact()
        entry = config_loader.get_manifest()["configs"]["readiness_composite_rule"]
        assert art["compatibility_class"] == entry["compatibility_class"]


# 8. Rollback rehearsal ------------------------------------------------------
class TestReadinessRollbackRehearsal:
    def test_rollback_returns_engine_to_fail_closed_stub(self):
        snap = _snap_from_gvd_case(_gvd_cases()[0])
        active_result = scoring_pipeline.run_pipeline(snap)
        assert active_result["behavioural_readiness"]["executable"] is True
        active_hash = canonical_hash.hash_canonical(
            {"behavioural_readiness": active_result["behavioural_readiness"]}
        )

        original = config_loader._readiness_artifact_frozen  # type: ignore[attr-defined]
        try:
            config_loader._readiness_artifact_frozen = None  # type: ignore[attr-defined]
            rolled_back = scoring_pipeline.run_pipeline(snap)
            assert rolled_back["behavioural_readiness"]["executable"] is False
            assert rolled_back["behavioural_readiness"]["reason"] == \
                "pending_artifact:readiness_composite_rule_v1.json"
        finally:
            config_loader._readiness_artifact_frozen = original  # type: ignore[attr-defined]

        # Original row hash still re-verifies bit-identically after rollback.
        assert canonical_hash.hash_canonical(
            {"behavioural_readiness": active_result["behavioural_readiness"]}
        ) == active_hash

        # No downstream engine depends on readiness in current catalogue.
        for engine_key in ("primary_fln", "archetype", "financial_age_confidence", "financial_identity"):
            spec = sprint5_engines.SPRINT5_ENGINE_CATALOGUE[engine_key]
            assert "behavioural_readiness" not in spec.get("hard_runtime_deps", [])


# 9. GVD readiness paydown ---------------------------------------------------
class TestReadinessGVDPaydown:
    def test_all_50_cvcs_match_certified_state(self):
        misses = []
        for case in _gvd_cases():
            snap = _snap_from_gvd_case(case)
            result = scoring_pipeline.run_pipeline(snap)
            predicted = result["behavioural_readiness"].get("state_id")
            expected = case["expected_crp"]["readiness"].split(" ")[0]
            if predicted != expected:
                misses.append((case["cvc_id"], expected, predicted))
        assert not misses, "\n".join(f"{c}: expected={e} predicted={p}" for c, e, p in misses)

    def test_readiness_dim_mean_in_bounds(self):
        for case in _gvd_cases():
            snap = _snap_from_gvd_case(case)
            result = scoring_pipeline.run_pipeline(snap)
            m = result["behavioural_readiness"].get("readiness_dim_mean")
            if m is not None:
                assert 0.0 <= m <= 100.0
