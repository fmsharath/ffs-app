"""Financial Age Confidence — activation certification tests (RC-2 Path A).

These tests bind the CERTIFIED-tier contract for the confidence engine.
Every test in this module is `xfail(strict=True)` while the catalogue is
SCAFFOLD (empty) and the threshold table is unauthored. When the AC
ratifies the catalogue + thresholds, each xfail will "unexpectedly pass"
and pytest will FAIL the run, forcing the activation checklist to be
executed: (1) remove `xfail` from the tests, (2) tighten assertions,
(3) commit under a governed activation loop.

Do not remove `strict=True`. Do not soften the assertions. The whole
point of these tests is to be a tripwire the moment activation happens.

Spec references:
  /app/memory/ffq_v3_financial_age_confidence_rule_spec.md
  /app/memory/recovery_drafts/confidence_engine_spec_v1.draft.md §§2, 3, 8
"""
from __future__ import annotations

from typing import Any, Dict

import pytest

from backend.v3.config import loader as config_loader
from backend.v3.services.confidence_evidence import (
    CatalogueNotCertifiedError,
    compute_followup_enrichment_index,
    pending_fei,
)
from backend.v3.services.sprint5_engines import (
    evaluate_financial_age_confidence,
    SPRINT5_ENGINE_CATALOGUE,
)


