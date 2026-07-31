"""Frozen-config loader.

Sprint 2: fail-closed boot, manifest immutability, SHA-256 verification,
boot invariants, server-side score isolation. See loader.py for the contract.
"""
from .manifest import CONFIG_DIR, ConfigManifest, MANIFEST_FILENAME
from . import loader

__all__ = ["CONFIG_DIR", "ConfigManifest", "MANIFEST_FILENAME", "loader"]
