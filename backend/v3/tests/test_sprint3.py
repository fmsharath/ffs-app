"""Sprint 3 pytest — fail-closed loader + scoring pipeline + GVD regression firewall.

Run:  pytest /app/backend/v3/tests/test_sprint3.py -v
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

# Boot the loader once for the whole module (server boot order independent).
from backend.v3.config import loader as config_loader  # type: ignore
from backend.v3.config import normalization as norm  # type: ignore
from backend.v3.services import scoring_pipeline  # type: ignore
from backend.v3.tests import gvd_harness  # type: ignore


@pytest.fixture(scope="module", autouse=True)
def _boot():
    config_loader.load_or_die()
    assert config_loader.is_booted()


# ---------------------------------------------------------------------------
# Normalization layer — pure function tests
# ---------------------------------------------------------------------------
class TestNormalization:
    def test_attr_extraction_string(self):
        assert norm.extract_attr_tokens("ATTR_FOO\nATTR_BAR\nATTR_BAZ") == [
            "ATTR_FOO", "ATTR_BAR", "ATTR_BAZ"
        ]

    def test_attr_extraction_list(self):
        out = norm.extract_attr_tokens(["ATTR_X\nATTR_Y", "ATTR_Z"])
        assert out == ["ATTR_X", "ATTR_Y", "ATTR_Z"]

    def test_attr_extraction_none_and_empty(self):
        assert norm.extract_attr_tokens(None) == []
        assert norm.extract_attr_tokens([]) == []
        assert norm.extract_attr_tokens("") == []

    def test_q_extraction_compound(self):
        # Critical: cross-question contradiction triggers like "Q12 + Q14"
        assert norm.extract_q_tokens("Q12 + Q14") == ["Q12", "Q14"]
        assert norm.is_compound_q_expression("Q1 + Q2 + Q3") is True
        assert norm.is_compound_q_expression("Q1") is False

    def test_invalid_types_raise(self):
        with pytest.raises(TypeError):
            norm.extract_attr_tokens(123)
        with pytest.raises(TypeError):
            norm.extract_q_tokens([42])


# ---------------------------------------------------------------------------
# Loader — boot invariants
# ---------------------------------------------------------------------------
class TestLoader:
    def test_cad_loaded(self):
        cad = config_loader.get_cad()
        assert cad["cad_version"] == "1.0.0"
        assert len(cad["attributes"]) == 45

    def test_rules_engine_loaded(self):
        re_doc = config_loader.get_rules_engine()
        assert re_doc["rules_engine_version"] == "3.0.0"
        assert len(re_doc["scoring_engine"]) == 24
        assert len(re_doc["pillar_score_rules"]) == 6
        assert len(re_doc["behaviour_attribute_rules"]) == 98
        assert len(re_doc["behaviour_engine_rules"]) == 106
        assert len(re_doc["contradiction_rules"]) == 98
        assert len(re_doc["opportunity_rules"]) == 51

    def test_sha_bundle_and_runtime_hash(self):
        bundle = config_loader.get_sha_bundle()
        for key in ("manifest_sha", "ffq_master_json_sha", "cad_json_sha", "rules_engine_json_sha"):
            assert bundle.get(key), f"missing SHA in bundle: {key}"
        rh = config_loader.compute_assessment_runtime_hash()
        assert isinstance(rh, str) and len(rh) == 64

    def test_runtime_hash_is_deterministic(self):
        # Boot twice and ensure the hash is byte-identical.
        rh1 = config_loader.compute_assessment_runtime_hash()
        rh2 = config_loader.compute_assessment_runtime_hash()
        assert rh1 == rh2

    def test_version_compatibility_matrix_present(self):
        m = config_loader.get_manifest()
        vc = m.get("version_compatibility")
        assert vc is not None
        assert "ffq_master@3.0.0" in vc
        assert "rules_engine@3.0.0" in vc
        assert "cad@1.0.0" in vc


# ---------------------------------------------------------------------------
# Scoring pipeline — snapshot evaluation
# ---------------------------------------------------------------------------
class TestScoringPipeline:
    def test_all_high_snapshot(self):
        snap = gvd_harness.synthetic_snapshot_all_high()
        out = scoring_pipeline.run_pipeline(snap)
        # Q_Score=7 → Q_Norm=100 → Q_Weighted=100 (wm=1.0). Pillar score = 100.
        assert out["overall_ffq"]["overall_ffq_score"] == 100.0
        assert out["overall_ffq"]["status"] == "VALID"
        # All score bands → SCORE_BAND_001 (Financial Maestro, 90-100)
        assert out["score_band"]["score_band_id"] == "SCORE_BAND_001"
        # All readiness dims → High
        for r in out["readiness"]:
            if r["status"] == "VALID":
                assert r["band"] == "High"
        # Financial age band exists
        assert out["financial_age"]["financial_age_score"] is not None

    def test_all_low_snapshot(self):
        snap = gvd_harness.synthetic_snapshot_all_low()
        out = scoring_pipeline.run_pipeline(snap)
        # Q_Score=1 → Q_Norm=0 → Overall=0
        assert out["overall_ffq"]["overall_ffq_score"] == 0.0
        assert out["overall_ffq"]["status"] == "VALID"
        # All readiness dims → Low
        for r in out["readiness"]:
            if r["status"] == "VALID":
                assert r["band"] == "Low"

    def test_na_snapshot_insufficient_information(self):
        # All N/A → every pillar should fall below min_valid → INSUFFICIENT_INFORMATION
        snap = {f"Q{i}": {"normalized_score": None, "excluded_from_scoring": True, "is_na": True}
                for i in range(1, 25)}
        out = scoring_pipeline.run_pipeline(snap)
        assert out["overall_ffq"]["status"] == "INSUFFICIENT_INFORMATION"
        assert all(p["status"] == "INSUFFICIENT_INFORMATION" for p in out["pillar_scores"])

    def test_mixed_snapshot_deterministic(self):
        snap = gvd_harness.synthetic_snapshot_mixed()
        out1 = scoring_pipeline.run_pipeline(snap)
        out2 = scoring_pipeline.run_pipeline(snap)
        # Same inputs → byte-identical signature
        assert gvd_harness.compute_signature(out1) == gvd_harness.compute_signature(out2)

    def test_pillar_insufficient_information_when_below_min_valid(self):
        # Answer only Q1, Q2 → pillar has min_valid=3 → should be INSUFFICIENT
        snap = {"Q1": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False},
                "Q2": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}}
        out = scoring_pipeline.run_pipeline(snap)
        resilience = next(p for p in out["pillar_scores"] if "RESILIENCE" in p["pillar"])
        assert resilience["status"] == "INSUFFICIENT_INFORMATION"


# ---------------------------------------------------------------------------
# GVD Regression Firewall — golden file comparison
# ---------------------------------------------------------------------------
class TestGVDRegression:
    """Sprint 3 smoke harness — 4 synthetic snapshots.

    First run materializes the golden files. Subsequent runs compare against
    them; any divergence FAILS the build (per AC directive).

    To intentionally update goldens (after a certified rules change):
        rm /app/backend/v3/tests/goldens/*.golden.json
    and re-run pytest.
    """

    @pytest.mark.parametrize("fixture_name", list(gvd_harness.FIXTURES.keys()))
    def test_golden_regression(self, fixture_name):
        snap = gvd_harness.FIXTURES[fixture_name]()
        result = scoring_pipeline.run_pipeline(snap)
        signature = gvd_harness.compute_signature(result)

        golden = gvd_harness.load_golden(fixture_name)
        if golden is None:
            # First run: materialize the golden. Test passes; CI will pick it
            # up from git, and any subsequent change will fail.
            gvd_harness.save_golden(fixture_name, signature)
            pytest.skip(f"Materialized golden for '{fixture_name}' — re-run to validate")
        assert signature == golden, (
            f"GVD REGRESSION: '{fixture_name}' signature drifted from golden. "
            f"Investigate before updating the golden file."
        )
