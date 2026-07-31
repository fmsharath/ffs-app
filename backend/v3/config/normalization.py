"""Sprint 3 — Shared Deterministic Normalization Layer.

Per Architecture Council directive: the loader must NOT become the permanent
parser. This module is the single, versioned, tested implementation of the
parsing logic used by:
  - the fail-closed loader (boot invariant validation),
  - the scoring pipeline (runtime evaluation),
  - the GVD test harness (golden replay),
  - any future migration script.

Constitutional posture:
  - Deterministic. Same input → identical output every call, every build.
  - Fail closed. If a string contains an ATTR-like or Q-like token that
    cannot be parsed cleanly, callers must surface an error — never silently
    skip.
  - Pure. No I/O, no DB, no global state. Importable from any sprint.

Source-data conventions this layer normalizes:
  1. CAD-`canonical_attribute_id` columns named singular may contain multiple
     newline-separated ATTRs. We extract them all.
  2. Cross-Question contradiction rules encode triggers as 'Q12 + Q14'. We
     parse the conjunction and surface the constituent question ids.
  3. Free-text formulas ("Q1_Normalized = ((Q1_Score - 1) / 6) × 100") stay
     verbatim; the rules interpreter parses them at evaluation time.
"""
from __future__ import annotations

import re
from typing import Any, Iterable, List, Set, Tuple

# Versioned so the GVD harness can pin the parser revision in its golden
# fingerprints. Bump on any logic change.
NORMALIZATION_VERSION = "1.0.0"

# Canonical token regexes — the only place these patterns are defined.
ATTR_TOKEN_RE = re.compile(r"\bATTR_[A-Z0-9_]+\b")
Q_TOKEN_RE = re.compile(r"\bQ\d+\b")


def extract_attr_tokens(value: Any) -> List[str]:
    """Return every ATTR_* token found in `value`. Deterministic order:
    appearance order within each string; lists processed in order.

    Accepts: str | list[str] | None. Anything else raises TypeError.
    """
    if value is None:
        return []
    if isinstance(value, str):
        return ATTR_TOKEN_RE.findall(value)
    if isinstance(value, list):
        out: List[str] = []
        for item in value:
            if item is None:
                continue
            if not isinstance(item, str):
                raise TypeError(
                    f"extract_attr_tokens: list items must be str, got {type(item).__name__}"
                )
            out.extend(ATTR_TOKEN_RE.findall(item))
        return out
    raise TypeError(f"extract_attr_tokens: unsupported type {type(value).__name__}")


def extract_q_tokens(value: Any) -> List[str]:
    """Return every Q<n> token found in `value`. Same contract as extract_attr_tokens.

    Handles compound expressions like 'Q12 + Q14' by surfacing both Q12 and Q14.
    """
    if value is None:
        return []
    if isinstance(value, str):
        return Q_TOKEN_RE.findall(value)
    if isinstance(value, list):
        out: List[str] = []
        for item in value:
            if item is None:
                continue
            if not isinstance(item, str):
                raise TypeError(
                    f"extract_q_tokens: list items must be str, got {type(item).__name__}"
                )
            out.extend(Q_TOKEN_RE.findall(item))
        return out
    raise TypeError(f"extract_q_tokens: unsupported type {type(value).__name__}")


def is_compound_q_expression(s: str) -> bool:
    """True if `s` contains more than one Q-token (e.g. 'Q12 + Q14')."""
    if not isinstance(s, str):
        return False
    return len(Q_TOKEN_RE.findall(s)) > 1


