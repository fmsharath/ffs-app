"""Canonical hashing for v3 — single source of truth.

Implements the canonicalization recipe locked in
`/app/memory/ffq_v3_engine_activation_workflow.md`:

- UTF-8
- sort_keys=True
- separators=(",", ":")
- no trailing whitespace
- allow_nan=False (NaN / +/-Infinity rejected)
- integer-typed numbers preserved (json.dumps already does this)
- ensure_ascii=False (UTF-8 output, deterministic)
- deterministic list ordering is the CALLER's responsibility for
  lists-that-are-sets-by-semantics (e.g. fired contradiction IDs MUST be
  sorted before being placed in the canonical outputs)

Pure utility. No I/O. Used by:
- /finalize (write path: compute canonical_outputs_hash)
- replay/share-card/CRM/audit consumers (verify path)
"""
from __future__ import annotations

import hashlib
import json
from typing import Any, Mapping


# Field selection for `canonical_outputs` — extracted from the pipeline result.
# Sprint 3/4 deterministic outputs. Excludes intermediate working state
# (e.g. weighted_by_qid) and the legacy whole-result replay_fingerprint.
# Sprint 5 stub outputs are included — the stubs ARE the canonical output
# until their certified artifacts activate, at which point the same field
# names carry the activated engine's output.
CANONICAL_OUTPUT_KEYS: tuple[str, ...] = (
    "overall_ffq",
    "score_band",
    "pillar_scores",
    "attr_aggregations",
    "behaviour_labels",
    "contradictions",
    "reflection_gaps",
    "opportunities",
    "lead_signals",
    "readiness",
    "financial_age",
    "primary_fln",
    "financial_identity",
    "archetype",
    "behavioural_readiness",
    "financial_age_confidence",
    "sprint5_engine_status",
    "contradiction_coverage",
)


def canonicalize_json(obj: Any) -> bytes:
    """Serialize `obj` to canonical JSON bytes per the locked recipe.

    Raises ValueError if `obj` contains NaN or +/-Infinity.
    """
    return json.dumps(
        obj,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    ).encode("utf-8")


def hash_canonical(obj: Any) -> str:
    """SHA-256 hex digest of the canonicalized JSON serialization of `obj`."""
    return hashlib.sha256(canonicalize_json(obj)).hexdigest()


def extract_canonical_outputs(pipeline_result: Mapping[str, Any]) -> dict[str, Any]:
    """Pure key-selection from the pipeline result.

    Does NOT recompute or transform values — only selects the canonical-output
    keys from the existing deterministic pipeline result. Missing keys are
    omitted (not coerced to null) so the canonicalization is stable under
    future-additive field changes (Backward Compatible).
    """
    return {k: pipeline_result[k] for k in CANONICAL_OUTPUT_KEYS if k in pipeline_result}
