"""Sprint 4 pytest — Contradiction Evaluator + Reflection Gaps + Opportunities + Lead Signals + Follow-ups.

Sprint 4 scope:
  - Cross-Question contradictions (C093–C098) execute deterministically.
  - Question-Level contradictions (C001–C092) marked not_executable_pending_structured_condition.
  - Reflection Gaps: max 3, derived from fired contradictions, severity-ranked.
  - Opportunities: uniform trigger across all 51 rules, priority tiered.
  - Lead Signals: uniform trigger across all 90 rules, confidence-tagged (never binary).
  - Follow-up: enrichment only — never changes canonical outputs.
  - `contradiction_coverage: "partial"` stamped on every pipeline result.

Run:  pytest /app/backend/v3/tests/test_sprint4.py -v
"""
from __future__ import annotations

import json
import pytest

from backend.v3.config import loader as config_loader  # type: ignore
from backend.v3.services import (
    scoring_pipeline,
    contradiction_evaluator,
    reflection_gaps,
    opportunity_engine,
    lead_signals,
)
from backend.v3.services.contradiction_evaluator import (
    parse_atom, parse_condition, StructuredConditionError,
)


@pytest.fixture(scope="module", autouse=True)
def _boot():
    config_loader.load_or_die()


def _resp(q: int, score):
    return (f"Q{q}", {"normalized_score": score, "excluded_from_scoring": False, "is_na": False})


# ---------------------------------------------------------------------------
# Contradiction Evaluator — structured condition parser
# ---------------------------------------------------------------------------
class TestStructuredParser:
    def test_unicode_operators(self):
        assert parse_atom("Q13 score ≥ 6") == ("Q13", ">=", 6)
        assert parse_atom("Q14 score ≤ 3") == ("Q14", "<=", 3)

    def test_ascii_operators(self):
        assert parse_atom("Q5 >= 4") == ("Q5", ">=", 4)
        assert parse_atom("Q9 != 1") == ("Q9", "!=", 1)

    def test_conjunction(self):
        atoms = parse_condition("Q13 score ≥ 6 AND Q14 score ≤ 3")
        assert atoms == [("Q13", ">=", 6), ("Q14", "<=", 3)]

    def test_unparseable_raises(self):
        with pytest.raises(StructuredConditionError):
            parse_atom("High score + Borrowing")
        with pytest.raises(StructuredConditionError):
            parse_condition("")


