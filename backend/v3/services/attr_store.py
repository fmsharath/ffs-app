"""Canonical Attribute (ATTR) Store — append-only history.

Per Architecture Council directive: this store is append-only. Previously
derived canonical attributes are NEVER mutated. If recomputation is required,
a new versioned derivation is appended — the prior derivation remains
permanently retrievable for replay.

Why this matters:
  - Historical assessments are never retroactively rescored.
  - Replay determinism: any past ATTR aggregation can be reproduced byte-for-byte.
  - Audit-grade provenance.

Sprint 3 scope: persist `AttrAggregation` records keyed by
(assessment_id, attribute_id, runtime_hash, derivation_seq). Each record
captures the inputs (question_id → normalized_score), the aggregation rule
applied, and the resulting aggregated value.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import Field

from ..models.base import BaseDocument, utcnow_iso


class AttrAggregation(BaseDocument):
    """One derived canonical attribute value for one assessment.

    Append-only. (assessment_id, attribute_id, derivation_seq) is unique;
    a re-derivation increments derivation_seq.
    """
    assessment_id: str = Field(...)
    attribute_id: str = Field(..., description="ATTR_* from CAD")
    derivation_seq: int = Field(default=1, description="Append-only; increments per recomputation.")

    # Inputs that produced this aggregation
    contributing_question_ids: List[str] = Field(default_factory=list)
    inputs: List[Dict[str, Any]] = Field(
        default_factory=list,
        description="[{question_id, normalized_score, weight_multiplier, excluded_from_scoring}]",
    )

    # Aggregation outputs
    aggregated_value: Optional[float] = Field(
        default=None,
        description="Weighted average of contributing normalized scores. None when insufficient data.",
    )
    band: Optional[str] = Field(default=None, description="High|Medium|Low — derived from aggregated_value")

    # Provenance — links to the exact build that produced the record.
    assessment_runtime_hash: Optional[str] = Field(default=None)
    rules_engine_version: Optional[str] = Field(default=None)
    cad_version: Optional[str] = Field(default=None)

    created_at: str = Field(default_factory=utcnow_iso)


def classify_band(value: Optional[float]) -> Optional[str]:
    """Default ATTR band classifier. Sprint 3 uses the rules-engine interpretation:
    >= 75 = High, 50–74 = Medium, < 50 = Low. None aggregated → None.
    """
    if value is None:
        return None
    if value >= 75:
        return "High"
    if value >= 50:
        return "Medium"
    return "Low"
