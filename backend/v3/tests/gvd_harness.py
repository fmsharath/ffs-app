"""GVD Test Harness — Sprint 3 Upgrade: 50 certified cases.

Architecture Council directive: every CI run must execute

    GVD → Rules Engine → Canonical outputs → Golden comparison

and fail the build if any canonical output diverges from the certified
50-case Golden Validation Dataset.

Sprint 3 scope comparison:
  - For every CVC, run the scoring_pipeline against the case's
    `input_responses` and compare:
        canonical_attr_store (band per ATTR_*) ←→ case["expected_attr_store"]
  - Pass = every ATTR's pipeline-derived band matches the certified band.
  - Sprint 4 will extend the comparator to DI bands + reflection gaps + CRP.

Canonical Replay invariant (separate test):
  - Run the same pipeline twice on the same snapshot → identical
    `replay_fingerprint`. No randomness. No timestamp leakage. No ordering
    dependence.
"""
from __future__ import annotations

from typing import Any, Dict, List

# --------------------------------------------------------------------------
# Synthetic helpers (kept for unit/edge tests; superseded by GVD goldens for
# regression).
# --------------------------------------------------------------------------
def synthetic_snapshot_all_high() -> Dict[str, Dict[str, Any]]:
    return {f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
            for i in range(1, 25)}


def synthetic_snapshot_all_low() -> Dict[str, Dict[str, Any]]:
    return {f"Q{i}": {"normalized_score": 1, "excluded_from_scoring": False, "is_na": False}
            for i in range(1, 25)}


def synthetic_snapshot_mixed() -> Dict[str, Dict[str, Any]]:
    return {f"Q{i}": {"normalized_score": ((i - 1) % 7) + 1,
                       "excluded_from_scoring": False, "is_na": False}
            for i in range(1, 25)}


def synthetic_snapshot_with_nas() -> Dict[str, Dict[str, Any]]:
    snap = synthetic_snapshot_mixed()
    for qid in ("Q3", "Q7", "Q11", "Q17"):
        snap[qid] = {"normalized_score": None, "excluded_from_scoring": True, "is_na": True}
    return snap


SYNTHETIC_FIXTURES = {
    "all_high":  synthetic_snapshot_all_high,
    "all_low":   synthetic_snapshot_all_low,
    "mixed":     synthetic_snapshot_mixed,
    "with_nas":  synthetic_snapshot_with_nas,
}


# --------------------------------------------------------------------------
# GVD case → pipeline input adapter
# --------------------------------------------------------------------------
def gvd_case_to_responses(case: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
    """Convert a GVD case's `input_responses` (Q1..Q24 → 1..7) into the
    `responses_by_qid` shape the pipeline accepts."""
    out: Dict[str, Dict[str, Any]] = {}
    for qid, score in (case.get("input_responses") or {}).items():
        if score is None:
            out[qid] = {"normalized_score": None, "excluded_from_scoring": True, "is_na": True}
        else:
            out[qid] = {"normalized_score": int(score), "excluded_from_scoring": False, "is_na": False}
    return out


# --------------------------------------------------------------------------
# Pipeline-output → ATTR band map (for comparison against expected_attr_store)
# --------------------------------------------------------------------------
def collapse_attr_bands(result: Dict[str, Any]) -> Dict[str, str]:
    """Pipeline emits MANY AttrAggregation records (one per BAR row × ATTR).
    For each canonical ATTR we collapse to a single band using the most-common
    (modal) band across all rows that reference that ATTR. Deterministic
    tiebreak: order is `High > Medium > Low`.
    """
    from collections import Counter
    by_attr: Dict[str, List[str]] = {}
    for agg in result.get("attr_aggregations", []):
        if agg.get("band"):
            by_attr.setdefault(agg["attribute_id"], []).append(agg["band"])
    out: Dict[str, str] = {}
    order = {"High": 0, "Medium": 1, "Low": 2}
    for attr_id, bands in by_attr.items():
        c = Counter(bands)
        # Mode with deterministic tiebreak
        top_count = max(c.values())
        candidates = [b for b, cnt in c.items() if cnt == top_count]
        candidates.sort(key=lambda b: order.get(b, 99))
        out[attr_id] = candidates[0]
    return out


def diff_attr_store(actual_bands: Dict[str, str], expected: Dict[str, str]) -> List[str]:
    """Return list of mismatch descriptors. Empty list = perfect match.

    Compares every ATTR in `expected` (the GVD-certified subset) to its
    pipeline-derived band. Extra pipeline-derived ATTRs not in `expected`
    are NOT compared (the GVD certifies a specific subset per case).
    """
    diffs: List[str] = []
    for attr_id, expected_band in expected.items():
        if expected_band is None:
            continue
        actual = actual_bands.get(attr_id)
        if actual != expected_band:
            diffs.append(f"{attr_id}: expected={expected_band!r} actual={actual!r}")
    return diffs
