"""Sprint 4 — Opportunity Stack Engine.

Per Architecture Council directive: Opportunity ranking comes AFTER Reflection
Gaps. Reflection establishes recognition, Opportunity establishes possibility.

Trigger semantic (uniform across all 51 certified Opportunity_Rules):
    "Trigger when any source question score ≤ 4 or matching follow-up/advisory
     signal is selected."

Priority semantic (uniform across all 51 rules):
    "High if triggered by 2+ questions or any related score ≤ 2;
     Medium if one trigger;
     Low if contextual only."

Stack output (per certified CRP structure):
    immediate / next / later — three tiers, deterministically ranked.

Note: follow-up/advisory signal handling is enrichment — Sprint 4 evaluator
also accepts a `followup_signals` set of qids so triggers can fire on
follow-up alone (additive, never overriding the score-path result).
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set

from ..config import loader as config_loader
from ..config import normalization as norm


_PRIORITY_RANK = {"immediate": 0, "next": 1, "later": 2}


def _classify_priority(score_triggers: int, min_score_at_or_below_2: bool) -> str:
    """Apply certified priority_logic uniformly:
      High    → immediate  (2+ Q triggers, OR any source Q score ≤ 2)
      Medium  → next       (exactly one Q trigger)
      Low     → later      (contextual only — Sprint 4 reads as follow-up-only)
    """
    if score_triggers >= 2 or min_score_at_or_below_2:
        return "immediate"
    if score_triggers == 1:
        return "next"
    return "later"


def evaluate_opportunities(
    responses_by_qid: Dict[str, Dict[str, Any]],
    followup_signals_by_qid: Optional[Dict[str, bool]] = None,
) -> Dict[str, Any]:
    """Evaluate every Opportunity_Rule against the snapshot.

    Returns:
        {
          "opportunity_stack": { "immediate": [...], "next": [...], "later": [...] },
          "triggered": [<dict>],       # flat list of triggered rules with priority
          "not_triggered_count": int,
          "total_rules": int,
        }
    """
    fu = followup_signals_by_qid or {}
    re_doc = config_loader.get_rules_engine()
    rules = re_doc.get("opportunity_rules", [])

    triggered: List[Dict[str, Any]] = []
    not_triggered = 0

    for rule in rules:
        source_qids = norm.extract_q_tokens(rule.get("source_questions"))
        score_triggers = 0
        min_score: Optional[int] = None
        followup_only = False
        per_q: List[Dict[str, Any]] = []

        for qid in source_qids:
            resp = responses_by_qid.get(qid)
            score = resp.get("normalized_score") if resp else None
            excluded = bool(resp.get("excluded_from_scoring") or resp.get("is_na")) if resp else True
            fired_by_score = (score is not None and not excluded and int(score) <= 4)
            fired_by_followup = bool(fu.get(qid))
            if fired_by_score:
                score_triggers += 1
                s_int = int(score)
                min_score = s_int if min_score is None else min(min_score, s_int)
            if fired_by_followup and not fired_by_score:
                followup_only = True
            per_q.append({
                "qid": qid, "score": score, "excluded": excluded,
                "fired_by_score": fired_by_score, "fired_by_followup": fired_by_followup,
            })

        any_trigger = score_triggers > 0 or any(p["fired_by_followup"] for p in per_q)
        if not any_trigger:
            not_triggered += 1
            continue

        min_at_2 = (min_score is not None and min_score <= 2)
        # If only follow-up triggers (no score), classify as "later" (contextual).
        if score_triggers == 0:
            priority = "later"
        else:
            priority = _classify_priority(score_triggers, min_at_2)

        triggered.append({
            "opportunity_rule_id": rule["opportunity_rule_id"],
            "opportunity_label": rule.get("opportunity_label"),
            "canonical_attribute_ids": rule.get("canonical_attribute_ids", []),
            "source_questions": source_qids,
            "score_trigger_count": score_triggers,
            "min_score": min_score,
            "fired_by_followup_only": followup_only and score_triggers == 0,
            "priority": priority,
            "user_facing_language": rule.get("user_facing_language"),
            "atoms": per_q,
        })

    # Deterministic ranking within each priority tier: score_trigger_count
    # descending, then min_score ascending, then rule order.
    triggered.sort(key=lambda r: (
        _PRIORITY_RANK[r["priority"]],
        -r["score_trigger_count"],
        r["min_score"] if r["min_score"] is not None else 999,
        r["opportunity_rule_id"],
    ))

    stack = {"immediate": [], "next": [], "later": []}
    for r in triggered:
        stack[r["priority"]].append(r)

    return {
        "opportunity_stack": stack,
        "triggered": triggered,
        "not_triggered_count": not_triggered,
        "total_rules": len(rules),
    }
