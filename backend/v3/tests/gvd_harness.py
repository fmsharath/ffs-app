"""GVD Test Harness — Sprint 3 regression firewall.

Architecture Council directive: every CI run must execute

    GVD → Rules Engine → Canonical outputs → Golden comparison

and fail the build if any canonical output diverges.

This module wires the harness in two parts:

  1. Synthetic snapshot generators — deterministic input fixtures (one
     "all-7s", one "all-1s", one mixed, plus any GVD Golden Dataset cases
     once fully wired in Sprint 4+).
  2. Pipeline runner + golden comparator — runs the scoring_pipeline against
     each fixture and asserts the canonical outputs (overall_ffq, pillar
     scores, behaviour labels, readiness, financial age, ATTR aggregations)
     against the locked golden file.

Sprint 3 ships the smoke harness — 3 synthetic snapshots. Sprint 4+ extends
this to the 50-case GVD dataset (FFQ_Golden_Validation_Dataset_v1_0.xlsx).

Usage:
    pytest /app/backend/v3/tests/test_gvd_harness.py
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

GOLDEN_DIR = Path(__file__).parent / "goldens"
GOLDEN_DIR.mkdir(exist_ok=True)


def synthetic_snapshot_all_high() -> Dict[str, Dict[str, Any]]:
    """Every question answered with score=7 (best possible)."""
    return {
        f"Q{i}": {"normalized_score": 7, "excluded_from_scoring": False, "is_na": False}
        for i in range(1, 25)
    }


def synthetic_snapshot_all_low() -> Dict[str, Dict[str, Any]]:
    """Every question answered with score=1 (worst)."""
    return {
        f"Q{i}": {"normalized_score": 1, "excluded_from_scoring": False, "is_na": False}
        for i in range(1, 25)
    }


def synthetic_snapshot_mixed() -> Dict[str, Dict[str, Any]]:
    """Deterministic mixed scores — 1..7 cycling across questions."""
    out: Dict[str, Dict[str, Any]] = {}
    for i in range(1, 25):
        score = ((i - 1) % 7) + 1
        out[f"Q{i}"] = {"normalized_score": score, "excluded_from_scoring": False, "is_na": False}
    return out


def synthetic_snapshot_with_nas() -> Dict[str, Dict[str, Any]]:
    """Mixed snapshot but Q3, Q7, Q11, Q17 are N/A (excluded)."""
    snap = synthetic_snapshot_mixed()
    for qid in ("Q3", "Q7", "Q11", "Q17"):
        snap[qid] = {"normalized_score": None, "excluded_from_scoring": True, "is_na": True}
    return snap


FIXTURES = {
    "all_high":  synthetic_snapshot_all_high,
    "all_low":   synthetic_snapshot_all_low,
    "mixed":     synthetic_snapshot_mixed,
    "with_nas":  synthetic_snapshot_with_nas,
}


def compute_signature(result: Dict[str, Any]) -> Dict[str, Any]:
    """Reduce a full pipeline result into the signature compared by golden."""
    return {
        "overall_ffq": result["overall_ffq"],
        "score_band_id": (result["score_band"] or {}).get("score_band_id"),
        "pillar_scores": [
            {"pillar": p["pillar"], "status": p["status"], "pillar_score": p["pillar_score"]}
            for p in result["pillar_scores"]
        ],
        "behaviour_labels_count": len(result["behaviour_labels"]),
        "readiness_summary": [
            {"dim": r["readiness_dimension"], "band": r["band"], "value": r["value"]}
            for r in result["readiness"]
        ],
        "financial_age_score": result["financial_age"].get("financial_age_score"),
        "financial_age_band_id": (result["financial_age"].get("band") or {}).get("age_band_id"),
        "attr_aggregations_count": len(result["attr_aggregations"]),
    }


def golden_path(fixture_name: str) -> Path:
    return GOLDEN_DIR / f"{fixture_name}.golden.json"


def load_golden(fixture_name: str) -> Dict[str, Any] | None:
    p = golden_path(fixture_name)
    if not p.exists():
        return None
    with p.open("r", encoding="utf-8") as fp:
        return json.load(fp)


def save_golden(fixture_name: str, signature: Dict[str, Any]) -> None:
    p = golden_path(fixture_name)
    with p.open("w", encoding="utf-8") as fp:
        json.dump(signature, fp, indent=2, sort_keys=True)
