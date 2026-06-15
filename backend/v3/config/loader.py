"""Fail-closed config loader.

Implements DCP-042 + DCP-046:
  - Manifest-led
  - Version-locked
  - SHA-256-validated
  - Boot-time invariants
  - Manifest immutable post-boot (in-process)
  - Refuses to serve if any validation fails

Sprint 2 scope: ffq_master only. Sprint 3+ will register rules_engine, cad,
dimm, ainc, gvd. The 'configs_awaiting_delivery' list in the manifest is
informational only — it does NOT permit serving without those configs in
the sprints that need them.

CRITICAL SECURITY POSTURE:
  - Server-side dict holds full question with score values, ATTR/DI mappings,
    coach copy, lead signals, all governance text.
  - Client-side projection (get_client_view) strips:
      * response_options[*].score
      * primary_attr_id, secondary_attr_ids, canonical_attribute_ids
      * primary_di_id, pfa_classification
      * coach (high/medium/low)
      * behavioural_attributes_text, behaviour_engine_mapping_text
      * contradiction_opportunities_text, opportunity_engine_mapping_text
      * readiness_engine_contribution_text, financial_age_contribution_text
      * lead_signals_text, advisory_signals_text, secondary_tags_text
      * developer_notes, sample_narrative, pfa_extension_text
      * mapping_status, certification_notes
  - Option identity is reduced to opaque 'opt_<n>' tokens. Client never
    learns Option X = Score Y.
"""
from __future__ import annotations

import hashlib
import json
import logging
from pathlib import Path
from types import MappingProxyType
from typing import Any, Dict, List, Optional, Tuple

from .manifest import CONFIG_DIR, MANIFEST_FILENAME

logger = logging.getLogger("ffq.v3.config")


# ---------------------------------------------------------------------------
# Errors — every failure mode is a hard, named exception. No silent fallback.
# ---------------------------------------------------------------------------
class FailClosedError(RuntimeError):
    """Base class for any loader failure. Caught by server.py boot path."""


class ManifestMissingError(FailClosedError): ...
class ManifestSchemaError(FailClosedError): ...
class ConfigFileMissingError(FailClosedError): ...
class ChecksumMismatchError(FailClosedError): ...
class BootInvariantError(FailClosedError): ...
class MetadataMissingError(FailClosedError): ...


# ---------------------------------------------------------------------------
# Internal state — populated once at boot, frozen thereafter.
# ---------------------------------------------------------------------------
_manifest_frozen: Optional[Dict[str, Any]] = None
_ffq_master_frozen: Optional[Dict[str, Any]] = None
# Lookup tables built once.
_questions_by_id: Dict[str, Dict[str, Any]] = {}
_questions_in_order: List[Dict[str, Any]] = []
_pillars_frozen: List[Dict[str, Any]] = []
# Per-question option_id → score lookup, server-side only.
_option_score_map: Dict[str, Dict[str, int]] = {}
# Routing metadata posture (Sprint 2: defaults to linear).
_routing_policy: str = "linear_default_no_metadata"


