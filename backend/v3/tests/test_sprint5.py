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

# Sprint 5 activation status — updated as artifacts certify.
# behavioural_readiness activated 2026-06-16 (backward compatible).
ACTIVE_SPRINT5_ENGINES = {"behavioural_readiness"}
STUB_SPRINT5_ENGINES = set(EXPECTED_ENGINES) - ACTIVE_SPRINT5_ENGINES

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
        ("financial_age_confidence",  sprint5_engines.evaluate_financial_age_confidence),
    ])
    def test_stub_returns_pending(self, engine_key, fn):
        # behavioural_readiness is now executable — see test_readiness_activation.py.
        out = fn({})
        assert out["executable"] is False
        catalogue_deps = sprint5_engines.SPRINT5_ENGINE_CATALOGUE[engine_key]["hard_runtime_deps"]
        if catalogue_deps:
            assert out["reason"] == f"dependency_unmet:{catalogue_deps[0]}"
        else:
            assert out["reason"] == f"pending_artifact:{EXPECTED_ARTIFACTS[engine_key]}"
        assert out["missing_artifact"] == EXPECTED_ARTIFACTS[engine_key]
        assert out["specification"].endswith(".md")
        assert out["output"] is None

    def test_no_invention(self):
        """Stubs MUST NOT carry any derived value fields. Per AC: 'no inferred outputs'.
        NOTE: state_id/state_label are now legitimate outputs of ACTIVE behavioural_readiness.
        """
        forbidden_keys = {
            "identity_id", "identity_label", "fln_id", "fln_label",
            "archetype", "age", "confidence",
        }
        for fn in [
            sprint5_engines.evaluate_financial_identity,
            sprint5_engines.evaluate_primary_fln,
            sprint5_engines.evaluate_archetype,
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
            if key in ACTIVE_SPRINT5_ENGINES:
                assert status["executable"] is True
                assert "artifact_version" in status
                assert "compatibility_class" in status
            else:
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
            assert key in result
            if key in ACTIVE_SPRINT5_ENGINES:
                assert result[key]["executable"] is True
            else:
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
            if key in ACTIVE_SPRINT5_ENGINES:
                assert block[key]["executable"] is True
            else:
                assert block[key]["executable"] is False


# ---------------------------------------------------------------------------
# Dependency cascade (AC directive 2026-06-15)
# ---------------------------------------------------------------------------
class TestDependencyCascade:
    """Identity declares a hard runtime dependency on Primary FLN. Even when
    fln_identity_mapping_v1.json eventually certifies, Identity MUST fail
    closed if FLN is non-executable for any reason.

    Today both engines are stubs — Identity's reason should already be
    `dependency_unmet:primary_fln` (not `pending_artifact:fln_identity_mapping_v1.json`),
    because the cascade takes precedence over the artifact reason.
    """

    def test_identity_declares_fln_dependency(self):
        spec = sprint5_engines.SPRINT5_ENGINE_CATALOGUE["financial_identity"]
        assert "primary_fln" in spec["hard_runtime_deps"]

    def test_identity_fails_closed_when_fln_is_stub(self):
        # Both stubs today. Identity should cascade-fail on FLN.
        snap = {f"Q{i}": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}
                for i in range(1, 25)}
        result = scoring_pipeline.run_pipeline(snap)
        identity = result["financial_identity"]
        assert identity["executable"] is False
        assert identity["reason"] == "dependency_unmet:primary_fln"
        assert identity["unmet_dependencies"] == ["primary_fln"]

    def test_identity_reason_changes_when_fln_becomes_executable(self):
        """Synthetic test: if we *fake* FLN being executable in the
        intermediate dict, Identity's reason should switch from
        `dependency_unmet:primary_fln` to `pending_artifact:fln_identity_mapping_v1.json`."""
        fake_pipeline = {
            "primary_fln": {"executable": True, "fln_id": "FLN_001", "fln_label": "Fake"},
        }
        out = sprint5_engines.evaluate_financial_identity(fake_pipeline)
        assert out["executable"] is False  # Identity artifact still pending
        assert out["reason"] == "pending_artifact:fln_identity_mapping_v1.json"
        assert out["unmet_dependencies"] == []

    def test_other_engines_have_no_hard_runtime_deps(self):
        """Per AC: Archetype is a presentation/classification layer
        independent of Identity. Readiness, Age confidence, FLN have no
        engine-level runtime dependencies (they consume Sprint 3/4
        canonical outputs, which are always available)."""
        for key in ("primary_fln", "archetype", "behavioural_readiness", "financial_age_confidence"):
            spec = sprint5_engines.SPRINT5_ENGINE_CATALOGUE[key]
            assert spec["hard_runtime_deps"] == [], \
                f"{key} should not declare hard_runtime_deps (per AC); got {spec['hard_runtime_deps']}"


# ---------------------------------------------------------------------------
# Forward-compatibility tripwire
# ---------------------------------------------------------------------------
class TestForwardCompatibilityTripwire:
    """When an artifact is certified and an engine flips to executable,
    THIS TEST FAILS LOUDLY.
    """
    EXPECTED_ENGINES_NOT_YET_EXECUTABLE = STUB_SPRINT5_ENGINES

    def test_no_engine_silently_became_executable(self):
        for engine_key in self.EXPECTED_ENGINES_NOT_YET_EXECUTABLE:
            entry = sprint5_engines.SPRINT5_ENGINE_CATALOGUE[engine_key]
            assert entry["missing_artifact"].endswith(".json"), \
                f"Sprint 5 engine '{engine_key}' status changed — update tripwire set"
        block = sprint5_engines.engine_status_block()
        for engine_key in ACTIVE_SPRINT5_ENGINES:
            assert block[engine_key]["executable"] is True, \
                f"Active engine '{engine_key}' unexpectedly non-executable"