# ---------------------------------------------------------------------------
# SCAFFOLD-tier invariants — these MUST pass right now. They are the
# guarantees the wiring provides without activating anything.
# ---------------------------------------------------------------------------
class TestScaffoldInvariants:
    """Baseline properties of the scaffold. Must hold on every boot."""

    def test_catalogue_is_registered_in_manifest(self):
        config_loader.load_or_die()
        manifest = config_loader.get_manifest()
        assert "followup_catalogue" in manifest["configs"]
        entry = manifest["configs"]["followup_catalogue"]
        assert entry["engine_key"] == "financial_age_confidence"
        assert entry["status"] in ("SCAFFOLD", "CERTIFIED")

    def test_catalogue_loaded_and_readable(self):
        config_loader.load_or_die()
        cat = config_loader.get_followup_catalogue_artifact()
        assert cat is not None
        assert cat["engine_key"] == "financial_age_confidence"
        assert isinstance(cat["followups"], list)

    def test_catalogue_status_is_scaffold_today(self):
        """This test's assertion will need to flip when the AC certifies
        the catalogue. Keeping it strict is the tripwire."""
        config_loader.load_or_die()
        assert config_loader.get_followup_catalogue_status() == "SCAFFOLD"

    def test_engine_stays_fail_closed_under_scaffold(self):
        """The whole point of scaffold-only wiring: engine must NOT emit
        a confidence value while status is SCAFFOLD."""
        out = evaluate_financial_age_confidence({})
        assert out["executable"] is False
        assert out["reason"].startswith(("pending_artifact:", "dependency_unmet:", "catalogue_"))
        assert out.get("output") is None

    def test_engine_reports_correct_missing_artifact_reason(self):
        """Under SCAFFOLD-tier catalogue, the engine returns the standard
        `pending_artifact:financial_age_confidence_rule_v1.json` envelope —
        byte-identical to the pre-scaffold stub. This preserves
        canonical_outputs_hash. The specific gap (SCAFFOLD vs thresholds
        missing) is diagnosable via `get_followup_catalogue_status()`, not
        via the engine envelope."""
        out = evaluate_financial_age_confidence({})
        assert out["reason"] == "pending_artifact:financial_age_confidence_rule_v1.json"
        assert out["missing_artifact"] == "financial_age_confidence_rule_v1.json"
        # And the loader independently reports the deeper diagnosis:
        assert config_loader.get_followup_catalogue_status() == "SCAFFOLD"

    def test_fei_helper_is_pure_and_deterministic(self):
        """Under SCAFFOLD-tier, FEI helper never emits a numeric value."""
        cat = config_loader.get_followup_catalogue_artifact()
        r1 = compute_followup_enrichment_index(
            catalogue=cat,
            catalogue_status="SCAFFOLD",
            primary_responses=[],
            followup_responses=[],
        )
        r2 = compute_followup_enrichment_index(
            catalogue=cat,
            catalogue_status="SCAFFOLD",
            primary_responses=[],
            followup_responses=[],
        )
        assert r1 == r2
        assert r1["executable"] is False
        assert r1["followup_enrichment_index"] is None
        assert r1["reason"] == "catalogue_not_certified"

    def test_fei_helper_refuses_to_evaluate_authored_predicate_under_scaffold(self):
        """Predicate grammar is uncertified — the helper must fail loud
        rather than guess. This is the R01 lesson: never derive from
        uncertified data."""
        fake_certified_cat = {
            "engine_key": "financial_age_confidence",
            "status": "CERTIFIED",
            "followups": [
                {
                    "followup_id": "FU_FAKE",
                    "question_id": "Q1",
                    "applicable_when": {"op": ">=", "value": 1},
                    "completion_predicate": {"op": "!=", "value": None},
                }
            ],
        }
        with pytest.raises(CatalogueNotCertifiedError):
            compute_followup_enrichment_index(
                catalogue=fake_certified_cat,
                catalogue_status="CERTIFIED",
                primary_responses=[{"question_id": "Q1"}],
                followup_responses=[{"question_id": "Q1", "signal_value": True}],
            )

    def test_pending_fei_shape(self):
        out = pending_fei("catalogue_not_certified",
                         missing_artifact="followup_catalogue_v1.json")
        assert out["executable"] is False
        assert out["followup_enrichment_index"] is None
        assert out["eligible_available"] is None
        assert out["eligible_completed"] is None
        assert out["followup_evidence_gaps"] is None
        assert out["reason"] == "catalogue_not_certified"

    def test_engine_catalogue_entry_still_references_confidence_artifact(self):
        """Even under scaffold, the sprint5 catalogue MUST still name the
        forthcoming thresholds artifact. This is the diagnostic the frontend
        renders — it must not go stale."""
        spec = SPRINT5_ENGINE_CATALOGUE["financial_age_confidence"]
        assert spec["missing_artifact"] == "financial_age_confidence_rule_v1.json"

    def test_no_narrative_or_prose_in_any_scaffold_output(self):
        """Governance: scaffold wiring MUST NOT introduce narrative copy.
        Confidence is a label ∈ {HIGH, MEDIUM, LOW, null} — nothing else."""
        out = evaluate_financial_age_confidence({})
        for k, v in out.items():
            if isinstance(v, str):
                # Only diagnostic strings allowed; no user-facing prose.
                assert not any(w in v.lower() for w in
                               ("your", "you are", "we've", "you have")), (
                    f"Field {k!r} contains narrative prose: {v!r}"
                )


