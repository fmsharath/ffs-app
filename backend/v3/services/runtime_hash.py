"""Versioned runtime-hash composition for v3.

Each derivation_seq row stores `runtime_hash_version` alongside the row's
runtime hash. Verification dispatches on the stored version — old rows are
ALWAYS verified using the recipe matching their stored version, never under
a newer recipe.

Current recipe: v1.0.0.

Composition v1.0.0:
    SHA-256(canonicalize_json([
        runtime_hash_version,       # "1.0.0"
        manifest_sha,
        artifact_shas_sorted,       # list[str], sorted ascending
        engine_versions_sorted,     # list[str], sorted ascending; format "<name>@<version>"
        canonical_outputs_hash,
    ]))

Uses canonicalize_json from `canonical_hash` for the inner serialization so
the recipe inherits the same byte-level determinism rules (sort_keys,
separators, ensure_ascii=False, allow_nan=False).
"""
from __future__ import annotations

import hashlib
from typing import Callable, Iterable

from . import canonical_hash


RUNTIME_HASH_VERSION_CURRENT: str = "1.0.0"


class RuntimeHashVersionUnsupportedError(ValueError):
    """Raised when verify() is asked to verify under an unknown version."""


def _normalize_engine_versions(engine_versions: Iterable[str | tuple[str, str]]) -> list[str]:
    """Accepts either pre-formatted '<name>@<version>' strings or (name, version)
    tuples. Returns a sorted list of '<name>@<version>' strings."""
    out: list[str] = []
    for ev in engine_versions:
        if isinstance(ev, tuple):
            name, version = ev
            out.append(f"{name}@{version}")
        else:
            out.append(str(ev))
    return sorted(out)


def compute_v1_0_0(
    *,
    manifest_sha: str,
    artifact_shas: Iterable[str],
    engine_versions: Iterable[str | tuple[str, str]],
    canonical_outputs_hash: str,
) -> str:
    """Compute the v1.0.0 runtime hash. Pure function."""
    payload = [
        "1.0.0",
        manifest_sha,
        sorted(str(s) for s in artifact_shas),
        _normalize_engine_versions(engine_versions),
        canonical_outputs_hash,
    ]
    return hashlib.sha256(canonical_hash.canonicalize_json(payload)).hexdigest()


# Version dispatch table — read-only; new recipes append new entries, NEVER
# modify existing entries (governance: write-once / forward-compatibility).
_RECIPES: dict[str, Callable[..., str]] = {
    "1.0.0": compute_v1_0_0,
}


def compute(
    *,
    runtime_hash_version: str = RUNTIME_HASH_VERSION_CURRENT,
    manifest_sha: str,
    artifact_shas: Iterable[str],
    engine_versions: Iterable[str | tuple[str, str]],
    canonical_outputs_hash: str,
) -> str:
    """Compute the runtime hash under the requested version.

    Defaults to RUNTIME_HASH_VERSION_CURRENT for new derivations. Callers
    verifying historical rows MUST pass the row's stored version.
    """
    recipe = _RECIPES.get(runtime_hash_version)
    if recipe is None:
        raise RuntimeHashVersionUnsupportedError(
            f"runtime_hash_version_unsupported: {runtime_hash_version!r}"
        )
    return recipe(
        manifest_sha=manifest_sha,
        artifact_shas=artifact_shas,
        engine_versions=engine_versions,
        canonical_outputs_hash=canonical_outputs_hash,
    )


def verify(
    *,
    runtime_hash_version: str,
    expected: str,
    manifest_sha: str,
    artifact_shas: Iterable[str],
    engine_versions: Iterable[str | tuple[str, str]],
    canonical_outputs_hash: str,
) -> bool:
    """Recompute under the row's stored version; True iff matches `expected`.

    Raises RuntimeHashVersionUnsupportedError on unknown version (fail-closed).
    """
    actual = compute(
        runtime_hash_version=runtime_hash_version,
        manifest_sha=manifest_sha,
        artifact_shas=artifact_shas,
        engine_versions=engine_versions,
        canonical_outputs_hash=canonical_outputs_hash,
    )
    return actual == expected
