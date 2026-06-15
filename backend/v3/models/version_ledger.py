"""Version Ledger — every assessment carries its full provenance.

Per Sprint 7: ffq_master, rules_engine, cad, dimm, ctt, ainc, gvd,
constitution, build_hash, timestamp. Sprint 1 creates this record at
assessment_started with all config versions nullable; later sprints fill in
each field as the corresponding config gets loaded.

A missing version in production is a constitutional violation (Sprint 7
acceptance criterion 7: "No missing versions allowed"). For Sprint 1, we
record what's known and mark the rest as `null` — Sprint 2 freezes the
ffq_master version, Sprint 3 freezes rules_engine, etc.
"""
from typing import Optional
from pydantic import Field

from .base import BaseDocument, utcnow_iso


class ConfigVersion(BaseDocument):
    """Per-assessment Version Ledger record. Immutable once written."""
    assessment_id: str = Field(...)

    # Sprint 2+ populate these as the corresponding config loads.
    ffq_master_version: Optional[str] = Field(default=None)
    rules_engine_version: Optional[str] = Field(default=None)
    cad_version: Optional[str] = Field(default=None)
    dimm_version: Optional[str] = Field(default=None)
    ctt_version: Optional[str] = Field(default=None)
    ainc_version: Optional[str] = Field(default=None)
    gvd_version: Optional[str] = Field(default=None)
    constitution_version: Optional[str] = Field(default=None)

    # Sprint 1 can populate build_hash today from env/SHA file if present.
    build_hash: Optional[str] = Field(default=None)
    timestamp: str = Field(default_factory=utcnow_iso)