# ---------------------------------------------------------------------------
# CERTIFIED-tier assertions — every test is xfail(strict=True) until
# activation. They exercise the future ACTIVE contract.
# ---------------------------------------------------------------------------
@pytest.mark.xfail(strict=True, reason="RC-2 Path A: catalogue is SCAFFOLD, thresholds unauthored")
class TestCertificationTripwires:
    """When the AC ratifies the catalogue + thresholds, every test in this
    class will start passing. That flips xfail to XPASS(strict) → test-run
    fails → the activation checklist MUST be executed."""

    def test_catalogue_status_is_certified(self):
        config_loader.load_or_die()
        assert config_loader.get_followup_catalogue_status() == "CERTIFIED"

    def test_catalogue_has_authored_followups(self):
        config_loader.load_or_die()
        cat = config_loader.get_followup_catalogue_artifact()
        assert cat is not None and len(cat["followups"]) > 0

    def test_every_followup_has_applicable_when_and_completion_predicate(self):
        config_loader.load_or_die()
        cat = config_loader.get_followup_catalogue_artifact()
        # Guard against vacuous truth: an empty `followups` list would
        # otherwise let this test pass under SCAFFOLD. Require at least one.
        assert cat["followups"], "catalogue must be authored with ≥1 entry"
        for entry in cat["followups"]:
            assert "applicable_when" in entry
            assert "completion_predicate" in entry
            assert entry["applicable_when"], f"empty applicable_when on {entry['followup_id']}"
            assert entry["completion_predicate"], f"empty completion_predicate on {entry['followup_id']}"

    def test_confidence_thresholds_are_authored(self):
        """Once the AC authors T_HIGH/T_MEDIUM/T_NULL_RATIO in the
        constitutional threshold surface, this test passes. It intentionally
        DOES NOT specify the surface (rules_engine section vs standalone
        file) — the AC's schema decision governs. It only requires that the
        loader exposes them via a getter callable from here."""
        # Contract: a getter named `get_confidence_thresholds` MUST exist
        # once activation lands.
        getter = getattr(config_loader, "get_confidence_thresholds", None)
        assert callable(getter), "loader.get_confidence_thresholds not wired"
        thresholds = getter()
        assert thresholds is not None
        assert "T_HIGH" in thresholds
        assert "T_MEDIUM" in thresholds
        assert "T_NULL_RATIO" in thresholds
        # Monotonicity + range invariant per spec §3.
        assert 0.0 < thresholds["T_MEDIUM"] < thresholds["T_HIGH"] <= 1.0
        assert 0.0 < thresholds["T_NULL_RATIO"] <= 1.0

    def test_engine_emits_executable_true_on_complete_snapshot(self):
        """On a fully-scored assessment with follow-up responses, the
        engine MUST return executable=True + a valid confidence label."""
        # Minimal "complete" pipeline_result shape the engine consumes.
        pipeline_result: Dict[str, Any] = {
            "overall_ffq": {"status": "OK", "valid_pillar_ratio": 1.0},
            "responses": [{"question_id": f"Q{i}", "score": 5} for i in range(1, 25)],
            "followup_responses": [],  # AC-authored fixture will populate this
        }
        out = evaluate_financial_age_confidence(pipeline_result)
        assert out["executable"] is True
        assert out.get("confidence") in ("HIGH", "MEDIUM", "LOW", None)

    def test_canonical_outputs_carry_confidence_evidence(self):
        """The confidence_evidence sub-payload (FEI + gaps) must be
        emitted into canonical_outputs so it participates in
        canonical_outputs_hash + AINC narrative rendering."""
        pipeline_result: Dict[str, Any] = {
            "overall_ffq": {"status": "OK", "valid_pillar_ratio": 1.0},
            "responses": [{"question_id": f"Q{i}", "score": 5} for i in range(1, 25)],
            "followup_responses": [],
        }
        out = evaluate_financial_age_confidence(pipeline_result)
        assert "confidence_evidence" in out
        ce = out["confidence_evidence"]
        for k in ("followup_enrichment_index", "eligible_available",
                  "eligible_completed", "followup_evidence_gaps"):
            assert k in ce

    def test_ainc_renderer_has_age_confidence_block_active(self):
        """After activation, the AINC renderer's age_confidence block MUST
        transition from pending → prose. Bind the contract as a signal."""
        from backend.v3.services import ainc_renderer
        # Fake a canonical_outputs with an active confidence payload —
        # under CERTIFIED activation the renderer must emit prose for the
        # age_confidence block.
        co: Dict[str, Any] = {
            "financial_age": {"age": 42},
            "financial_age_confidence": {
                "executable": True,
                "confidence": "HIGH",
                "confidence_evidence": {
                    "followup_enrichment_index": 0.85,
                    "eligible_available": 10,
                    "eligible_completed": 9,
                    "followup_evidence_gaps": [],
                },
            },
        }
        rendered = ainc_renderer.render_narrative(co)
        age_conf = next((b for b in rendered if b["block_key"] == "age_confidence"), None)
        assert age_conf is not None
        assert age_conf["prose"] is not None
