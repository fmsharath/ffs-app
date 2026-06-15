"""Sprint 4 — Lead Signal Engine.

Per Architecture Council directive:
  - Lead Signals are CONFIDENCE values. Never binary. Never inferred.
  - Trigger semantic uniform across all 90 Lead_Qualification_Rules:
      "Trigger if related question score ≤ 4 or matching follow-up/advisory
       signal is selected."
  - severity_rule (from certified rules_engine.json): one of {"High", "Medium"}
    — Sprint 4 maps this verbatim into a confidence label.

Confidence model (deterministic, score-derived):
    base_confidence  = rule.severity_rule           (High or Medium)
    score_evidence_count = #(source_questions with score ≤ 4)
    follow_up_only   = (score_evidence_count == 0 and any follow-up triggered)

    if base_confidence == "High":
        if score_evidence_count >= 2: confidence = "High"
        elif score_evidence_count == 1: confidence = "Medium"
        else (follow-up-only): confidence = "Low"
    if base_confidence == "Medium":
        if score_evidence_count >= 2: confidence = "Medium"
        elif score_evidence_count == 1: confidence = "Low"
        else (follow-up-only): confidence = "Low"

Server-side-only fields (severity_rule, crm_tag, why_it_matters,
suggested_internal_action) remain attached to the lead record server-side.
The API layer strips these before any client serialization per mapping
spec §B.13.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..config import loader as config_loader
from ..config import normalization as norm

_CONF_RANK = {"High": 0, "Medium": 1, "Low": 2}


def _confidence(base: str, score_evidence: int, followup_only: bool) -> str:
    base = (base or "").strip()
    if base == "High":
        if score_evidence >= 2:
            return "High"
        if score_evidence == 1:
            return "Medium"
        return "Low"
    if base == "Medium":
        if score_evidence >= 2:
            return "Medium"
        if score_evidence == 1:
            return "Low"
        return "Low"
    # Unknown base severity — fail closed by emitting Low so the lead is at
    # least surfaced for review, never silently dropped.
    return "Low"


def evaluate_lead_signals(
    responses_by_qid: Dict[str, Dict[str, Any]],
    followup_signals_by_qid: Optional[Dict[str, bool]] = None,
) -> Dict[str, Any]:
    """Evaluate every Lead_Qualification_Rule against the snapshot.

    Returns:
        {
          "lead_signals_internal": [<full record including server-side fields>],
          "lead_signals_client":   [<client-safe subset>],
          "triggered_count": int,
          "total_rules": int,
        }
    """
    fu = followup_signals_by_qid or {}
    re_doc = config_loader.get_rules_engine()
    rules = re_doc.get("lead_qualification_rules", [])

    triggered_internal: List[Dict[str, Any]] = []
    triggered_client: List[Dict[str, Any]] = []

    for rule in rules:
        source_qids = norm.extract_q_tokens(rule.get("source_questions"))
        score_evidence = 0
        followup_evidence = 0
        per_q: List[Dict[str, Any]] = []

        for qid in source_qids:
            resp = responses_by_qid.get(qid)
            score = resp.get("normalized_score") if resp else None
            excluded = bool(resp.get("excluded_from_scoring") or resp.get("is_na")) if resp else True
            score_trig = (score is not None and not excluded and int(score) <= 4)
            fu_trig = bool(fu.get(qid)) and not score_trig
            if score_trig:
                score_evidence += 1
            if fu_trig:
                followup_evidence += 1
            per_q.append({"qid": qid, "score": score, "score_trig": score_trig, "fu_trig": fu_trig})

        if score_evidence == 0 and followup_evidence == 0:
            continue  # not triggered

        followup_only = (score_evidence == 0)
        confidence = _confidence(rule.get("severity_rule") or "", score_evidence, followup_only)

        internal = {
            "lead_rule_id": rule["lead_rule_id"],
            "lead_signal": rule.get("lead_signal"),
            "canonical_attribute_ids": rule.get("canonical_attribute_ids", []),
            "source_questions": source_qids,
            "score_evidence_count": score_evidence,
            "followup_evidence_count": followup_evidence,
            "followup_only": followup_only,
            "confidence": confidence,
            # Server-side-only fields (NEVER serialize to client):
            "severity_rule": rule.get("severity_rule"),
            "crm_tag": rule.get("crm_tag"),
            "why_it_matters": rule.get("why_it_matters"),
            "suggested_internal_action": rule.get("suggested_internal_action"),
            "atoms": per_q,
        }
        triggered_internal.append(internal)
        triggered_client.append({
            "lead_rule_id":            internal["lead_rule_id"],
            "lead_signal":             internal["lead_signal"],
            "canonical_attribute_ids": internal["canonical_attribute_ids"],
            "confidence":              internal["confidence"],
        })

    # Deterministic ordering by confidence then evidence then rule id.
    def sort_key(r):
        return (_CONF_RANK[r["confidence"]], -r["score_evidence_count"], r["lead_rule_id"])
    triggered_internal.sort(key=sort_key)
    triggered_client.sort(key=lambda r: (_CONF_RANK[r["confidence"]], r["lead_rule_id"]))

    return {
        "lead_signals_internal": triggered_internal,
        "lead_signals_client":   triggered_client,
        "triggered_count":       len(triggered_internal),
        "total_rules":           len(rules),
    }
