"""Sprint 5 — Pending-Artifact Engine Stubs.

These engines are the deterministic Sprint 5 outputs (Financial Identity,
Primary FLN, Archetype, Behavioural Readiness composite, Financial Age
confidence). They are intentionally NON-EXECUTABLE until their corresponding
governed mapping artifacts land.

Per Architecture Council directive (2026-06-15):
  "If mappings do not exist: mark Sprint 5 blocked for that engine and surface
   the exact missing artifact. Do not invent fallback rules."

Each engine emits a uniform record:
    { "executable": false, "reason": "pending_artifact:<artifact_file>",
      "specification": "<memory path to mapping spec>" }

Forward-compatible contract: when the certified artifact arrives, the engine
implementation swaps in derivation logic. Result shape grows additively —
the `executable: false` envelope becomes `executable: true` plus the
artifact-specific output keys. No schema migrations required.

Provenance: every stub returns its expected artifact name + path to the
governance spec, so the front-end and CRM can render "Awaiting certification"
states correctly today.
"""
from __future__ import annotations

from typing import Any, Dict


# Catalogue of Sprint 5 engines + their blocking artifacts + spec paths.
# Adding/renaming entries here is the ONLY place to change Sprint 5 status.
SPRINT5_ENGINE_CATALOGUE: Dict[str, Dict[str, str]] = {
    "financial_identity": {
        "missing_artifact": "fln_identity_mapping_v1.json",
        "spec_path": "/app/memory/ffq_v3_fln_identity_mapping_spec.md",
        "depends_on": "primary_fln",
        "canonical_invariant": "exactly_one_identity",
    },
    "primary_fln": {
        "missing_artifact": "reflection_gap_fln_mapping_v1.json",
        "spec_path": "/app/memory/ffq_v3_reflection_gap_fln_mapping_spec.md",
        "depends_on": "contradictions+reflection_gaps",
        "canonical_invariant": "exactly_one_primary_fln",
    },
    "archetype": {
        "missing_artifact": "archetype_conditions_v1.json",
        "spec_path": "/app/memory/ffq_v3_archetype_conditions_spec.md",
        "depends_on": "attr_store+contradictions",
        "canonical_invariant": "exactly_one_archetype_identity_wins_ties",
    },
    "behavioural_readiness": {
        "missing_artifact": "readiness_composite_rule_v1.json",
        "spec_path": "/app/memory/ffq_v3_readiness_composite_rule_spec.md",
        "depends_on": "per_dimension_readiness",
        "canonical_invariant": "exactly_one_composite_state",
    },
    "financial_age_confidence": {
        "missing_artifact": "financial_age_confidence_rule_v1.json",
        "spec_path": "/app/memory/ffq_v3_financial_age_confidence_rule_spec.md",
        "depends_on": "pipeline_evidence_quality",
        "canonical_invariant": "exactly_one_confidence_label",
    },
}


def _pending(engine_key: str) -> Dict[str, Any]:
    """Uniform pending-artifact record."""
    spec = SPRINT5_ENGINE_CATALOGUE[engine_key]
    return {
        "executable": False,
        "reason": f"pending_artifact:{spec['missing_artifact']}",
        "missing_artifact": spec["missing_artifact"],
        "specification": spec["spec_path"],
        "depends_on": spec["depends_on"],
        "canonical_invariant": spec["canonical_invariant"],
        # Forward-compatible: when the engine becomes executable, the next
        # keys land here without breaking existing consumers.
        "output": None,
    }


def evaluate_financial_identity(_pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until fln_identity_mapping_v1.json is certified."""
    return _pending("financial_identity")


def evaluate_primary_fln(_pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until reflection_gap_fln_mapping_v1.json is certified."""
    return _pending("primary_fln")


def evaluate_archetype(_pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until archetype_conditions_v1.json is certified."""
    return _pending("archetype")


def evaluate_behavioural_readiness(_pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until readiness_composite_rule_v1.json is certified."""
    return _pending("behavioural_readiness")


def evaluate_financial_age_confidence(_pipeline_result: Dict[str, Any]) -> Dict[str, Any]:
    """STUB — returns pending until financial_age_confidence_rule_v1.json is certified."""
    return _pending("financial_age_confidence")


def engine_status_block() -> Dict[str, Dict[str, str]]:
    """Returns the `sprint5_engine_status` dict that gets stamped on every
    /finalize response. As artifacts land, executable flips per-engine.
    """
    out: Dict[str, Dict[str, str]] = {}
    for key, spec in SPRINT5_ENGINE_CATALOGUE.items():
        out[key] = {
            "executable": False,
            "missing_artifact": spec["missing_artifact"],
            "specification": spec["spec_path"],
        }
    return out
