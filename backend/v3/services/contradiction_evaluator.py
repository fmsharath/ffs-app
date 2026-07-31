"""Sprint 4 — Deterministic Contradiction Evaluator.

Per Architecture Council directive: rules must be evaluated deterministically.
NO free-text interpretation. Sprint 4 implements ONLY the 6 Cross-Question
rules (C093–C098) whose `condition` field is already structured. The other 92
rules (C001–C092) are loaded, traceable, structurally present in every
pipeline result with `executable: false` and `reason: not_executable_pending_structured_condition`.

Backlog artifact (per user): `contradiction_conditions_v1.json` — a governed
JSON file authoring structured conditions for every C001–C098 rule. Must go
through: mapping spec → review → generation → SHA lock → boot validation →
freeze approval. Sprint 4 does NOT translate prose.

Structured condition grammar (Cross-Question rules only):
    <atom>      ::= "Q" <n> [" score"] <op> <int>
    <op>        ::= "≥" | "≤" | ">" | "<" | ">=" | "<=" | "==" | "!=" | "="
    <expr>      ::= <atom> ("AND" <atom>)*
    (Disjunction is not yet observed in C093–C098; if needed later, extend.)
"""
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional, Tuple

from ..config import loader as config_loader

# Token: optional 'score' keyword between Q-id and operator. Unicode ≥/≤ supported.
_ATOM_RE = re.compile(
    r"Q(\d+)\s*(?:score\s*)?(\u2265|\u2264|>=|<=|>|<|==|!=|=)\s*(\d+)"
)
_OP_NORMALIZE = {
    "\u2265": ">=",  # ≥
    "\u2264": "<=",  # ≤
    "=":      "==",
}


class StructuredConditionError(ValueError):
    """Raised when a condition string declared as structured cannot be parsed.
    Caller (the evaluator) treats this as fail-closed for that rule — the rule
    is marked not_executable with the parse error captured.
    """


def parse_atom(s: str) -> Tuple[str, str, int]:
    """Parse one atom into (qid, normalized_op, threshold). Whitespace-tolerant."""
    m = _ATOM_RE.fullmatch(s.strip())
    if not m:
        raise StructuredConditionError(f"atom not recognized: {s!r}")
    qid = f"Q{m.group(1)}"
    op = _OP_NORMALIZE.get(m.group(2), m.group(2))
    threshold = int(m.group(3))
    return qid, op, threshold


def parse_condition(condition: str) -> List[Tuple[str, str, int]]:
    """Parse a Cross-Question condition into a conjunction of atoms.

    `A AND B AND C` → [atom(A), atom(B), atom(C)]. Whitespace around AND is
    tolerated; case-sensitive 'AND' (matches the certified rules).

    Raises StructuredConditionError on any unparseable atom.
    """
    if not condition or not isinstance(condition, str):
        raise StructuredConditionError("empty condition")
    atoms_raw = re.split(r"\s+AND\s+", condition.strip())
    if not atoms_raw:
        raise StructuredConditionError("no atoms after AND-split")
    return [parse_atom(a) for a in atoms_raw]


def _apply(op: str, lhs: int, rhs: int) -> bool:
    if op == ">=":
        return lhs >= rhs
    if op == "<=":
        return lhs <= rhs
    if op == ">":
        return lhs > rhs
    if op == "<":
        return lhs < rhs
    if op == "==":
        return lhs == rhs
    if op == "!=":
        return lhs != rhs
    raise StructuredConditionError(f"unsupported op: {op}")


def evaluate_contradictions(
    responses_by_qid: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Evaluate every contradiction rule against the snapshot.

    Returns:
        {
          "fired":              [<dict per fired rule>],
          "not_fired":          [<dict per executed-but-not-fired rule>],
          "not_executable":     [<dict per rule with no structured condition>],
          "contradiction_coverage": "partial",  # always "partial" until C001–C092 certified
          "executable_count": int,
          "fired_count": int,
          "total_rules": int,
        }
    """
    re_doc = config_loader.get_rules_engine()
    rules = re_doc.get("contradiction_rules", [])

    fired: List[Dict[str, Any]] = []
    not_fired: List[Dict[str, Any]] = []
    not_executable: List[Dict[str, Any]] = []

    for rule in rules:
        rule_id = rule["contradiction_rule_id"]
        # Sprint 4 contract: ONLY Cross-Question rules execute.
        if rule.get("rule_type") != "Cross-Question":
            not_executable.append({
                "contradiction_rule_id": rule_id,
                "contradiction_label": rule.get("contradiction_label"),
                "rule_type": rule.get("rule_type"),
                "reason": "not_executable_pending_structured_condition",
                "raw_condition": rule.get("condition"),
            })
            continue

        # Cross-Question rules have a structured condition. Parse.
        try:
            atoms = parse_condition(rule.get("condition") or "")
        except StructuredConditionError as e:
            not_executable.append({
                "contradiction_rule_id": rule_id,
                "contradiction_label": rule.get("contradiction_label"),
                "rule_type": "Cross-Question",
                "reason": "structured_condition_parse_failed",
                "parse_error": str(e),
                "raw_condition": rule.get("condition"),
            })
            continue

        # Evaluate every atom; ALL must hold (conjunction).
        atom_results: List[Dict[str, Any]] = []
        all_hold = True
        for qid, op, threshold in atoms:
            resp = responses_by_qid.get(qid)
            score = resp.get("normalized_score") if resp else None
            excluded = bool(resp.get("excluded_from_scoring") or resp.get("is_na")) if resp else True
            if score is None or excluded:
                # Insufficient information for this atom → cannot fire.
                all_hold = False
                atom_results.append({
                    "qid": qid, "op": op, "threshold": threshold,
                    "score": score, "result": "insufficient_information",
                })
                continue
            holds = _apply(op, int(score), threshold)
            atom_results.append({
                "qid": qid, "op": op, "threshold": threshold,
                "score": int(score), "result": "hold" if holds else "fail",
            })
            if not holds:
                all_hold = False

        emit = {
            "contradiction_rule_id": rule_id,
            "contradiction_label": rule.get("contradiction_label"),
            "rule_type": "Cross-Question",
            "severity": rule.get("severity"),
            "output_audience": rule.get("output_audience"),
            "narrative_template": rule.get("narrative_template"),
            "score_impact": rule.get("score_impact"),
            "canonical_attribute_ids": rule.get("canonical_attribute_ids", []),
            "trigger_questions": rule.get("trigger_questions", []),
            "atoms": atom_results,
        }
        (fired if all_hold else not_fired).append(emit)

    return {
        "fired": fired,
        "not_fired": not_fired,
        "not_executable": not_executable,
        "contradiction_coverage": "partial",
        "executable_count": len(fired) + len(not_fired),
        "fired_count": len(fired),
        "total_rules": len(rules),
        "pending_structured_condition_count": len(not_executable),
    }
