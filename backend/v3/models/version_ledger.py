"""Version Ledger — every assessment carries its full provenance.

Sprint 3 enhancements (per Architecture Council directive):
  - manifest_sha           — SHA-256 of the config_manifest.json at boot
  - source_sha_*           — SHA-256 of each canonical XLSX source workbook
  - assessment_runtime_hash — composite hash of all canonical SHAs

Every assessment is bound to a unique replay fingerprint. If any config
changes between assessments, the runtime_hash changes, and historical
assessments remain reproducibly tied to the exact build they ran against.

Per Sprint 7 constitutional requirement #7: "No missing versions allowed".
"""
from typing import Optional
from pydantic import Field

from .base import BaseDocument, utcnow_iso


class ConfigVersion(BaseDocument):
    """Per-assessment Version Ledger record. Immutable once written."""
    assessment_id: str = Field(...)

    # Semantic version per config (declared in manifest)
    ffq_master_version: Optional[str] = Field(default=None)
    rules_engine_version: Optional[str] = Field(default=None)
    cad_version: Optional[str] = Field(default=None)
    dimm_version: Optional[str] = Field(default=None)
    ctt_version: Optional[str] = Field(default=None)
    ainc_version: Optional[str] = Field(default=None)
    gvd_version: Optional[str] = Field(default=None)
    constitution_version: Optional[str] = Field(default=None)

    # Sprint 3: cryptographic provenance — replay fingerprint per assessment.
    manifest_sha: Optional[str] = Field(default=None)
    ffq_master_json_sha: Optional[str] = Field(default=None)
    ffq_master_source_sha: Optional[str] = Field(default=None)
    cad_json_sha: Optional[str] = Field(default=None)
    cad_source_sha: Optional[str] = Field(default=None)
    rules_engine_json_sha: Optional[str] = Field(default=None)
    rules_engine_source_sha: Optional[str] = Field(default=None)
    gvd_json_sha: Optional[str] = Field(default=None)
    gvd_source_sha: Optional[str] = Field(default=None)
    assessment_runtime_hash: Optional[str] = Field(default=None)

    build_hash: Optional[str] = Field(default=None)
    timestamp: str = Field(default_factory=utcnow_iso)