# ---------------------------------------------------------------------------
# Contradiction Evaluator — full sweep
# ---------------------------------------------------------------------------
class TestContradictionEvaluator:
    def test_partial_coverage_stamped(self):
        resps = {f"Q{i}": {"normalized_score": 4, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        out = contradiction_evaluator.evaluate_contradictions(resps)
        assert out["contradiction_coverage"] == "partial"

    def test_92_question_level_not_executable(self):
        resps = {f"Q{i}": {"normalized_score": 4, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        out = contradiction_evaluator.evaluate_contradictions(resps)
        # 92 of 98 are Question-Level → not executable until structured conditions land
        assert out["pending_structured_condition_count"] == 92
        assert all(r["reason"] == "not_executable_pending_structured_condition"
                   for r in out["not_executable"])
        # 6 Cross-Question executed
        assert out["executable_count"] == 6

    def test_c097_fires_on_synthetic(self):
        # C097: Q12 score ≥ 6 AND Q14 score ≤ 3
        resps = {f"Q{i}": {"normalized_score": 4, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        resps["Q12"]["normalized_score"] = 7
        resps["Q14"]["normalized_score"] = 2
        out = contradiction_evaluator.evaluate_contradictions(resps)
        fired_ids = {r["contradiction_rule_id"] for r in out["fired"]}
        assert "C097" in fired_ids

    def test_c097_not_fired_when_below_threshold(self):
        resps = {f"Q{i}": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        resps["Q12"]["normalized_score"] = 5  # below 6 → not fired
        resps["Q14"]["normalized_score"] = 2
        out = contradiction_evaluator.evaluate_contradictions(resps)
        fired_ids = {r["contradiction_rule_id"] for r in out["fired"]}
        assert "C097" not in fired_ids

    def test_insufficient_information_prevents_fire(self):
        resps = {f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        # Make Q14 N/A — C097 cannot fire because Q14 atom is insufficient.
        resps["Q14"] = {"normalized_score": None, "excluded_from_scoring": True, "is_na": True}
        out = contradiction_evaluator.evaluate_contradictions(resps)
        fired_ids = {r["contradiction_rule_id"] for r in out["fired"]}
        assert "C097" not in fired_ids


# ---------------------------------------------------------------------------
# Reflection Gaps
# ---------------------------------------------------------------------------
class TestReflectionGaps:
    def test_max_three(self):
        # Build a contradiction result with 5 fired entries
        contradictions = {
            "fired": [
                {"contradiction_rule_id": f"C{i:03d}", "contradiction_label": f"L{i}",
                 "severity": "High", "canonical_attribute_ids": ["ATTR_X"],
                 "trigger_questions": [], "narrative_template": None}
                for i in (93, 94, 95, 96, 97)
            ],
            "contradiction_coverage": "partial",
        }
        out = reflection_gaps.generate_reflection_gaps(contradictions)
        assert len(out["reflection_gaps"]) == 3
        assert out["candidate_count"] == 5
        assert out["contradiction_coverage"] == "partial"

    def test_severity_ranking(self):
        contradictions = {
            "fired": [
                {"contradiction_rule_id": "C001", "severity": "Low",  "canonical_attribute_ids": [], "trigger_questions": [], "contradiction_label": "low"},
                {"contradiction_rule_id": "C002", "severity": "High", "canonical_attribute_ids": [], "trigger_questions": [], "contradiction_label": "high"},
                {"contradiction_rule_id": "C003", "severity": "Medium","canonical_attribute_ids": [], "trigger_questions": [], "contradiction_label": "med"},
            ],
            "contradiction_coverage": "partial",
        }
        out = reflection_gaps.generate_reflection_gaps(contradictions)
        labels = [g["label"] for g in out["reflection_gaps"]]
        assert labels == ["high", "med", "low"]


# ---------------------------------------------------------------------------
# Opportunities
# ---------------------------------------------------------------------------
class TestOpportunities:
    def test_no_triggers_when_all_high(self):
        resps = {f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        out = opportunity_engine.evaluate_opportunities(resps)
        assert out["triggered"] == []

    def test_immediate_when_score_at_or_below_2(self):
        resps = {f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        resps["Q1"]["normalized_score"] = 1
        out = opportunity_engine.evaluate_opportunities(resps)
        # any source_question hitting Q1 with score ≤ 2 → immediate priority
        immediate_ids = {r["opportunity_rule_id"] for r in out["opportunity_stack"]["immediate"]}
        assert len(immediate_ids) > 0

    def test_followup_only_classifies_as_later(self):
        resps = {f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        out = opportunity_engine.evaluate_opportunities(resps, followup_signals_by_qid={"Q1": True})
        # Follow-up-only triggers land in 'later'
        later = out["opportunity_stack"]["later"]
        assert any(r["fired_by_followup_only"] for r in later)


# ---------------------------------------------------------------------------
# Lead Signals
# ---------------------------------------------------------------------------
class TestLeadSignals:
    def test_severity_confidence_mapping(self):
        from backend.v3.services.lead_signals import _confidence
        # base High
        assert _confidence("High", 2, False) == "High"
        assert _confidence("High", 1, False) == "Medium"
        assert _confidence("High", 0, True)  == "Low"
        # base Medium
        assert _confidence("Medium", 2, False) == "Medium"
        assert _confidence("Medium", 1, False) == "Low"
        assert _confidence("Medium", 0, True)  == "Low"

    def test_client_payload_strips_server_fields(self):
        resps = {f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        resps["Q1"]["normalized_score"] = 1  # ensure triggers
        out = lead_signals.evaluate_lead_signals(resps)
        if out["lead_signals_client"]:
            for c in out["lead_signals_client"]:
                # crm_tag / severity_rule / why_it_matters / suggested_internal_action MUST NOT leak
                assert "crm_tag" not in c
                assert "severity_rule" not in c
                assert "why_it_matters" not in c
                assert "suggested_internal_action" not in c
                # Required client fields
                assert "lead_signal" in c
                assert "confidence" in c
                assert c["confidence"] in ("High", "Medium", "Low")


# ---------------------------------------------------------------------------
# Pipeline integration — Sprint 4 outputs present + coverage stamp
# ---------------------------------------------------------------------------
class TestPipelineIntegration:
    def test_pipeline_outputs_present(self):
        resps = {f"Q{i}": {"normalized_score": 4, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        result = scoring_pipeline.run_pipeline(resps)
        for k in ("contradictions", "reflection_gaps", "opportunities",
                  "lead_signals", "contradiction_coverage"):
            assert k in result
        assert result["contradiction_coverage"] == "partial"
        assert isinstance(result["reflection_gaps"]["reflection_gaps"], list)
        assert "immediate" in result["opportunities"]["opportunity_stack"]

    def test_followup_enrichment_does_not_change_score_path(self):
        """AC directive: follow-up enrichment NEVER changes canonical
        (Identity/Age/FLN/Reflection Gaps/Score/ATTR Store) outputs.
        For Sprint 4 we verify: overall_ffq, pillar_scores, attr_aggregations,
        score_band, financial_age — all bit-identical with/without follow-up.
        """
        resps = {f"Q{i}": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        a = scoring_pipeline.run_pipeline(resps)
        b = scoring_pipeline.run_pipeline(resps, followup_signals_by_qid={"Q1": True, "Q5": True})

        for k in ("overall_ffq", "pillar_scores", "attr_aggregations",
                  "score_band", "financial_age"):
            assert a[k] == b[k], f"follow-up enrichment changed {k} — VIOLATES AC directive"
        # But Opportunity / Lead may differ (additive)
        # And replay_fingerprint MUST differ (different inputs)
        assert a["replay_fingerprint"] != b["replay_fingerprint"]

    def test_replay_fingerprint_includes_sprint4_outputs(self):
        # Same inputs → identical fingerprint (deterministic)
        resps = {f"Q{i}": {"normalized_score": 5, "excluded_from_scoring": False, "is_na": False}
                 for i in range(1, 25)}
        a = scoring_pipeline.run_pipeline(resps)
        b = scoring_pipeline.run_pipeline(resps)
        assert a["replay_fingerprint"] == b["replay_fingerprint"]
