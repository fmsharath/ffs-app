"""Sprint 3 pytest — fail-closed loader + scoring pipeline + GVD regression firewall.

Sprint 3 Upgrade:
  - Replaced 4 synthetic goldens with the 50 certified GVD CVCs.
  - Added Canonical Replay invariant (byte-identical fingerprint on re-run).
  - Soft-skip unit tests retained for parser + boot invariants.

Run:  pytest /app/backend/v3/tests/test_sprint3.py -v
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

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

    def test_gvd_loaded(self):
        g = config_loader.get_gvd()
        assert g["version"] == "v1.0"
        assert g["case_count"] == 50
        assert len(g["cases"]) == 50

    def test_sha_bundle_has_gvd(self):
        bundle = config_loader.get_sha_bundle()
        for key in ("manifest_sha", "ffq_master_json_sha", "cad_json_sha",
                    "rules_engine_json_sha", "gvd_json_sha"):
            assert bundle.get(key), f"missing SHA in bundle: {key}"

    def test_runtime_hash_is_deterministic(self):
        rh1 = config_loader.compute_assessment_runtime_hash()
        rh2 = config_loader.compute_assessment_runtime_hash()
        assert rh1 == rh2 and len(rh1) == 64

    def test_version_compatibility_matrix(self):
        vc = config_loader.get_manifest().get("version_compatibility")
        assert vc is not None
        for key in ("ffq_master@3.0.0", "rules_engine@3.0.0", "cad@1.0.0", "gvd@1.0.0"):
            assert key in vc, f"missing matrix entry: {key}"


# ---------------------------------------------------------------------------
# Scoring pipeline — snapshot evaluation invariants
# ---------------------------------------------------------------------------
class TestScoringPipeline:
    def test_all_high_snapshot(self):
        snap = gvd_harness.synthetic_snapshot_all_high()
        out = scoring_pipeline.run_pipeline(snap)
        assert out["overall_ffq"]["overall_ffq_score"] == 100.0
        assert out["score_band"]["score_band_id"] == "SCORE_BAND_001"

    def test_all_low_snapshot(self):
        snap = gvd_harness.synthetic_snapshot_all_low()
        out = scoring_pipeline.run_pipeline(snap)
        assert out["overall_ffq"]["overall_ffq_score"] == 0.0

    def test_na_snapshot_insufficient_information(self):
        snap = {f"Q{i}": {"normalized_score": None, "excluded_from_scoring": True, "is_na": True}
                for i in range(1, 25)}
        out = scoring_pipeline.run_pipeline(snap)
        assert out["overall_ffq"]["status"] == "INSUFFICIENT_INFORMATION"

    def test_pillar_insufficient_when_below_min_valid(self):
        snap = {"Q1": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False},
                "Q2": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}}
        out = scoring_pipeline.run_pipeline(snap)
        resilience = next(p for p in out["pillar_scores"] if "RESILIENCE" in p["pillar"])
        assert resilience["status"] == "INSUFFICIENT_INFORMATION"


# ---------------------------------------------------------------------------
# Canonical Replay invariant (AC directive)
# ---------------------------------------------------------------------------
class TestCanonicalReplay:
    """Per AC directive: running the pipeline twice on the same snapshot must
    produce a byte-identical replay_fingerprint. No randomness, no ordering
    dependence, no timestamp leakage.
    """

    def test_replay_fingerprint_deterministic_mixed(self):
        snap = gvd_harness.synthetic_snapshot_mixed()
        a = scoring_pipeline.run_pipeline(snap)
        b = scoring_pipeline.run_pipeline(snap)
        assert a["replay_fingerprint"] == b["replay_fingerprint"]
        assert len(a["replay_fingerprint"]) == 64

    def test_replay_fingerprint_deterministic_gvd_case(self):
        g = config_loader.get_gvd()
        snap = gvd_harness.gvd_case_to_responses(g["cases"][0])
        a = scoring_pipeline.run_pipeline(snap)
        b = scoring_pipeline.run_pipeline(snap)
        assert a["replay_fingerprint"] == b["replay_fingerprint"]

    def test_different_inputs_different_fingerprint(self):
        a = scoring_pipeline.run_pipeline(gvd_harness.synthetic_snapshot_all_high())
        b = scoring_pipeline.run_pipeline(gvd_harness.synthetic_snapshot_all_low())
        assert a["replay_fingerprint"] != b["replay_fingerprint"]


# ---------------------------------------------------------------------------
# GVD 50-case regression firewall
# ---------------------------------------------------------------------------
def _gvd_cases():
    config_loader.load_or_die()
    return [(c["cvc_id"], c) for c in config_loader.get_gvd()["cases"]]


# Sprint 3 baseline (captured 2026-06-15). Every CVC in this set currently
# fails ATTR band comparison because the certified band depends on engines
# scheduled for Sprint 4/5:
#   - Contradiction Evaluator (Sprint 4)         → band shifts on contradiction firing
#   - DI Sub-engines (Sprint 5)                  → bands derived from DI rules
#   - Reflection Gap generation (Sprint 4)
#   - BCON aggregation (Sprint 4)
#
# As each engine lands, the corresponding CVCs flip to PASS. xfail(strict=True)
# means any case that starts passing FAILS the strict-xfail check — flagging
# the progress as a positive signal that must be acknowledged (the engineer
# removes the CVC from this set in the same PR).
#
# This is the AC-directed regression firewall: drift in either direction is
# visible.
GVD_AWAITING_SPRINT_4_5 = {
    "CVC_001", "CVC_002", "CVC_003", "CVC_004", "CVC_005", "CVC_006", "CVC_007",
    "CVC_008", "CVC_009", "CVC_010", "CVC_012", "CVC_013", "CVC_015", "CVC_016",
    "CVC_017", "CVC_018", "CVC_019", "CVC_020", "CVC_023", "CVC_024", "CVC_025",
    "CVC_026", "CVC_027", "CVC_028", "CVC_029", "CVC_030", "CVC_032", "CVC_035",
    "CVC_036", "CVC_037", "CVC_038", "CVC_039", "CVC_040", "CVC_041", "CVC_042",
    "CVC_043", "CVC_044", "CVC_045",
}


class TestGVDRegression:
    """The Sprint 3 regression firewall.

    Sprint 3 currently passes 12/50 CVCs against the certified ATTR store —
    the cases where the score-path-only pipeline coincidentally lands on
    the certified bands. The remaining 38 cases require Sprint 4/5 engines
    (Contradictions, DI Sub-engines, Reflection Gaps, BCON) to converge.

    The strict-xfail baseline lets us detect:
      - any of the 12 passing cases regressing (becomes FAIL — alarm)
      - any of the 38 xfail cases starting to pass (becomes XPASS-FAIL — flag
        as a Sprint 4/5 milestone, remove from the awaiting set)

    Sprint 3 scope: ATTR band comparison only. Sprint 4 will extend the
    comparator to DI bands + reflection gaps + CRP fields.
    """

    @pytest.mark.parametrize("cvc_id,case", _gvd_cases(), ids=[c[0] for c in _gvd_cases()])
    def test_gvd_attr_store_match(self, cvc_id, case, request):
        if cvc_id in GVD_AWAITING_SPRINT_4_5:
            request.applymarker(pytest.mark.xfail(
                strict=True,
                reason=f"{cvc_id} awaits Sprint 4/5 engines (Contradictions/DI/BCON/Reflection Gaps)",
            ))
        snap = gvd_harness.gvd_case_to_responses(case)
        result = scoring_pipeline.run_pipeline(snap)
        actual_bands = gvd_harness.collapse_attr_bands(result)
        diffs = gvd_harness.diff_attr_store(actual_bands, case["expected_attr_store"])
        assert not diffs, (
            f"GVD ATTR STORE REGRESSION on {cvc_id} ({case.get('title')}):\n"
            + "\n".join(f"  - {d}" for d in diffs)
        )


# ---------------------------------------------------------------------------
# Pipeline-snapshot signature golden (lightweight sanity, supplementing GVD)
# ---------------------------------------------------------------------------
GOLDEN_DIR = Path(__file__).parent / "goldens"


def _signature(result):
    return {
        "overall_ffq": result["overall_ffq"],
        "score_band_id": (result["score_band"] or {}).get("score_band_id"),
        "pillars": [{"p": p["pillar"], "s": p["status"], "v": p["pillar_score"]}
                    for p in result["pillar_scores"]],
        "readiness": [{"d": r["readiness_dimension"], "b": r["band"], "v": r["value"]}
                      for r in result["readiness"]],
        "financial_age_score": result["financial_age"].get("financial_age_score"),
        "financial_age_band_id": (result["financial_age"].get("band") or {}).get("age_band_id"),
        "replay_fingerprint": result["replay_fingerprint"],
    }


class TestSyntheticGoldens:
    """Lightweight goldens for non-GVD synthetic snapshots. Edge-case tripwire."""

    @pytest.mark.parametrize("name", list(gvd_harness.SYNTHETIC_FIXTURES.keys()))
    def test_synthetic_golden(self, name):
        snap = gvd_harness.SYNTHETIC_FIXTURES[name]()
        result = scoring_pipeline.run_pipeline(snap)
        sig = _signature(result)
        golden_path = GOLDEN_DIR / f"{name}.golden.json"
        if not golden_path.exists():
            GOLDEN_DIR.mkdir(exist_ok=True)
            golden_path.write_text(json.dumps(sig, indent=2, sort_keys=True), encoding="utf-8")
            pytest.skip(f"Materialized golden for '{name}'")
        golden = json.loads(golden_path.read_text(encoding="utf-8"))
        assert sig == golden, f"Synthetic golden regression on '{name}'"