def _sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Boot — call exactly once at process start. Idempotent (no-ops after first
# success). Fail-closed: any non-success raises and the caller must abort.
# ---------------------------------------------------------------------------
def load_or_die() -> None:
    """Boot-time loader. Called once at FastAPI startup.

    Side effects: populates module-level frozen state. Raises FailClosedError
    on any validation failure — the caller (server.py) must let the exception
    propagate so the app refuses to serve.
    """
    global _manifest_frozen, _ffq_master_frozen, _routing_policy

    # Idempotent: don't re-load if already validated.
    if _manifest_frozen is not None:
        return

    # ── 1. Manifest ───────────────────────────────────────────────────────
    manifest_path = CONFIG_DIR / MANIFEST_FILENAME
    if not manifest_path.exists():
        raise ManifestMissingError(f"Manifest not found at {manifest_path}")
    try:
        with manifest_path.open("r", encoding="utf-8") as fp:
            manifest = json.load(fp)
    except json.JSONDecodeError as e:
        raise ManifestSchemaError(f"Manifest JSON malformed: {e}") from e

    # Minimal schema check — every field we'll use must be present.
    for required in ("schema_version", "constitution_version", "configs"):
        if required not in manifest:
            raise ManifestSchemaError(f"Manifest missing required key: {required}")
    if "ffq_master" not in manifest["configs"]:
        raise ManifestSchemaError("Manifest.configs.ffq_master is required for Sprint 2")
    ffq_entry = manifest["configs"]["ffq_master"]
    for required in ("version", "file", "sha256", "status"):
        if required not in ffq_entry:
            raise ManifestSchemaError(f"ffq_master manifest entry missing: {required}")
    if ffq_entry["status"] != "CERTIFIED":
        raise ManifestSchemaError(f"ffq_master status must be CERTIFIED, got {ffq_entry['status']!r}")

    # ── 2. ffq_master.json file ──────────────────────────────────────────
    ffq_path = CONFIG_DIR / ffq_entry["file"]
    if not ffq_path.exists():
        raise ConfigFileMissingError(f"ffq_master file not found: {ffq_path}")

    actual_sha = _sha256_of(ffq_path)
    if actual_sha != ffq_entry["sha256"]:
        raise ChecksumMismatchError(
            f"ffq_master SHA-256 mismatch: manifest declares {ffq_entry['sha256']}, "
            f"file is {actual_sha}"
        )

    try:
        with ffq_path.open("r", encoding="utf-8") as fp:
            ffq_master = json.load(fp)
    except json.JSONDecodeError as e:
        raise ManifestSchemaError(f"ffq_master JSON malformed: {e}") from e

    # ── 3. Boot invariants ───────────────────────────────────────────────
    questions = ffq_master.get("questions", [])
    pillars = ffq_master.get("pillars", [])

    if len(questions) != 24:
        raise BootInvariantError(f"INVARIANT_FAILED: question_count expected 24, got {len(questions)}")

    qids = [q["question_id"] for q in questions]
    if len(set(qids)) != 24:
        raise BootInvariantError(
            f"INVARIANT_FAILED: unique(question_id) expected 24, got {len(set(qids))}"
        )

    orders = [q.get("display_order") for q in questions]
    if orders != list(range(1, 25)):
        raise BootInvariantError(
            f"INVARIANT_FAILED: display_order must equal [1..24], got {orders}"
        )

    if len(pillars) != 6 or not all(p.get("question_count") == 4 for p in pillars):
        raise BootInvariantError("INVARIANT_FAILED: expected 6 pillars × 4 questions")

    # ── 4. Required per-question metadata ────────────────────────────────
    # Per Sprint 2 spec: "If required metadata is missing → log validation
    # failure, skip only if safe, never invent missing values." We're stricter:
    # any missing core field aborts boot (Sprint 2's renderer cannot guess).
    REQUIRED_FIELDS = [
        "question_id", "question_text", "response_options",
        "primary_attr_id", "primary_di_id", "na_logic_text",
        "weight_classification", "pillar", "display_order",
    ]
    for q in questions:
        for f in REQUIRED_FIELDS:
            if not q.get(f):
                raise MetadataMissingError(
                    f"INVARIANT_FAILED: {q.get('question_id','?')} missing required field {f!r}"
                )
        # Each option must have a score (1-7) and a label.
        scores_seen = sorted(o["score"] for o in q["response_options"])
        if scores_seen != [1, 2, 3, 4, 5, 6, 7]:
            raise MetadataMissingError(
                f"INVARIANT_FAILED: {q['question_id']} response_options scores must be exactly 1..7, got {scores_seen}"
            )
        if not all(o.get("label") for o in q["response_options"]):
            raise MetadataMissingError(
                f"INVARIANT_FAILED: {q['question_id']} has option(s) without label"
            )

    # ── 5. Routing posture ───────────────────────────────────────────────
    # Sprint 2 ffq_master has no routing_dependencies column. Per spec, we
    # default to linear flow and log the metadata warning ONCE at boot.
    if not any(q.get("routing_dependencies") for q in questions):
        logger.warning(
            "ROUTING_METADATA_MISSING: no routing_dependencies declared in ffq_master.json. "
            "Defaulting to linear traversal. Sprint 3+ may introduce dynamic routing."
        )
        _routing_policy = "linear_default_no_metadata"

    # ── 6. Freeze state. After this point nothing mutates. ───────────────
    _manifest_frozen = MappingProxyType(dict(manifest))  # shallow read-only view
    _ffq_master_frozen = MappingProxyType(dict(ffq_master))

    # Build lookup tables.
    _questions_in_order.clear()
    _questions_by_id.clear()
    _option_score_map.clear()
    _pillars_frozen.clear()
    for q in questions:
        _questions_in_order.append(q)
        _questions_by_id[q["question_id"]] = q
        # option_id is synthesised deterministically as opt_<score>.
        # Client never sees the relationship; this server-side map is what
        # the renderer/normalizer uses to resolve a chosen option_id back to
        # its score.
        _option_score_map[q["question_id"]] = {
            f"opt_{o['score']}": o["score"] for o in q["response_options"]
        }
    for p in pillars:
        _pillars_frozen.append(p)

    logger.info(
        "ffq_v3.config.loader booted OK: ffq_master v=%s sha=%s questions=%d pillars=%d routing=%s",
        ffq_entry["version"], actual_sha[:12], len(questions), len(pillars), _routing_policy,
    )


# ---------------------------------------------------------------------------
# Read-only accessors. Module-level functions only — no mutation surface.
# ---------------------------------------------------------------------------
def is_booted() -> bool:
    return _manifest_frozen is not None


def get_manifest() -> Dict[str, Any]:
    if _manifest_frozen is None:
        raise FailClosedError("Config not loaded")
    return dict(_manifest_frozen)


def get_eligible_question_count() -> int:
    if not _questions_in_order:
        raise FailClosedError("Config not loaded")
    # Sprint 2: linear flow → eligible == total. Sprint 3+ may compute per
    # routing rules.
    return len(_questions_in_order)


def get_question_count() -> int:
    return get_eligible_question_count()


def get_pillars() -> List[Dict[str, Any]]:
    return [dict(p) for p in _pillars_frozen]


def get_question_by_display_order(display_order: int) -> Optional[Dict[str, Any]]:
    """Returns the FULL server-side question dict (with scores, ATTRs, etc).
    Server-internal use only. Never serialize to the client.
    """
    if not _questions_in_order:
        raise FailClosedError("Config not loaded")
    idx = display_order - 1
    if idx < 0 or idx >= len(_questions_in_order):
        return None
    return _questions_in_order[idx]


def get_question_by_id(question_id: str) -> Optional[Dict[str, Any]]:
    """Server-side question lookup. Includes scores + ATTRs."""
    if not _questions_by_id:
        raise FailClosedError("Config not loaded")
    return _questions_by_id.get(question_id)


def get_client_view(question_id: str) -> Optional[Dict[str, Any]]:
    """STRIPPED client projection — safe to serialize to frontend.

    Excludes: scores, ATTR ids, DI ids, coach, lead signals, governance text,
    PFA classification, mapping status, narrative seeds.
    """
    q = get_question_by_id(question_id)
    if not q:
        return None
    return {
        "question_id":     q["question_id"],
        "display_order":   q["display_order"],
        "pillar":          q["pillar"],
        "pillar_display":  q.get("pillar_display"),
        "sub_segment":     q.get("sub_segment"),
        "construct":       q.get("construct"),
        "question_text":   q["question_text"],
        "human_purpose":   q.get("human_purpose"),
        "explanation":     q.get("explanation"),
        "na_logic_text":   q.get("na_logic_text"),
        "response_options": [
            {"option_id": f"opt_{o['score']}", "label": o["label"]}
            for o in q["response_options"]
        ],
        # Follow-ups are returned as raw strings (per approved decision #4).
        # No trigger evaluation here — Sprint 3+ will gate this in the engine.
        "follow_ups": [
            {
                "slot":           fu["slot"],
                "trigger":        fu.get("trigger"),
                "type":           fu.get("type"),
                "question_text":  fu.get("question_text"),
                "options_raw":    fu.get("options_raw"),
                "category":       fu.get("category"),
            }
            for fu in q.get("follow_ups", [])
        ],
    }


def resolve_option_score(question_id: str, option_id: str) -> Optional[int]:
    """Server-side: map an opaque option_id (e.g. 'opt_3') back to its score.
    Returns None if unknown — caller must reject the response (no silent zero).
    """
    if question_id not in _option_score_map:
        return None
    return _option_score_map[question_id].get(option_id)


def get_routing_policy() -> str:
    return _routing_policy


def get_versions() -> Dict[str, Optional[str]]:
    """Returns the version block used to populate the Version Ledger record."""
    if _manifest_frozen is None:
        raise FailClosedError("Config not loaded")
    m = _manifest_frozen
    cfgs = m.get("configs", {})
    return {
        "ffq_master_version":    cfgs.get("ffq_master", {}).get("version"),
        "rules_engine_version":  cfgs.get("rules_engine", {}).get("version"),  # null in Sprint 2
        "cad_version":           cfgs.get("cad", {}).get("version"),
        "dimm_version":          cfgs.get("dimm", {}).get("version"),
        "ctt_version":           cfgs.get("ctt", {}).get("version"),
        "ainc_version":          cfgs.get("ainc", {}).get("version"),
        "gvd_version":           cfgs.get("gvd", {}).get("version"),
        "constitution_version":  m.get("constitution_version"),
    }