def validate_references_or_die(
    *,
    rules_engine: dict,
    cad_attribute_ids: Set[str],
    ffq_master_question_ids: Set[str],
) -> Tuple[Set[str], Set[str]]:
    """Boot-time reference validator.

    Walks every ATTR_* and Q-id reference in the rules_engine document and
    asserts each one resolves against (cad_attribute_ids, ffq_master_question_ids).

    Returns (referenced_attrs, referenced_qs) on success.

    Raises ValueError on the first orphan — fail-closed by design.

    NOTE: Narrative_Assembly_Rules is intentionally excluded: its
    `canonical_dependency_attribute_ids` column carries sheet-name tokens
    (BEHAVIOUR_ENGINE_Rules, CRP_MIRROR_THEME, ...) not ATTR_* ids — per
    mapping spec §B.16.
    """
    attr_ref_fields = [
        ("scoring_engine", "canonical_attribute_ids"),
        ("behaviour_attribute_rules", "canonical_attribute_id"),
        ("behaviour_engine_rules", "source_canonical_attribute_ids"),
        ("contradiction_rules", "canonical_attribute_ids"),
        ("opportunity_rules", "canonical_attribute_ids"),
        ("readiness_rules", "canonical_attribute_id"),
        ("financial_age_rules", "canonical_attribute_ids"),
        ("lead_qualification_rules", "canonical_attribute_ids"),
        ("archetype_rules", "canonical_attribute_ids"),
    ]
    referenced_attrs: Set[str] = set()
    for section, field in attr_ref_fields:
        for rec in rules_engine.get(section, []):
            for tok in extract_attr_tokens(rec.get(field)):
                if tok not in cad_attribute_ids:
                    raise ValueError(
                        f"ATTR_REF_ORPHAN: {section}/row{rec.get('source',{}).get('row')} "
                        f"references unknown attribute {tok!r} (field={field!r})"
                    )
                referenced_attrs.add(tok)

    q_ref_fields = [
        ("scoring_engine", "qid"),
        ("pillar_score_rules", "question_ids"),
        ("behaviour_attribute_rules", "contributing_questions"),
        ("behaviour_engine_rules", "source_questions"),
        ("contradiction_rules", "trigger_questions"),
        ("opportunity_rules", "source_questions"),
        ("readiness_rules", "contributing_questions"),
        ("financial_age_rules", "source_questions"),
        ("lead_qualification_rules", "source_questions"),
    ]
    referenced_qs: Set[str] = set()
    for section, field in q_ref_fields:
        for rec in rules_engine.get(section, []):
            for tok in extract_q_tokens(rec.get(field)):
                if tok not in ffq_master_question_ids:
                    raise ValueError(
                        f"Q_REF_ORPHAN: {section}/row{rec.get('source',{}).get('row')} "
                        f"references unknown question {tok!r} (field={field!r})"
                    )
                referenced_qs.add(tok)

    return referenced_attrs, referenced_qs


def assert_pillar_consistency(rules_engine: dict) -> None:
    """Every pillar referenced by Scoring_Engine must have a Pillar_Score_Rules row.
    Raises ValueError on mismatch.
    """
    scoring_pillars = {
        r["pillar"] for r in rules_engine.get("scoring_engine", []) if r.get("pillar")
    }
    rule_pillars = {
        r["pillar"] for r in rules_engine.get("pillar_score_rules", []) if r.get("pillar")
    }
    missing = sorted(scoring_pillars - rule_pillars)
    if missing:
        raise ValueError(f"PILLAR_RULE_MISSING: {missing}")


def assert_scoring_engine_invariants(rules_engine: dict) -> None:
    """Per-row sanity checks the loader runs at boot. Fails closed."""
    for r in rules_engine.get("scoring_engine", []):
        wm = r.get("weight_multiplier")
        if wm is None or not isinstance(wm, (int, float)) or wm <= 0:
            raise ValueError(
                f"SCORING_INVARIANT: {r.get('qid')} has invalid weight_multiplier {wm!r}"
            )
    for r in rules_engine.get("pillar_score_rules", []):
        qc = r.get("question_count")
        mv = r.get("minimum_valid_responses")
        if not isinstance(qc, int) or not isinstance(mv, int) or qc < mv:
            raise ValueError(
                f"PILLAR_RULE_INVARIANT: {r.get('pillar_rule_id')} "
                f"question_count={qc}, minimum_valid_responses={mv}"
            )


def assert_version_compatibility(
    *,
    manifest: dict,
    ffq_master_version: str,
    rules_engine_version: str,
    cad_version: str,
) -> None:
    """Check the manifest's `version_compatibility` matrix declares a
    coherent triple between the three configs. Fails closed on any mismatch.
    """
    vc = manifest.get("version_compatibility")
    if not vc or not isinstance(vc, dict):
        raise ValueError("VERSION_COMPATIBILITY_MISSING: manifest.version_compatibility absent")

    fm_key = f"ffq_master@{ffq_master_version}"
    re_key = f"rules_engine@{rules_engine_version}"
    cad_key = f"cad@{cad_version}"

    fm_block = vc.get(fm_key)
    if not fm_block or re_key not in fm_block.get("compatible_with", []) \
            or cad_key not in fm_block.get("compatible_with", []):
        raise ValueError(
            f"VERSION_COMPATIBILITY_MISMATCH: {fm_key} not compatible with "
            f"({re_key}, {cad_key}) per manifest"
        )

    re_block = vc.get(re_key)
    if not re_block or cad_key not in re_block.get("requires", []) \
            or fm_key not in re_block.get("requires", []):
        raise ValueError(
            f"VERSION_COMPATIBILITY_MISMATCH: {re_key} requires {cad_key} + {fm_key} per manifest"
        )

    cad_block = vc.get(cad_key)
    if not cad_block or re_key not in cad_block.get("compatible_with", []) \
            or fm_key not in cad_block.get("compatible_with", []):
        raise ValueError(
            f"VERSION_COMPATIBILITY_MISMATCH: {cad_key} not compatible with "
            f"({re_key}, {fm_key}) per manifest"
        )
