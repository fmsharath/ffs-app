"""Sprint 5 — Pending-Artifact Engine Stubs.

These engines are the deterministic Sprint 5 outputs (Financial Identity,
Primary FLN, Archetype, Behavioural Readiness composite, Financial Age
confidence). They are intentionally NON-EXECUTABLE until their corresponding
governed mapping artifacts land.

Per Architecture Council directive (2026-06-15):
  "If mappings do not exist: mark Sprint 5 blocked for that engine and surface
   the exact missing artifact. Do not invent fallback rules."

Per Architecture Council directive (2026-06-15, dependency cascade):
  "Identity should not merely execute after FLN; it should explicitly declare
   its dependency on FLN in the boot/runtime contract. If FLN is
   non-executable or invalid, Identity must fail closed rather than derive
   independently."

Each engine emits a uniform record:
    { "executable": false, "reason": "<one of>",
      "specification": "<memory path to mapping spec>" }

reason precedence (most-specific wins):
    dependency_unmet:<upstream_engine>     # an upstream engine is itself non-executable
    pending_artifact:<artifact_file>       # this engine's own artifact not yet certified

Forward-compatible contract: when the certified artifact arrives, the engine
implementation swaps in derivation logic. Result shape grows additively —
the `executable: false` envelope becomes `executable: true` plus the
artifact-specific output keys. No schema migrations required.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


# Catalogue of Sprint 5 engines + their blocking artifacts + spec paths
# + hard runtime dependencies (other engine keys that must be executable).
# Adding/renaming entries here is the ONLY place to change Sprint 5 status.
SPRINT5_ENGINE_CATALOGUE: Dict[str, Dict[str, Any]] = {
    "financial_identity": {
        "missing_artifact": "fln_identity_mapping_v1.json",
        "spec_path": "/app/memory/ffq_v3_fln_identity_mapping_spec.md",
        "depends_on": "primary_fln",
        # Hard runtime dependency: Identity MUST fail closed if FLN is unexecutable.
        # AC directive 2026-06-15.
        "hard_runtime_deps": ["primary_fln"],
        "canonical_invariant": "exactly_one_identity",
    },
    "primary_fln": {
        "missing_artifact": "reflection_gap_fln_mapping_v1.json",
        "spec_path": "/app/memory/ffq_v3_reflection_gap_fln_mapping_spec.md",
        "depends_on": "contradictions+reflection_gaps",
        "hard_runtime_deps": [],
        "canonical_invariant": "exactly_one_primary_fln",
    },
    "archetype": {
        "missing_artifact": "archetype_conditions_v1.json",
        "spec_path": "/app/memory/ffq_v3_archetype_conditions_spec.md",
        "depends_on": "attr_store+contradictions",
        "hard_runtime_deps": [],
        "canonical_invariant": "exactly_one_archetype_identity_wins_ties",
    },
    "behavioural_readiness": {
        "missing_artifact": "readiness_composite_rule_v1.json",
        "spec_path": "/app/memory/ffq_v3_readiness_composite_rule_spec.md",
        "depends_on": "per_dimension_readiness",
        "hard_runtime_deps": [],
        "canonical_invariant": "exactly_one_composite_state",
    },
    "financial_age_confidence": {
        "missing_artifact": "financial_age_confidence_rule_v1.json",
        "spec_path": "/app/memory/ffq_v3_financial_age_confidence_rule_spec.md",
        "depends_on": "pipeline_evidence_quality",
        "hard_runtime_deps": [],
        "canonical_invariant": "exactly_one_confidence_label",
    },
}


def _unmet_deps(engine_key: str, pipeline_result: Dict[str, Any]) -> List[str]:
    """Return declared hard_runtime_deps engines currently non-executable.
    Empty list = all dependencies satisfied (or none declared).
    """
    spec = SPRINT5_ENGINE_CATALOGUE[engine_key]
    unmet: List[str] = []
    for dep_key in spec.get("hard_runtime_deps", []):
        dep_output = pipeline_result.get(dep_key)
        if not isinstance(dep_output, dict) or not dep_output.get("executable", False):
            unmet.append(dep_key)
    return unmet


def _pending(engine_key: str, pipeline_result: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Uniform pending-artifact record.

    Reason precedence: dependency_unmet > pending_artifact. If any hard
    runtime dependency is non-executable, surface that BEFORE the artifact
    pending reason — fail-closed cascade.
    """
    spec = SPRINT5_ENGINE_CATALOGUE[engine_key]
    pipeline_result = pipeline_result or {}

    unmet = _unmet_deps(engine_key, pipeline_result)
    if unmet:
        reason = f"dependency_unmet:{unmet[0]}"
    else:
        reason = f"pending_artifact:{spec['missing_artifact']}"

    return {
        "executable": False,
        "reason": reason,
        "missing_artifact": spec["missing_artifact"],
        "specification": spec["spec_path"],
        "depends_on": spec["depends_on"],
        "hard_runtime_deps": list(spec.get("hard_runtime_deps", [])),
        "unmet_dependencies": unmet,
        "canonical_invariant": spec["canonical_invariant"],
        "output": None,
    }


def evaluate_financial_identity(pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until fln_identity_mapping_v1.json is certified.

    Hard runtime dependency on primary_fln (AC directive 2026-06-15):
    if FLN is non-executable, this engine returns `dependency_unmet:primary_fln`
    regardless of Identity's own artifact status.
    """
    return _pending("financial_identity", pipeline_result)


def evaluate_primary_fln(pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until reflection_gap_fln_mapping_v1.json is certified."""
    return _pending("primary_fln", pipeline_result)


def evaluate_archetype(pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until archetype_conditions_v1.json is certified."""
    return _pending("archetype", pipeline_result)


def evaluate_behavioural_readiness(pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until readiness_composite_rule_v1.json is certified."""
    return _pending("behavioural_readiness", pipeline_result)


def evaluate_financial_age_confidence(pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until financial_age_confidence_rule_v1.json is certified."""
    return _pending("financial_age_confidence", pipeline_result)


def engine_status_block() -> Dict[str, Dict[str, Any]]:
    """Returns the `sprint5_engine_status` dict stamped on every /finalize
    response. As artifacts land, executable flips per-engine.
    """
    out: Dict[str, Dict[str, Any]] = {}
    for key, spec in SPRINT5_ENGINE_CATALOGUE.items():
        out[key] = {
            "executable": False,
            "missing_artifact": spec["missing_artifact"],
            "specification": spec["spec_path"],
            "hard_runtime_deps": list(spec.get("hard_runtime_deps", [])),
        }
    return out
