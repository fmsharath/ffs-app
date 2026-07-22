"""Deterministic generator for readiness_composite_rule_v1.json.

Sprint 5 activation — first Sprint 5 engine.

Compatibility class: BACKWARD COMPATIBLE (additive canonical output;
synthetic golden fixture refresh under R11 ruling A, 2026-06-16).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = REPO_ROOT / "backend" / "v3" / "config" / "readiness_composite_rule_v1.json"

ARTIFACT = {
    "artifact": "readiness_composite_rule_v1",
    "artifact_version": "1.0.0",
    "compatibility_class": "backward_compatible",
    "status": "CERTIFIED",
    "generator": "scripts/readiness_composite_rule_v1_generate.py",
    "governance_refs": [
        "memory/recovery_drafts/readiness_engine_spec_v1.draft.md",
        "memory/recovery_drafts/readiness_thresholds_v1.draft.md",
        "memory/recovery_drafts/_ac_decisions_ledger.md",
        "memory/ffq_v3_engine_activation_workflow.md",
    ],
    "grain": {
        "aggregate": "arithmetic_mean_of_dim_scores",
        "arity": 5,
        "dim_order": [
            "Awareness", "Willingness", "Openness", "Accountability", "Capacity for Change",
        ],
        "dim_rule_ids_in_order": [
            "READY_RULE_001", "READY_RULE_002", "READY_RULE_003", "READY_RULE_004", "READY_RULE_005",
        ],
        "insufficient_information_condition": "any_dim_status_not_valid",
    },
    "cascade": [
        {"state_id": "READY_004", "state_label": "Exceptional",
         "predicate": {"op": ">=", "lhs": "readiness_dim_mean", "rhs_symbol": "T_EXCEPTIONAL"}},
        {"state_id": "READY_003", "state_label": "High",
         "predicate": {"op": ">=", "lhs": "readiness_dim_mean", "rhs_symbol": "T_HIGH"}},
        {"state_id": "READY_002", "state_label": "Medium",
         "predicate": {"op": ">=", "lhs": "readiness_dim_mean", "rhs_symbol": "T_MEDIUM"}},
        {"state_id": "READY_001", "state_label": "Low",
         "predicate": {"op": "otherwise"}},
    ],
    "thresholds": {
        "T_MEDIUM":      26.3810,
        "T_HIGH":        55.1834,
        "T_EXCEPTIONAL": 74.5342,
        "provenance": "midpoints_of_adjacent_state_gaps_from_gvd_50_cvcs",
    },
    "canonical_invariant": "exactly_one_composite_state",
    "canonical_output_shape": {
        "executable": True,
        "state_id":              "one_of:READY_001|READY_002|READY_003|READY_004|insufficient_information",
        "state_label":           "corresponding_label_string",
        "readiness_dim_mean":    "float_in_[0.0,100.0]_or_null_when_insufficient",
        "readiness_dim_scores":  "ordered_5tuple_of_float_or_null_matching_dim_order",
    },
    "fail_closed_semantics": {
        "insufficient_information_state_id":    "insufficient_information",
        "insufficient_information_state_label": "Insufficient Information",
        "trigger":                              "any_dim_status_is_INSUFFICIENT_INFORMATION",
    },
    "governed_dependencies": [{"artifact": "rules_engine", "version": "3.0.0"}],
}


def _canonical_bytes(obj) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def main() -> None:
    payload = _canonical_bytes(ARTIFACT)
    sha = hashlib.sha256(payload).hexdigest()
    final = dict(ARTIFACT)
    final["artifact_sha256"] = sha
    OUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    OUT_PATH.write_bytes(_canonical_bytes(final))
    print(f"wrote {OUT_PATH}")
    print(f"file_sha256: {hashlib.sha256(OUT_PATH.read_bytes()).hexdigest()}")


if __name__ == "__main__":
    main()
