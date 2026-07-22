"""AINC deterministic prose renderer — Sprint 6 executable scaffold.

Reads persisted `canonical_outputs`. Emits prose ONLY for blocks whose
upstream engines are certified and executable. Every block that references
an inactive Sprint 5 engine (`primary_fln`, `financial_identity`,
`archetype`, `financial_age_confidence`) returns `pending_reason` set and
`prose=None`.

Purity contract:
  - Same `canonical_outputs` input → byte-identical block output.
  - No LLM, no derivation, no invention.
  - Every prose string is a template keyed by a certified categorical value
    or a numeric interpolation from a certified scalar. No behavioural
    conclusions are synthesised in this module.

Plug-in architecture (Backward Compatible):
  - `BLOCK_SPECS` fixes each block's canonical-output dependencies and its
    activation gate (`requires_engines`). Adding a new engine to a block
    does not change the API — the block simply transitions from
    `pending_reason` to prose once its gate opens.
  - Template functions consume `canonical_outputs` fields; adding new
    fields is additive under the existing `canonical_output_keys` contract.
"""
from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Block taxonomy — locked structure. Extend by appending; do not rename.
# ---------------------------------------------------------------------------
#
# Each block declares:
#   canonical_output_keys : keys read from canonical_outputs (for consumer
#                           layout planning + AINC "why" transparency).
#   requires_engines      : list of canonical_output keys whose sub-object
#                           MUST have `executable == True` before the block
#                           can render. If any listed engine is stub/absent,
#                           the block returns pending_reason.
#
# Engines listed as `requires_engines` must reflect what THIS module actually
# reads at render time — never speculative dependencies.
#
BLOCK_SPECS: Dict[str, Dict[str, Any]] = {
    "overall_score": {
        "canonical_output_keys": ["overall_ffq"],
        "requires_engines": [],  # Sprint 3
    },
    "pillar_strengths": {
        "canonical_output_keys": ["pillar_scores"],
        "requires_engines": [],  # Sprint 3
    },
    "financial_age": {
        "canonical_output_keys": ["financial_age"],
        "requires_engines": [],  # Sprint 3 band; confidence is separate below
    },
    "behavioural_readiness": {
        "canonical_output_keys": ["behavioural_readiness"],
        "requires_engines": ["behavioural_readiness"],  # Sprint 5 (active)
    },
    # Blocks below are gated by Sprint 5 engines still in stub state.
    "opening_identity": {
        "canonical_output_keys": ["financial_identity", "archetype", "overall_ffq"],
        "requires_engines": ["financial_identity", "archetype"],
    },
    "primary_fln": {
        "canonical_output_keys": ["primary_fln"],
        "requires_engines": ["primary_fln"],
    },
    "growth_edges": {
        "canonical_output_keys": ["contradictions", "reflection_gaps"],
        "requires_engines": ["primary_fln"],  # gated by FLN mapping availability
    },
    "age_confidence": {
        "canonical_output_keys": ["financial_age", "financial_age_confidence"],
        "requires_engines": ["financial_age_confidence"],
    },
}


BLOCK_ORDER: Tuple[str, ...] = (
    "overall_score",
    "opening_identity",
    "financial_age",
    "age_confidence",
    "pillar_strengths",
    "behavioural_readiness",
    "primary_fln",
    "growth_edges",
)


# ---------------------------------------------------------------------------
# Engine gating
# ---------------------------------------------------------------------------
def _is_engine_active(canonical_outputs: Dict[str, Any], engine_key: str) -> bool:
    val = canonical_outputs.get(engine_key)
    if isinstance(val, dict):
        return val.get("executable") is True
    return False


def _pending_reason_for(engine_key: str) -> str:
    """Deterministic pending reason per engine. Matches the pattern used by
    Sprint 5 stubs (`pending_artifact:*.json`) so downstream layout code can
    treat both consistently.
    """
    _ARTIFACT_MAP = {
        "primary_fln": "reflection_gap_fln_mapping_v1.json",
        "financial_identity": "fln_identity_mapping_v1.json",
        "archetype": "archetype_conditions_v1.json",
        "financial_age_confidence": "financial_age_confidence_rule_v1.json",
        "behavioural_readiness": "readiness_composite_rule_v1.json",
    }
    return f"pending_artifact:{_ARTIFACT_MAP.get(engine_key, engine_key)}"


# ---------------------------------------------------------------------------
# Template functions — pure, deterministic, categorical-or-numeric only
# ---------------------------------------------------------------------------
def _tpl_overall_score(co: Dict[str, Any]) -> Optional[str]:
    ffq = co.get("overall_ffq") or {}
    score = ffq.get("overall_ffq_score")
    status = ffq.get("status")
    if score is None or status != "VALID":
        return None
    valid = ffq.get("valid_pillar_count")
    total = ffq.get("total_pillar_count")
    return (
        f"Overall FFQ score: {score:.1f} / 100 "
        f"(computed from {valid} of {total} valid pillars)."
    )


def _tpl_pillar_strengths(co: Dict[str, Any]) -> Optional[str]:
    pillars = co.get("pillar_scores") or []
    valid = [
        p for p in pillars
        if p.get("pillar_score") is not None and p.get("status") == "VALID"
    ]
    if not valid:
        return None
    ranked = sorted(valid, key=lambda p: (-p["pillar_score"], p.get("pillar", "")))
    top = ranked[: min(2, len(ranked))]
    parts = [f"{p['pillar']} ({p['pillar_score']:.1f})" for p in top]
    return f"Highest-scoring pillars: {', '.join(parts)}."


