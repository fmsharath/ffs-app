"""Sprint 4 — Reflection Gap generator.

Per Architecture Council directive:
  - Maximum 3 Reflection Gaps per assessment.
  - Reflection Gaps are derived from FIRED contradictions only.
  - Until C001–C092 are certified with structured conditions, every assessment
    output carries `contradiction_coverage: "partial"`.

Sprint 4 input: contradiction_evaluator output.
Sprint 4 output: ordered list of ≤3 ReflectionGap records.

Ranking (deterministic):
  1. Severity rank: High → Medium → Low → (other)
  2. Number of canonical attributes touched (more → higher priority)
  3. Rule order in rules_engine.json (stable tiebreak)
"""
from __future__ import annotations

from typing import Any, Dict, List

MAX_REFLECTION_GAPS = 3
_SEVERITY_RANK = {"High": 0, "Medium": 1, "Low": 2}


def _severity_key(rec: Dict[str, Any]) -> tuple:
    sev = (rec.get("severity") or "").strip()
    return (
        _SEVERITY_RANK.get(sev, 99),
        -len(rec.get("canonical_attribute_ids") or []),
        rec.get("contradiction_rule_id"),
    )


def generate_reflection_gaps(
    contradiction_result: Dict[str, Any],
) -> Dict[str, Any]:
    """Deterministically rank fired contradictions and pick top N (≤3).

    Returns:
        {
          "reflection_gaps":         [<≤3 reflection gap records>],
          "candidate_count":         <total fired contradictions>,
          "contradiction_coverage":  "partial",  # propagated from evaluator
          "max_allowed":             MAX_REFLECTION_GAPS,
        }
    """
    fired = list(contradiction_result.get("fired", []))
    fired.sort(key=_severity_key)
    top = fired[:MAX_REFLECTION_GAPS]

    gaps: List[Dict[str, Any]] = []
    for idx, rec in enumerate(top):
        gaps.append({
            "reflection_gap_id": f"RG_{idx + 1:02d}",
            "source_contradiction_rule_id": rec["contradiction_rule_id"],
            "label": rec.get("contradiction_label"),
            "severity": rec.get("severity"),
            "canonical_attribute_ids": rec.get("canonical_attribute_ids", []),
            "trigger_questions": rec.get("trigger_questions", []),
            "narrative_template": rec.get("narrative_template"),
            "rank": idx + 1,
        })

    return {
        "reflection_gaps": gaps,
        "candidate_count": len(fired),
        "contradiction_coverage": contradiction_result.get("contradiction_coverage", "partial"),
        "max_allowed": MAX_REFLECTION_GAPS,
    }
