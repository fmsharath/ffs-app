"""Frozen-config loader.

Sprint 1 ships only the directory scaffolding and the boot validation hook.
Per DCP-042 (auto-load on boot with schema + version + checksum validation),
Sprint 2 onwards drops the actual ffq_master.json / rules_engine.json /
cad.json / dimm.json / ainc.json / gvd.json files into /app/backend/v3/config/
and this module compiles them into the runtime config bundle.
"""
from .manifest import (
    CONFIG_DIR,
    ConfigManifest,
    load_manifest_or_placeholder,
)

__all__ = ["CONFIG_DIR", "ConfigManifest", "load_manifest_or_placeholder"]
