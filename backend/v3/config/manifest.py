"""Config manifest loader. Sprint 1 placeholder.

Per DCP-042: production must auto-load from /app/backend/v3/config/ on boot
with schema + version + checksum validation. Sprint 1 declares the contract;
Sprint 2 wires the real loader. If the manifest is missing in Sprint 1 we
return a placeholder so the app boots; from Sprint 2 a missing manifest is
a hard failure.
"""
from pathlib import Path
from typing import Dict, Optional
from pydantic import BaseModel, Field

CONFIG_DIR = Path(__file__).parent
MANIFEST_FILENAME = "config_manifest.json"


class ConfigManifest(BaseModel):
    """The single source of truth for which config files + versions a build
    is running against. Loaded once at boot, never mutated at runtime.
    """
    schema_version: str = Field(default="0.0.0")
    ffq_master_version: Optional[str] = None
    rules_engine_version: Optional[str] = None
    cad_version: Optional[str] = None
    dimm_version: Optional[str] = None
    ctt_version: Optional[str] = None
    ainc_version: Optional[str] = None
    gvd_version: Optional[str] = None
    constitution_version: Optional[str] = None
    checksums: Dict[str, str] = Field(default_factory=dict)


def load_manifest_or_placeholder() -> ConfigManifest:
    """Sprint 1 behaviour: if no manifest file exists, return an empty
    placeholder so the app can boot. Sprint 2 replaces this with a strict
    loader that raises on missing files, bad checksums, or version mismatch.
    """
    manifest_path = CONFIG_DIR / MANIFEST_FILENAME
    if not manifest_path.exists():
        return ConfigManifest()
    import json
    with manifest_path.open("r", encoding="utf-8") as fp:
        return ConfigManifest.model_validate(json.load(fp))