def _tpl_financial_age(co: Dict[str, Any]) -> Optional[str]:
    age = co.get("financial_age") or {}
    band = age.get("band") or {}
    band_id = band.get("age_band_id")
    label = band.get("financial_age_label")
    rng = band.get("range")
    score = age.get("financial_age_score")
    status = age.get("status")
    if not band_id or status != "VALID" or score is None:
        return None
    return (
        f"Financial-age band: {band_id} — {label} (range {rng}); "
        f"underlying maturity score {score:.1f}."
    )


def _tpl_behavioural_readiness(co: Dict[str, Any]) -> Optional[str]:
    br = co.get("behavioural_readiness") or {}
    state_id = br.get("state_id")
    dim_mean = br.get("readiness_dim_mean")
    STATE_TEMPLATES = {
        "READY_004": (
            "Behavioural readiness: READY_004 Exceptional. "
            "All five readiness dimensions score consistently high "
            "(dim mean {dm:.1f})."
        ),
        "READY_003": (
            "Behavioural readiness: READY_003 High. "
            "The majority of readiness dimensions score in the higher range "
            "(dim mean {dm:.1f})."
        ),
        "READY_002": (
            "Behavioural readiness: READY_002 Medium. "
            "Readiness dimensions are mixed "
            "(dim mean {dm:.1f})."
        ),
        "READY_001": (
            "Behavioural readiness: READY_001 Low. "
            "Readiness dimensions score consistently in the developing range "
            "(dim mean {dm:.1f})."
        ),
        "insufficient_information": (
            "Behavioural readiness cannot be assessed — "
            "one or more readiness dimensions lack sufficient evidence."
        ),
    }
    tmpl = STATE_TEMPLATES.get(state_id)
    if tmpl is None:
        # Governance-level invariant break: fail loud rather than invent.
        raise AssertionError(f"unknown readiness state_id: {state_id!r}")
    if state_id == "insufficient_information":
        return tmpl
    return tmpl.format(dm=dim_mean if dim_mean is not None else float("nan"))


# Placeholders — never invoked; the gate refuses. Kept for symmetry.
def _tpl_unreachable(_co: Dict[str, Any]) -> Optional[str]:  # pragma: no cover
    raise AssertionError("blocked block reached template — gate logic bug")


_BLOCK_TEMPLATES: Dict[str, Callable[[Dict[str, Any]], Optional[str]]] = {
    "overall_score":         _tpl_overall_score,
    "pillar_strengths":      _tpl_pillar_strengths,
    "financial_age":         _tpl_financial_age,
    "behavioural_readiness": _tpl_behavioural_readiness,
    # Gated blocks — template never runs while their engine is stub.
    "opening_identity":      _tpl_unreachable,
    "primary_fln":           _tpl_unreachable,
    "growth_edges":          _tpl_unreachable,
    "age_confidence":        _tpl_unreachable,
}


# Data-level pending reason when the block's engine is active but the
# certified data is not usable (VALID) yet. Distinct from
# `pending_artifact:*` (engine not activated).
def _data_pending_reason_for(block_key: str) -> str:
    _DATA_REASON = {
        "overall_score":         "pending_data:overall_ffq",
        "pillar_strengths":      "pending_data:pillar_scores",
        "financial_age":         "pending_data:financial_age",
        "behavioural_readiness": "pending_data:behavioural_readiness",
    }
    return _DATA_REASON.get(block_key, f"pending_data:{block_key}")


# ---------------------------------------------------------------------------
# Public renderer surface
# ---------------------------------------------------------------------------
def render_block(
    block_key: str,
    canonical_outputs: Dict[str, Any],
) -> Tuple[Optional[str], Optional[str]]:
    """Deterministic. Returns (prose, pending_reason). Exactly one is non-None.

    Contract:
      - If any engine in `requires_engines` is not active, returns
        (None, pending_reason).
      - Otherwise, invokes the block's template function.
      - Template functions never raise on missing certified fields; they
        surface the absence textually or raise AssertionError only on a
        governance-level invariant break (e.g., unknown state_id).
    """
    spec = BLOCK_SPECS[block_key]
    for eng in spec["requires_engines"]:
        if not _is_engine_active(canonical_outputs, eng):
            return None, _pending_reason_for(eng)
    prose = _BLOCK_TEMPLATES[block_key](canonical_outputs)
    if prose is None:
        # Engines gate passed but underlying certified data is not usable
        # (e.g. Sprint 3 output with status != VALID). Surface as a
        # pending_data:* reason distinct from pending_artifact:*.
        return None, _data_pending_reason_for(block_key)
    return prose, None


def render_narrative(canonical_outputs: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Render every block in the canonical block order.

    Returns a list of `{block_key, canonical_output_keys, prose, pending_reason}`
    dicts. Deterministic — same input → same output.
    """
    out: List[Dict[str, Any]] = []
    for block_key in BLOCK_ORDER:
        spec = BLOCK_SPECS[block_key]
        prose, pending = render_block(block_key, canonical_outputs)
        out.append({
            "block_key": block_key,
            "canonical_output_keys": list(spec["canonical_output_keys"]),
            "prose": prose,
            "pending_reason": pending,
        })
    return out


def any_block_executable(canonical_outputs: Dict[str, Any]) -> bool:
    """True iff at least one block renders prose. Used by the route to set
    the top-level `executable` flag."""
    return any(
        render_block(bk, canonical_outputs)[0] is not None for bk in BLOCK_ORDER
    )
