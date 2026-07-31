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
from . import normalization as norm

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
class VersionCompatibilityError(FailClosedError): ...
class ReferenceOrphanError(FailClosedError): ...


# ---------------------------------------------------------------------------
# Internal state — populated once at boot, frozen thereafter.
# ---------------------------------------------------------------------------
_manifest_frozen: Optional[Dict[str, Any]] = None
_ffq_master_frozen: Optional[Dict[str, Any]] = None
_cad_frozen: Optional[Dict[str, Any]] = None
_rules_engine_frozen: Optional[Dict[str, Any]] = None
_gvd_frozen: Optional[Dict[str, Any]] = None
_readiness_artifact_frozen: Optional[Dict[str, Any]] = None
_followup_catalogue_frozen: Optional[Dict[str, Any]] = None
_followup_catalogue_status: Optional[str] = None
# Lookup tables built once.
_questions_by_id: Dict[str, Dict[str, Any]] = {}
_questions_in_order: List[Dict[str, Any]] = []
_pillars_frozen: List[Dict[str, Any]] = []
# Per-question option_id → score lookup, server-side only.
_option_score_map: Dict[str, Dict[str, int]] = {}
# Routing metadata posture (Sprint 2: defaults to linear).
_routing_policy: str = "linear_default_no_metadata"
# Sprint 3: SHA bundle for assessment_runtime_hash composition.
_sha_bundle: Dict[str, Optional[str]] = {}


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
    global _manifest_frozen, _ffq_master_frozen, _cad_frozen, _rules_engine_frozen, _gvd_frozen, _routing_policy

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

    # Sprint 3 requires ffq_master + cad + rules_engine + gvd to all be registered.
    for cfg_key in ("ffq_master", "cad", "rules_engine", "gvd"):
        if cfg_key not in manifest["configs"]:
            raise ManifestSchemaError(
                f"Manifest.configs.{cfg_key} is required (Sprint 3 invariant)"
            )
        entry = manifest["configs"][cfg_key]
        for required in ("version", "file", "sha256", "status"):
            if required not in entry:
                raise ManifestSchemaError(
                    f"{cfg_key} manifest entry missing required field: {required}"
                )
        if entry["status"] != "CERTIFIED":
            raise ManifestSchemaError(
                f"{cfg_key} status must be CERTIFIED, got {entry['status']!r}"
            )

    ffq_entry = manifest["configs"]["ffq_master"]
    cad_entry = manifest["configs"]["cad"]
    re_entry = manifest["configs"]["rules_engine"]
    gvd_entry = manifest["configs"]["gvd"]

    # ── 2. Cross-version compatibility matrix (Sprint 3 boot invariant) ──
    try:
        norm.assert_version_compatibility(
            manifest=manifest,
            ffq_master_version=ffq_entry["version"],
            rules_engine_version=re_entry["version"],
            cad_version=cad_entry["version"],
        )
    except ValueError as e:
        raise VersionCompatibilityError(str(e)) from e

    # ── 3. Load + checksum-validate each config file ─────────────────────
    def _load_validated(entry: dict, label: str) -> dict:
        path = CONFIG_DIR / entry["file"]
        if not path.exists():
            raise ConfigFileMissingError(f"{label} file not found: {path}")
        actual = _sha256_of(path)
        if actual != entry["sha256"]:
            raise ChecksumMismatchError(
                f"{label} SHA-256 mismatch: manifest declares {entry['sha256']}, "
                f"file is {actual}"
            )
        try:
            with path.open("r", encoding="utf-8") as fp:
                return json.load(fp)
        except json.JSONDecodeError as e:
            raise ManifestSchemaError(f"{label} JSON malformed: {e}") from e

    ffq_master = _load_validated(ffq_entry, "ffq_master")
    cad = _load_validated(cad_entry, "cad")
    rules_engine = _load_validated(re_entry, "rules_engine")
    gvd = _load_validated(gvd_entry, "gvd")

    # ── 4. ffq_master boot invariants (existing Sprint 2 rules) ──────────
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

    # ── 5. CAD boot invariants (Sprint 3) ────────────────────────────────
    cad_attrs = cad.get("attributes", [])
    if len(cad_attrs) != 45:
        raise BootInvariantError(
            f"INVARIANT_FAILED: cad.attributes count expected 45, got {len(cad_attrs)}"
        )
    cad_attr_ids = {a["attribute_id"] for a in cad_attrs}
    if len(cad_attr_ids) != 45:
        raise BootInvariantError(
            f"INVARIANT_FAILED: cad.attribute_id must be unique, found {len(cad_attr_ids)}"
        )

    # ── 6. Rules Engine boot invariants (Sprint 3) ───────────────────────
    if len(rules_engine.get("scoring_engine", [])) != 24:
        raise BootInvariantError(
            f"INVARIANT_FAILED: rules_engine.scoring_engine expected 24, got "
            f"{len(rules_engine.get('scoring_engine', []))}"
        )
    if len(rules_engine.get("pillar_score_rules", [])) != 6:
        raise BootInvariantError(
            f"INVARIANT_FAILED: rules_engine.pillar_score_rules expected 6, got "
            f"{len(rules_engine.get('pillar_score_rules', []))}"
        )

    # ── 7. Cross-reference validation (delegated to normalization layer) ─
    ffq_qids = set(qids)
    try:
        referenced_attrs, _ = norm.validate_references_or_die(
            rules_engine=rules_engine,
            cad_attribute_ids=cad_attr_ids,
            ffq_master_question_ids=ffq_qids,
        )
        norm.assert_pillar_consistency(rules_engine)
        norm.assert_scoring_engine_invariants(rules_engine)
    except ValueError as e:
        raise ReferenceOrphanError(str(e)) from e

    # Soft warning: CAD attributes not referenced anywhere in RE.
    orphan_cad = cad_attr_ids - referenced_attrs
    if orphan_cad:
        logger.warning(
            "CAD_ATTR_UNREFERENCED: %d CAD attributes have no Rules Engine reference: %s",
            len(orphan_cad), sorted(orphan_cad),
        )

    # ── 7b. GVD boot invariants (Sprint 3 Upgrade) ───────────────────────
    if gvd.get("case_count") != 50 or len(gvd.get("cases", [])) != 50:
        raise BootInvariantError(
            f"INVARIANT_FAILED: gvd.case_count expected 50, got "
            f"count={gvd.get('case_count')} cases_len={len(gvd.get('cases', []))}"
        )
    # Every GVD-referenced ATTR must exist in CAD.
    gvd_attr_refs: set = set()
    for case in gvd["cases"]:
        gvd_attr_refs.update((case.get("expected_attr_store") or {}).keys())
    gvd_orphan_attrs = sorted(gvd_attr_refs - cad_attr_ids)
    if gvd_orphan_attrs:
        raise ReferenceOrphanError(
            f"GVD_ATTR_ORPHAN: gvd.cases reference unknown attributes {gvd_orphan_attrs}"
        )
    # Every GVD input_responses qid must exist in FFQ Master.
    for case in gvd["cases"]:
        bad = sorted(set((case.get("input_responses") or {}).keys()) - ffq_qids)
        if bad:
            raise ReferenceOrphanError(
                f"GVD_Q_ORPHAN: {case.get('cvc_id')} input_responses has unknown qids {bad}"
            )

    # ── 7c. Readiness composite rule artifact (Sprint 5 first activation) ──
    _readiness_artifact = None
    readiness_entry = manifest["configs"].get("readiness_composite_rule")
    if readiness_entry is not None and not readiness_entry.get("rolled_back", False):
        for required in ("version", "file", "sha256", "status", "engine_key"):
            if required not in readiness_entry:
                raise ManifestSchemaError(
                    f"readiness_composite_rule manifest entry missing required field: {required}"
                )
        if readiness_entry["status"] != "CERTIFIED":
            raise ManifestSchemaError(
                f"readiness_composite_rule status must be CERTIFIED, got {readiness_entry['status']!r}"
            )
        if readiness_entry["engine_key"] != "behavioural_readiness":
            raise ManifestSchemaError(
                f"readiness_composite_rule.engine_key must be 'behavioural_readiness', got {readiness_entry['engine_key']!r}"
            )
        _readiness_artifact = _load_validated(readiness_entry, "readiness_composite_rule")

        thresholds = _readiness_artifact.get("thresholds", {})
        t_med = thresholds.get("T_MEDIUM")
        t_high = thresholds.get("T_HIGH")
        t_exc = thresholds.get("T_EXCEPTIONAL")
        if not (isinstance(t_med, (int, float)) and isinstance(t_high, (int, float)) and isinstance(t_exc, (int, float))):
            raise BootInvariantError(
                "INVARIANT_FAILED: readiness_composite_rule thresholds must be numeric"
            )
        if not (0.0 < t_med < t_high < t_exc < 100.0):
            raise BootInvariantError(
                f"INVARIANT_FAILED: readiness thresholds must satisfy 0 < T_MEDIUM < T_HIGH < T_EXCEPTIONAL < 100; "
                f"got T_MEDIUM={t_med}, T_HIGH={t_high}, T_EXCEPTIONAL={t_exc}"
            )
        grain = _readiness_artifact.get("grain", {})
        if grain.get("arity") != 5 or len(grain.get("dim_rule_ids_in_order", [])) != 5:
            raise BootInvariantError(
                "INVARIANT_FAILED: readiness_composite_rule.grain arity must be 5"
            )
        re_ready_ids = {r["readiness_rule_id"] for r in rules_engine.get("readiness_rules", [])}
        missing_rules = [r for r in grain["dim_rule_ids_in_order"] if r not in re_ready_ids]
        if missing_rules:
            raise ReferenceOrphanError(
                f"readiness_composite_rule dim_rule_ids_in_order references unknown rules: {missing_rules}"
            )
        cascade = _readiness_artifact.get("cascade", [])
        cascade_states = [c.get("state_id") for c in cascade]
        expected_cascade_states = ["READY_004", "READY_003", "READY_002", "READY_001"]
        if cascade_states != expected_cascade_states:
            raise BootInvariantError(
                f"INVARIANT_FAILED: readiness cascade state order must be {expected_cascade_states}, "
                f"got {cascade_states}"
            )

    # ── 8. Routing posture ───────────────────────────────────────────────
    # Sprint 2 ffq_master has no routing_dependencies column. Per spec, we
    # default to linear flow and log the metadata warning ONCE at boot.
    if not any(q.get("routing_dependencies") for q in questions):
        logger.warning(
            "ROUTING_METADATA_MISSING: no routing_dependencies declared in ffq_master.json. "
            "Defaulting to linear traversal. Sprint 3+ may introduce dynamic routing."
        )
        _routing_policy = "linear_default_no_metadata"

    # ── 9. Freeze state. After this point nothing mutates. ───────────────
    _manifest_frozen = MappingProxyType(dict(manifest))
    _ffq_master_frozen = MappingProxyType(dict(ffq_master))
    _cad_frozen = MappingProxyType(dict(cad))
    _rules_engine_frozen = MappingProxyType(dict(rules_engine))
    _gvd_frozen = MappingProxyType(dict(gvd))
    global _readiness_artifact_frozen
    _readiness_artifact_frozen = MappingProxyType(dict(_readiness_artifact)) if _readiness_artifact is not None else None

    # ── 7d. Follow-up catalogue (Financial Age Confidence — SCAFFOLD tier) ─
    # Loaded and SHA-verified like any other governed artifact, but the
    # engine remains fail-closed until status == "CERTIFIED" AND the
    # catalogue actually contains authored rules AND downstream thresholds
    # exist. The engine wiring (services/sprint5_engines.evaluate_financial_
    # age_confidence) is the single gate — this loader block only makes the
    # artifact readable at runtime.
    global _followup_catalogue_frozen, _followup_catalogue_status
    _followup_catalogue_frozen = None
    _followup_catalogue_status = None
    fu_entry = manifest["configs"].get("followup_catalogue")
    if fu_entry is not None and not fu_entry.get("rolled_back", False):
        for required in ("version", "file", "sha256", "status", "engine_key"):
            if required not in fu_entry:
                raise ManifestSchemaError(
                    f"followup_catalogue manifest entry missing required field: {required}"
                )
        if fu_entry["engine_key"] != "financial_age_confidence":
            raise ManifestSchemaError(
                f"followup_catalogue.engine_key must be 'financial_age_confidence', got {fu_entry['engine_key']!r}"
            )
        if fu_entry["status"] not in ("SCAFFOLD", "CERTIFIED"):
            raise ManifestSchemaError(
                f"followup_catalogue.status must be SCAFFOLD or CERTIFIED, got {fu_entry['status']!r}"
            )
        _fu = _load_validated(fu_entry, "followup_catalogue")

        # Schema-shape invariants (apply to both SCAFFOLD and CERTIFIED tiers).
        for required in ("schema_version", "version", "status", "engine_key", "followups"):
            if required not in _fu:
                raise BootInvariantError(
                    f"INVARIANT_FAILED: followup_catalogue missing required field {required!r}"
                )
        if _fu["engine_key"] != "financial_age_confidence":
            raise BootInvariantError(
                "INVARIANT_FAILED: followup_catalogue.engine_key must be 'financial_age_confidence'"
            )
        if _fu["status"] != fu_entry["status"]:
            raise BootInvariantError(
                f"INVARIANT_FAILED: followup_catalogue in-file status ({_fu['status']!r}) "
                f"disagrees with manifest ({fu_entry['status']!r})"
            )
        if not isinstance(_fu["followups"], list):
            raise BootInvariantError(
                "INVARIANT_FAILED: followup_catalogue.followups must be a list"
            )

        # CERTIFIED-tier invariants — enforced only when authorship lands.
        if _fu["status"] == "CERTIFIED":
            if not _fu["followups"]:
                raise BootInvariantError(
                    "INVARIANT_FAILED: followup_catalogue is CERTIFIED but has zero entries"
                )
            for fu_row in _fu["followups"]:
                for required in ("followup_id", "question_id",
                                 "applicable_when", "completion_predicate"):
                    if required not in fu_row:
                        raise BootInvariantError(
                            f"INVARIANT_FAILED: followup_catalogue entry "
                            f"{fu_row.get('followup_id', '?')} missing {required!r}"
                        )
            fu_ids = [row["followup_id"] for row in _fu["followups"]]
            if len(set(fu_ids)) != len(fu_ids):
                raise BootInvariantError(
                    "INVARIANT_FAILED: followup_catalogue followup_id must be unique"
                )

        _followup_catalogue_frozen = MappingProxyType(dict(_fu))
        _followup_catalogue_status = _fu["status"]

    # SHA bundle composes assessment_runtime_hash per Architecture Council.
    manifest_sha = _sha256_of(manifest_path)
    _sha_bundle.clear()
    _sha_bundle.update({
        "manifest_sha": manifest_sha,
        "ffq_master_json_sha": ffq_entry["sha256"],
        "ffq_master_source_sha": ffq_entry.get("source_sha256"),
        "cad_json_sha": cad_entry["sha256"],
        "cad_source_sha": cad_entry.get("source_sha256"),
        "rules_engine_json_sha": re_entry["sha256"],
        "rules_engine_source_sha": re_entry.get("source_sha256"),
        "gvd_json_sha": gvd_entry["sha256"],
        "gvd_source_sha": gvd_entry.get("source_sha256"),
    })

    # Build lookup tables.
    _questions_in_order.clear()
    _questions_by_id.clear()
    _option_score_map.clear()
    _pillars_frozen.clear()
    for q in questions:
        _questions_in_order.append(q)
        _questions_by_id[q["question_id"]] = q
        _option_score_map[q["question_id"]] = {
            f"opt_{o['score']}": o["score"] for o in q["response_options"]
        }
    for p in pillars:
        _pillars_frozen.append(p)

    logger.info(
        "ffq_v3.config.loader booted OK: ffq_master=%s cad=%s rules_engine=%s "
        "manifest_sha=%s questions=%d cad_attrs=%d re_scoring=%d routing=%s",
        ffq_entry["version"], cad_entry["version"], re_entry["version"],
        manifest_sha[:12], len(questions), len(cad_attrs),
        len(rules_engine.get("scoring_engine", [])), _routing_policy,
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



# ---------------------------------------------------------------------------
# Sprint 3: CAD + Rules Engine accessors + SHA bundle + runtime hash
# ---------------------------------------------------------------------------
def get_cad() -> Dict[str, Any]:
    """Full CAD document — server-side. Never serialize wholesale to clients."""
    if _cad_frozen is None:
        raise FailClosedError("Config not loaded")
    return dict(_cad_frozen)


def get_rules_engine() -> Dict[str, Any]:
    """Full Rules Engine document — server-side. Never serialize wholesale to clients."""
    if _rules_engine_frozen is None:
        raise FailClosedError("Config not loaded")
    return dict(_rules_engine_frozen)


def get_gvd() -> Dict[str, Any]:
    """Full Golden Validation Dataset — server-side. 50 certified cases.
    Used by the regression firewall (pytest test_sprint3.py).
    """
    if _gvd_frozen is None:
        raise FailClosedError("Config not loaded")
    return dict(_gvd_frozen)


def get_readiness_artifact() -> Optional[Dict[str, Any]]:
    """Frozen readiness_composite_rule artifact (Sprint 5 first activation).

    Returns None if the artifact is not registered in the manifest OR is
    manifest-marked rolled_back. Engines MUST treat None as "engine remains
    in its fail-closed stub" — do not derive.
    """
    if _readiness_artifact_frozen is None:
        return None
    return dict(_readiness_artifact_frozen)


def get_followup_catalogue_artifact() -> Optional[Dict[str, Any]]:
    """Frozen followup_catalogue artifact (RC-2 Path A scaffold).

    Returns the full artifact dict (including `followups` list, which may be
    empty when the catalogue is SCAFFOLD-tier) or None when the manifest has
    no entry (or the entry is rolled_back).

    Engines MUST check `get_followup_catalogue_status() == "CERTIFIED"`
    before deriving anything from this artifact — a SCAFFOLD-tier catalogue
    is loaded ONLY so downstream engines can name it in fail-closed
    diagnostics; its content is not authoritative.
    """
    if _followup_catalogue_frozen is None:
        return None
    return dict(_followup_catalogue_frozen)


def get_followup_catalogue_status() -> Optional[str]:
    """Returns "SCAFFOLD", "CERTIFIED", or None (artifact not loaded).

    This is the single source of truth for confidence-engine activation
    gating. Any code that derives from the follow-up catalogue MUST short-
    circuit unless this returns "CERTIFIED".
    """
    return _followup_catalogue_status


def get_sha_bundle() -> Dict[str, Optional[str]]:
    """SHA bundle written to every Version Ledger record (per AC directive).

    Returns a copy so callers can't mutate the boot-frozen view.
    """
    if not _sha_bundle:
        raise FailClosedError("Config not loaded")
    return dict(_sha_bundle)


def compute_assessment_runtime_hash() -> str:
    """Composite SHA-256 fingerprint for replay-determinism.

    Combines all canonical SHAs into one stable hash. Stamped on every
    assessment's Version Ledger. If any underlying config changes, this hash
    changes — historical assessments remain reproducibly tied to the exact
    build they ran against.
    """
    if not _sha_bundle:
        raise FailClosedError("Config not loaded")
    # Deterministic concatenation order — never sort, never modify.
    parts = [
        _sha_bundle.get("manifest_sha") or "",
        _sha_bundle.get("ffq_master_json_sha") or "",
        _sha_bundle.get("cad_json_sha") or "",
        _sha_bundle.get("rules_engine_json_sha") or "",
        _sha_bundle.get("gvd_json_sha") or "",
    ]
    return hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
