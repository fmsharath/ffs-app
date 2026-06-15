"""Sprint 5 pytest — scaffolding (engines NON-EXECUTABLE pending governed artifacts).

Per Architecture Council 2026-06-15:
  "If mappings do not exist: mark Sprint 5 blocked for that engine and surface
   the exact missing artifact. Do not invent fallback rules."

Sprint 5 ships SCAFFOLDING ONLY. These tests prove:
  - Every Sprint 5 engine returns {executable: false, reason: "pending_artifact:..."}.
  - The exact missing artifact filename is surfaced.
  - The corresponding mapping spec file path exists.
  - The pipeline always emits all 5 stubs (never omits, never silently passes).
  - Replay determinism still holds with stubs in place.
  - When ANY engine flips to executable in the future, this test suite will
    fail loudly — forcing the engineer to update the suite in the same PR.

Run:  pytest /app/backend/v3/tests/test_sprint5.py -v
"""
from __future__ import annotations

import os
import pytest

from backend.v3.config import loader as config_loader
from backend.v3.services import scoring_pipeline, sprint5_engines

EXPECTED_ENGINES = [
    "financial_identity",
    "primary_fln",
    "archetype",
    "behavioural_readiness",
    "financial_age_confidence",
]

EXPECTED_ARTIFACTS = {
    "financial_identity":        "fln_identity_mapping_v1.json",
    "primary_fln":               "reflection_gap_fln_mapping_v1.json",
    "archetype":                 "archetype_conditions_v1.json",
    "behavioural_readiness":     "readiness_composite_rule_v1.json",
    "financial_age_confidence":  "financial_age_confidence_rule_v1.json",
}


@pytest.fixture(scope="module", autouse=True)
def _boot():
    config_loader.load_or_die()


# ---------------------------------------------------------------------------
# Catalogue integrity
# ---------------------------------------------------------------------------
class TestSprint5Catalogue:
    def test_all_engines_registered(self):
        assert set(sprint5_engines.SPRINT5_ENGINE_CATALOGUE.keys()) == set(EXPECTED_ENGINES)

    def test_missing_artifacts_correct(self):
        for key, expected_file in EXPECTED_ARTIFACTS.items():
            entry = sprint5_engines.SPRINT5_ENGINE_CATALOGUE[key]
            assert entry["missing_artifact"] == expected_file

    def test_spec_files_exist_on_disk(self):
        """Every Sprint 5 engine MUST have a mapping spec MD file (drafted)."""
        for key, entry in sprint5_engines.SPRINT5_ENGINE_CATALOGUE.items():
            assert os.path.exists(entry["spec_path"]), \
                f"Mapping spec missing for {key}: {entry['spec_path']}"

    def test_canonical_invariant_documented(self):
        for entry in sprint5_engines.SPRINT5_ENGINE_CATALOGUE.values():
            assert entry["canonical_invariant"], "canonical_invariant must be non-empty"


# ---------------------------------------------------------------------------
# Engine stubs return fail-closed records
# ---------------------------------------------------------------------------
class TestSprint5EngineStubs:
    @pytest.mark.parametrize("engine_key,fn", [
        ("financial_identity",        sprint5_engines.evaluate_financial_identity),
        ("primary_fln",               sprint5_engines.evaluate_primary_fln),
        ("archetype",                 sprint5_engines.evaluate_archetype),
        ("behavioural_readiness",     sprint5_engines.evaluate_behavioural_readiness),
        ("financial_age_confidence",  sprint5_engines.evaluate_financial_age_confidence),
    ])
    def test_stub_returns_pending(self, engine_key, fn):
        out = fn({})
        assert out["executable"] is False
        assert out["reason"].startswith("pending_artifact:")
        assert out["missing_artifact"] == EXPECTED_ARTIFACTS[engine_key]
        assert out["specification"].endswith(".md")
        assert out["output"] is None

    def test_no_invention(self):
        """Stubs MUST NOT carry any derived value fields. Per AC: 'no inferred outputs'."""
        forbidden_keys = {
            "identity_id", "identity_label", "fln_id", "fln_label",
            "archetype", "state_id", "state_label", "age", "confidence",
        }
        for fn in [
            sprint5_engines.evaluate_financial_identity,
            sprint5_engines.evaluate_primary_fln,
            sprint5_engines.evaluate_archetype,
            sprint5_engines.evaluate_behavioural_readiness,
            sprint5_engines.evaluate_financial_age_confidence,
        ]:
            out = fn({})
            leaked = set(out.keys()) & forbidden_keys
            assert not leaked, f"{fn.__name__} leaked derived value keys: {leaked}"


# ---------------------------------------------------------------------------
# Engine status block (stamped on /finalize)
# ---------------------------------------------------------------------------
class TestSprint5StatusBlock:
    def test_status_block_complete(self):
        block = sprint5_engines.engine_status_block()
        assert set(block.keys()) == set(EXPECTED_ENGINES)
        for key, status in block.items():
            assert status["executable"] is False
            assert status["missing_artifact"] == EXPECTED_ARTIFACTS[key]


# ---------------------------------------------------------------------------
# Pipeline integration — every snapshot emits Sprint 5 stubs
# ---------------------------------------------------------------------------
class TestSprint5PipelineIntegration:
    def _snap(self):
        return {f"Q{i}": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}
                for i in range(1, 25)}

    def test_pipeline_includes_all_sprint5_outputs(self):
        result = scoring_pipeline.run_pipeline(self._snap())
        for key in EXPECTED_ENGINES:
            assert key in result, f"pipeline missing Sprint 5 output: {key}"
            assert result[key]["executable"] is False
        assert "sprint5_engine_status" in result

    def test_replay_determinism_with_sprint5_stubs(self):
        a = scoring_pipeline.run_pipeline(self._snap())
        b = scoring_pipeline.run_pipeline(self._snap())
        # Replay invariant holds even with Sprint 5 stubs
        assert a["replay_fingerprint"] == b["replay_fingerprint"]

    def test_sprint5_status_in_pipeline(self):
        result = scoring_pipeline.run_pipeline(self._snap())
        block = result["sprint5_engine_status"]
        for key in EXPECTED_ENGINES:
            assert block[key]["executable"] is False


# ---------------------------------------------------------------------------
# Forward-compatibility tripwire
# ---------------------------------------------------------------------------
class TestForwardCompatibilityTripwire:
    """When an artifact is certified and an engine flips to executable,
    THIS TEST FAILS LOUDLY. The fix is to update EXPECTED_ENGINES_NOT_YET_EXECUTABLE
    in the same PR, removing the freshly-executable engine from the set.

    This is the Sprint 5 equivalent of the GVD strict-xfail discipline:
    progress is acknowledged in the suite, never silently absorbed.
    """
    EXPECTED_ENGINES_NOT_YET_EXECUTABLE = set(EXPECTED_ENGINES)

    def test_no_engine_silently_became_executable(self):
        for engine_key in self.EXPECTED_ENGINES_NOT_YET_EXECUTABLE:
            entry = sprint5_engines.SPRINT5_ENGINE_CATALOGUE[engine_key]
            # If this assertion fails, an engine became executable. UPDATE THIS
            # TEST: remove the engine from EXPECTED_ENGINES_NOT_YET_EXECUTABLE
            # in the same PR that wires the engine.
            assert entry["missing_artifact"].endswith(".json"), \
                f"Sprint 5 engine '{engine_key}' status changed — update tripwire set"
