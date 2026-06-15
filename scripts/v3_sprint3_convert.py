"""Sprint 3 XLSX -> JSON Conversion (governed, deterministic).

Inputs (canonical, do NOT rename):
    /tmp/cad_v1.xlsx          (FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx)
    /tmp/re_certified.xlsx    (FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx)

Outputs:
    /app/backend/v3/config/cad.json
    /app/backend/v3/config/rules_engine.json
    /app/backend/v3/config/config_manifest.json    (updated in-place)
    /app/memory/ffq_v3_sprint3_spot_audit.md       (full audit)

Conversion rules: see /app/memory/ffq_v3_sprint3_mapping_spec.md
Constitutional posture: no silent fallback, no inferred enums, formulas preserved
verbatim, every record carries {workbook,sheet,row} provenance.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import openpyxl

# Regex-based reference extractors. Source workbook conventions:
#  - Some "singular" ATTR columns contain newline-separated multi-ATTR strings.
#  - Cross-Question contradiction rules encode triggers as "Q12 + Q14".
# These regexes extract every ATTR_*/Q<n> token regardless of how the source
# packed them, so boot invariants validate every real reference.
ATTR_TOKEN_RE = re.compile(r"\bATTR_[A-Z0-9_]+\b")
Q_TOKEN_RE = re.compile(r"\bQ\d+\b")

CAD_SRC = Path("/tmp/cad_v1.xlsx")
RE_SRC = Path("/tmp/re_certified.xlsx")

CAD_OUT = Path("/app/backend/v3/config/cad.json")
RE_OUT = Path("/app/backend/v3/config/rules_engine.json")
MANIFEST_PATH = Path("/app/backend/v3/config/config_manifest.json")
FFQ_MASTER_PATH = Path("/app/backend/v3/config/ffq_master.json")
AUDIT_OUT = Path("/app/memory/ffq_v3_sprint3_spot_audit.md")

# Canonical source-file names recorded in JSON (per the approved mapping spec).
CAD_SRC_NAME = "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx"
RE_SRC_NAME = "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx"

GENERATOR = "emergent.ffq.xlsx2json.v1"
ISO_NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

# Top-level warnings list (audit output)
WARNINGS: List[str] = []


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_of_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def cell(ws, row: int, col: int):
    return ws.cell(row=row, column=col).value


def split_lines(v) -> List[str]:
    if v is None:
        return []
    s = str(v).strip()
    if not s:
        return []
    return [p.strip() for p in s.split("\n") if p.strip()]


def split_semicolons(v) -> List[str]:
    if v is None:
        return []
    s = str(v).strip()
    if not s:
        return []
    return [p.strip() for p in s.split(";") if p.strip()]


def yes_no_to_bool(v, ctx: str) -> Optional[bool]:
    if v is None:
        WARNINGS.append(f"yes_no missing value at {ctx} -> emitted null")
        return None
    s = str(v).strip().lower()
    if s == "yes":
        return True
    if s == "no":
        return False
    WARNINGS.append(f"yes_no non-canonical value {v!r} at {ctx} -> emitted null")
    return None


def verbatim_str(v) -> Optional[str]:
    if v is None:
        return None
    s = str(v)
    return s if s != "" else None


# ---------------------------------------------------------------------------
# CAD conversion
# ---------------------------------------------------------------------------
def convert_cad(src_sha: str) -> Dict[str, Any]:
    wb = openpyxl.load_workbook(CAD_SRC, data_only=True)

    # --- Canonical_Attributes (45 rows × 24 cols, header row 1) ----------
    ws = wb["Canonical_Attributes"]
    attributes: List[Dict[str, Any]] = []
    for r in range(2, ws.max_row + 1):
        attr_id = cell(ws, r, 1)
        if attr_id is None or not str(attr_id).strip():
            continue
        ctx = f"Canonical_Attributes!row{r}"
        rec = {
            "attribute_id":               str(attr_id).strip(),
            "display_name":               verbatim_str(cell(ws, r, 2)),
            "category":                   verbatim_str(cell(ws, r, 3)),
            "canonical_definition":       verbatim_str(cell(ws, r, 4)),
            "why_it_matters":             verbatim_str(cell(ws, r, 5)),
            "derived_from_questions":     split_lines(cell(ws, r, 6)),
            "derived_from_followups":     split_lines(cell(ws, r, 7)),
            "primary_engine":             verbatim_str(cell(ws, r, 8)),
            "secondary_engines":          split_lines(cell(ws, r, 9)),
            "user_visible":               yes_no_to_bool(cell(ws, r, 10), f"{ctx} col J user_visible"),
            "stability":                  verbatim_str(cell(ws, r, 11)),
            "pfa_trackable":              yes_no_to_bool(cell(ws, r, 12), f"{ctx} col L pfa_trackable"),
            "behavioural_influence_weight": verbatim_str(cell(ws, r, 13)),
            "used_in_financial_identity": yes_no_to_bool(cell(ws, r, 14), f"{ctx} col N"),
            "used_in_financial_age":      yes_no_to_bool(cell(ws, r, 15), f"{ctx} col O"),
            "used_in_readiness":          yes_no_to_bool(cell(ws, r, 16), f"{ctx} col P"),
            "used_in_contradictions":     yes_no_to_bool(cell(ws, r, 17), f"{ctx} col Q"),
            "used_in_opportunities":      yes_no_to_bool(cell(ws, r, 18), f"{ctx} col R"),
            "related_attribute_ids":      split_lines(cell(ws, r, 19)),
            "contradiction_links_text":   verbatim_str(cell(ws, r, 20)),
            "opportunity_links":          split_lines(cell(ws, r, 21)),
            "narrative_keywords":         split_semicolons(cell(ws, r, 22)),
            "crm_value":                  verbatim_str(cell(ws, r, 23)),
            "developer_notes":            verbatim_str(cell(ws, r, 24)),
            "source": {"workbook": CAD_SRC_NAME, "sheet": "Canonical_Attributes", "row": r},
        }
        attributes.append(rec)

    # --- Governance_Rules (5 rows × 5 cols) ------------------------------
    ws = wb["Governance_Rules"]
    governance: List[Dict[str, Any]] = []
    for r in range(2, ws.max_row + 1):
        rid = cell(ws, r, 1)
        if rid is None or not str(rid).strip():
            continue
        governance.append({
            "rule_id":               str(rid).strip(),
            "rule_name":             verbatim_str(cell(ws, r, 2)),
            "canonical_rule":        verbatim_str(cell(ws, r, 3)),
            "implementation_impact": verbatim_str(cell(ws, r, 4)),
            "complexity":            verbatim_str(cell(ws, r, 5)),
            "source": {"workbook": CAD_SRC_NAME, "sheet": "Governance_Rules", "row": r},
        })

    # --- Attribute_Categories (7 rows × 3 cols) --------------------------
    ws = wb["Attribute_Categories"]
    categories: List[Dict[str, Any]] = []
    for r in range(2, ws.max_row + 1):
        cat = cell(ws, r, 1)
        if cat is None or not str(cat).strip():
            continue
        categories.append({
            "category":    str(cat).strip(),
            "description": verbatim_str(cell(ws, r, 2)),
            "primary_use": verbatim_str(cell(ws, r, 3)),
            "source": {"workbook": CAD_SRC_NAME, "sheet": "Attribute_Categories", "row": r},
        })

    return {
        "schema_version":  "1.0.0",
        "cad_version":     "1.0.0",
        "source_file":     CAD_SRC_NAME,
        "source_sha256":   src_sha,
        "generated_at":    ISO_NOW,
        "generator":       GENERATOR,
        "attributes":            attributes,
        "governance_rules":      governance,
        "attribute_categories":  categories,
    }


# ---------------------------------------------------------------------------
# Rules Engine conversion
# ---------------------------------------------------------------------------
def _emit_rule(ws, r: int, sheet_name: str, mapping: List, derived_id: Optional[str] = None) -> Dict[str, Any]:
    """Generic row emitter.

    mapping: list of tuples (key, col_index_1based, transform_callable_or_None)
    transform_callable receives the raw cell value, returns the emitted value.
    If None, value is passed through verbatim_str.
    """
    rec: Dict[str, Any] = {}
    for key, col, transform in mapping:
        raw = cell(ws, r, col)
        rec[key] = transform(raw) if transform else verbatim_str(raw)
    rec["source"] = {"workbook": RE_SRC_NAME, "sheet": sheet_name, "row": r}
    return rec


def convert_rules_engine(src_sha: str) -> Dict[str, Any]:
    wb = openpyxl.load_workbook(RE_SRC, data_only=True)

    # --- Score_Bands (7 rows × 6 cols) -----------------------------------
    ws = wb["Score_Bands"]
    score_bands = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 6) is None:  # Score_Band_ID col F
            continue
        score_bands.append({
            "score_band_id":           str(cell(ws, r, 6)).strip(),
            "min_score":               int(cell(ws, r, 1)),
            "max_score":               int(cell(ws, r, 2)),
            "financial_fitness_level": verbatim_str(cell(ws, r, 3)),
            "user_facing_description": verbatim_str(cell(ws, r, 4)),
            "implementation_note":     verbatim_str(cell(ws, r, 5)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Score_Bands", "row": r},
        })

    # --- Scoring_Engine (24 rows × 13 cols) ------------------------------
    ws = wb["Scoring_Engine"]
    scoring_engine = []
    for r in range(2, ws.max_row + 1):
        qid = cell(ws, r, 1)
        if qid is None or not str(qid).strip():
            continue
        qno_raw = cell(ws, r, 2)
        try:
            qno = int(qno_raw) if qno_raw is not None else None
        except (TypeError, ValueError):
            qno = None
            WARNINGS.append(f"Scoring_Engine!row{r} col B Question No non-numeric: {qno_raw!r}")
        scoring_engine.append({
            "scoring_rule_id":          str(qid).strip(),  # derived from QID per spec
            "qid":                      str(qid).strip(),
            "question_no":              qno,
            "pillar":                   verbatim_str(cell(ws, r, 3)),
            "sub_segment":              verbatim_str(cell(ws, r, 4)),
            "construct":                verbatim_str(cell(ws, r, 5)),
            "canonical_attribute_ids":  split_lines(cell(ws, r, 6)),
            "weight_classification":    verbatim_str(cell(ws, r, 7)),
            "weight_multiplier":        float(cell(ws, r, 8)) if cell(ws, r, 8) is not None else None,
            "valid_response_rule":      verbatim_str(cell(ws, r, 9)),
            "normalized_score_formula": verbatim_str(cell(ws, r, 10)),
            "weighted_score_formula":   verbatim_str(cell(ws, r, 11)),
            "na_handling":              verbatim_str(cell(ws, r, 12)),
            "score_contribution":       verbatim_str(cell(ws, r, 13)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Scoring_Engine", "row": r},
        })

    # --- Pillar_Score_Rules (6 rows × 8 cols) ----------------------------
    ws = wb["Pillar_Score_Rules"]
    pillar_score_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 8) is None:  # Pillar_Rule_ID col H
            continue
        pillar_score_rules.append({
            "pillar_rule_id":            str(cell(ws, r, 8)).strip(),
            "pillar":                    verbatim_str(cell(ws, r, 1)),
            "question_ids":              split_lines(cell(ws, r, 2)),
            "question_count":            int(cell(ws, r, 3)),
            "minimum_valid_responses":   int(cell(ws, r, 4)),
            "pillar_score_formula":      verbatim_str(cell(ws, r, 5)),
            "pillar_output_rule":        verbatim_str(cell(ws, r, 6)),
            "notes":                     verbatim_str(cell(ws, r, 7)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Pillar_Score_Rules", "row": r},
        })

    # --- Behaviour_Attribute_Rules (98 rows × 7 cols) --------------------
    ws = wb["Behaviour_Attribute_Rules"]
    behaviour_attribute_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 7) is None:  # rule id col G
            continue
        behaviour_attribute_rules.append({
            "behaviour_attribute_rule_id": str(cell(ws, r, 7)).strip(),
            "canonical_attribute_id":      verbatim_str(cell(ws, r, 1)),
            "behavioural_attribute_label": verbatim_str(cell(ws, r, 2)),
            "contributing_questions":      split_lines(cell(ws, r, 3)),
            "aggregation_rule":            verbatim_str(cell(ws, r, 4)),
            "used_by":                     split_lines(cell(ws, r, 5)),
            "interpretation_rule":         verbatim_str(cell(ws, r, 6)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Behaviour_Attribute_Rules", "row": r},
        })

    # --- Behaviour_Engine_Rules (106 rows × 7 cols) ----------------------
    ws = wb["Behaviour_Engine_Rules"]
    behaviour_engine_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 7) is None:
            continue
        behaviour_engine_rules.append({
            "behaviour_rule_id":               str(cell(ws, r, 7)).strip(),
            "behaviour_label":                 verbatim_str(cell(ws, r, 1)),
            "source_canonical_attribute_ids":  split_lines(cell(ws, r, 2)),
            "source_questions":                split_lines(cell(ws, r, 3)),
            "trigger_logic":                   verbatim_str(cell(ws, r, 4)),
            "user_facing_use":                 verbatim_str(cell(ws, r, 5)),
            "internal_use":                    verbatim_str(cell(ws, r, 6)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Behaviour_Engine_Rules", "row": r},
        })

    # --- Contradiction_Rules (98 rows × 10 cols) -------------------------
    ws = wb["Contradiction_Rules"]
    contradiction_rules = []
    for r in range(2, ws.max_row + 1):
        rid = cell(ws, r, 1)
        if rid is None or not str(rid).strip():
            continue
        contradiction_rules.append({
            "contradiction_rule_id":   str(rid).strip(),
            "rule_type":               verbatim_str(cell(ws, r, 2)),
            "trigger_questions":       split_lines(cell(ws, r, 3)),
            "condition":               verbatim_str(cell(ws, r, 4)),
            "contradiction_label":     verbatim_str(cell(ws, r, 5)),
            "canonical_attribute_ids": split_lines(cell(ws, r, 6)),
            "severity":                verbatim_str(cell(ws, r, 7)),
            "output_audience":         verbatim_str(cell(ws, r, 8)),
            "narrative_template":      verbatim_str(cell(ws, r, 9)),
            "score_impact":            verbatim_str(cell(ws, r, 10)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Contradiction_Rules", "row": r},
        })

    # --- Opportunity_Rules (51 rows × 8 cols) ----------------------------
    ws = wb["Opportunity_Rules"]
    opportunity_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 8) is None:
            continue
        opportunity_rules.append({
            "opportunity_rule_id":     str(cell(ws, r, 8)).strip(),
            "opportunity_label":       verbatim_str(cell(ws, r, 1)),
            "canonical_attribute_ids": split_lines(cell(ws, r, 2)),
            "source_questions":        split_lines(cell(ws, r, 3)),
            "trigger_logic":           verbatim_str(cell(ws, r, 4)),
            "priority_logic":          verbatim_str(cell(ws, r, 5)),
            "user_facing_language":    verbatim_str(cell(ws, r, 6)),
            "internal_use":            verbatim_str(cell(ws, r, 7)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Opportunity_Rules", "row": r},
        })

    # --- Readiness_Rules (5 rows × 9 cols) -------------------------------
    ws = wb["Readiness_Rules"]
    readiness_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 9) is None:
            continue
        readiness_rules.append({
            "readiness_rule_id":       str(cell(ws, r, 9)).strip(),
            "readiness_dimension":     verbatim_str(cell(ws, r, 1)),
            "canonical_attribute_id":  verbatim_str(cell(ws, r, 2)),
            "contributing_questions":  split_lines(cell(ws, r, 3)),
            "calculation":             verbatim_str(cell(ws, r, 4)),
            "high_rule":               verbatim_str(cell(ws, r, 5)),
            "medium_rule":             verbatim_str(cell(ws, r, 6)),
            "low_rule":                verbatim_str(cell(ws, r, 7)),
            "interpretation":          verbatim_str(cell(ws, r, 8)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Readiness_Rules", "row": r},
        })

    # --- Financial_Age_Rules (6 rows × 7 cols) ---------------------------
    ws = wb["Financial_Age_Rules"]
    financial_age_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 7) is None:
            continue
        financial_age_rules.append({
            "financial_age_rule_id":   str(cell(ws, r, 7)).strip(),
            "component":               verbatim_str(cell(ws, r, 1)),
            "canonical_attribute_ids": split_lines(cell(ws, r, 2)),
            "source_questions":        split_lines(cell(ws, r, 3)),
            "weight":                  verbatim_str(cell(ws, r, 4)),
            "calculation_rule":        verbatim_str(cell(ws, r, 5)),
            "behavioural_meaning":     verbatim_str(cell(ws, r, 6)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Financial_Age_Rules", "row": r},
        })

    # --- Financial_Age_Bands (6 rows × 5 cols) ---------------------------
    ws = wb["Financial_Age_Bands"]
    financial_age_bands = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 5) is None:
            continue
        financial_age_bands.append({
            "age_band_id":               str(cell(ws, r, 5)).strip(),
            "financial_age_score_range": verbatim_str(cell(ws, r, 1)),
            "financial_age_label":       verbatim_str(cell(ws, r, 2)),
            "description":               verbatim_str(cell(ws, r, 3)),
            "shareability_note":         verbatim_str(cell(ws, r, 4)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Financial_Age_Bands", "row": r},
        })

    # --- Lead_Qualification_Rules (90 rows × 9 cols) ---------------------
    ws = wb["Lead_Qualification_Rules"]
    lead_qualification_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 9) is None:
            continue
        lead_qualification_rules.append({
            "lead_rule_id":              str(cell(ws, r, 9)).strip(),
            "lead_signal":               verbatim_str(cell(ws, r, 1)),
            "canonical_attribute_ids":   split_lines(cell(ws, r, 2)),
            "source_questions":          split_lines(cell(ws, r, 3)),
            "trigger_logic":             verbatim_str(cell(ws, r, 4)),
            "severity_rule":             verbatim_str(cell(ws, r, 5)),
            "crm_tag":                   verbatim_str(cell(ws, r, 6)),
            "why_it_matters":            verbatim_str(cell(ws, r, 7)),
            "suggested_internal_action": verbatim_str(cell(ws, r, 8)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Lead_Qualification_Rules", "row": r},
        })

    # --- Archetype_Rules (8 rows × 7 cols) -------------------------------
    ws = wb["Archetype_Rules"]
    archetype_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 7) is None:
            continue
        archetype_rules.append({
            "archetype_rule_id":       str(cell(ws, r, 7)).strip(),
            "archetype":               verbatim_str(cell(ws, r, 1)),
            "canonical_attribute_ids": split_lines(cell(ws, r, 2)),
            "primary_conditions":      verbatim_str(cell(ws, r, 3)),
            "secondary_conditions":    verbatim_str(cell(ws, r, 4)),
            "narrative_direction":     verbatim_str(cell(ws, r, 5)),
            "crm_use":                 verbatim_str(cell(ws, r, 6)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Archetype_Rules", "row": r},
        })

    # --- Modular_Context_Modules (3 rows × 9 cols) -----------------------
    ws = wb["Modular_Context_Modules"]
    modular_context_modules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 9) is None:
            continue
        modular_context_modules.append({
            "module_rule_id":   str(cell(ws, r, 9)).strip(),
            "module":           verbatim_str(cell(ws, r, 1)),
            "trigger":          verbatim_str(cell(ws, r, 2)),
            "question":         verbatim_str(cell(ws, r, 3)),
            "type":             verbatim_str(cell(ws, r, 4)),
            "options_raw":      verbatim_str(cell(ws, r, 5)),
            "captured_fields":  split_lines(cell(ws, r, 6)),
            "used_by":          split_lines(cell(ws, r, 7)),
            "score_impact":     verbatim_str(cell(ws, r, 8)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Modular_Context_Modules", "row": r},
        })

    # --- Narrative_Assembly_Rules (10 rows × 7 cols) ---------------------
    ws = wb["Narrative_Assembly_Rules"]
    narrative_assembly_rules = []
    for r in range(2, ws.max_row + 1):
        if cell(ws, r, 7) is None:
            continue
        narrative_assembly_rules.append({
            "narrative_rule_id":                  str(cell(ws, r, 7)).strip(),
            "report_section":                     verbatim_str(cell(ws, r, 1)),
            "input_source":                       verbatim_str(cell(ws, r, 2)),
            "canonical_dependency_attribute_ids": split_lines(cell(ws, r, 3)),
            "assembly_rule":                      verbatim_str(cell(ws, r, 4)),
            "user_or_internal":                   verbatim_str(cell(ws, r, 5)),
            "notes":                              verbatim_str(cell(ws, r, 6)),
            "source": {"workbook": RE_SRC_NAME, "sheet": "Narrative_Assembly_Rules", "row": r},
        })

    return {
        "schema_version":      "1.0.0",
        "rules_engine_version": "3.0.0",
        "source_file":         RE_SRC_NAME,
        "source_sha256":       src_sha,
        "generated_at":        ISO_NOW,
        "generator":           GENERATOR,
        "cad_reference_required": "cad@1.0.0",
        "score_bands":               score_bands,
        "scoring_engine":            scoring_engine,
        "pillar_score_rules":        pillar_score_rules,
        "behaviour_attribute_rules": behaviour_attribute_rules,
        "behaviour_engine_rules":    behaviour_engine_rules,
        "contradiction_rules":       contradiction_rules,
        "opportunity_rules":         opportunity_rules,
        "readiness_rules":           readiness_rules,
        "financial_age_rules":       financial_age_rules,
        "financial_age_bands":       financial_age_bands,
        "lead_qualification_rules":  lead_qualification_rules,
        "archetype_rules":           archetype_rules,
        "modular_context_modules":   modular_context_modules,
        "narrative_assembly_rules":  narrative_assembly_rules,
    }


# ---------------------------------------------------------------------------
# Cross-check audit
# ---------------------------------------------------------------------------
def audit_cross_refs(cad: Dict[str, Any], re_doc: Dict[str, Any], ffq_master: Dict[str, Any]) -> Dict[str, Any]:
    attr_ids = {a["attribute_id"] for a in cad["attributes"]}
    qids = {q["question_id"] for q in ffq_master["questions"]}

    def extract_tokens(value: Any, token_re: re.Pattern) -> List[str]:
        """Regex-extract every matching token from a string or list-of-strings.
        Robust to source quirks (multi-line in singular columns, compound
        expressions like 'Q12 + Q14')."""
        items: List[str] = []
        if value is None:
            return items
        if isinstance(value, list):
            for v in value:
                if isinstance(v, str):
                    items.extend(token_re.findall(v))
        elif isinstance(value, str):
            items.extend(token_re.findall(value))
        return items

    # ATTR_* references — every section/field per mapping spec.
    attr_ref_fields = [
        ("scoring_engine", "canonical_attribute_ids"),
        ("behaviour_attribute_rules", "canonical_attribute_id"),    # singular per spec; may contain multi-line
        ("behaviour_engine_rules", "source_canonical_attribute_ids"),
        ("contradiction_rules", "canonical_attribute_ids"),
        ("opportunity_rules", "canonical_attribute_ids"),
        ("readiness_rules", "canonical_attribute_id"),              # singular per spec; may contain multi-line
        ("financial_age_rules", "canonical_attribute_ids"),
        ("lead_qualification_rules", "canonical_attribute_ids"),
        ("archetype_rules", "canonical_attribute_ids"),
    ]
    referenced_attrs: Dict[str, List[str]] = {}
    multi_line_singular_attrs: List[str] = []  # data-shape audit signal
    for section, field in attr_ref_fields:
        for rec in re_doc.get(section, []):
            val = rec.get(field)
            tokens = extract_tokens(val, ATTR_TOKEN_RE)
            # Flag singular fields whose value contains multiple ATTRs (source quirk)
            if field in ("canonical_attribute_id",) and isinstance(val, str) and len(tokens) > 1:
                multi_line_singular_attrs.append(
                    f"{section}/{rec.get('source',{}).get('row')} ({field}={len(tokens)} ATTRs)"
                )
            for it in tokens:
                referenced_attrs.setdefault(it, []).append(
                    f"{section}/{rec.get('source',{}).get('row')}"
                )

    # Narrative_Assembly_Rules contains non-ATTR_* references (sheet names like
    # BEHAVIOUR_ENGINE_Rules, CRP_MIRROR_THEME) — excluded from orphan check per
    # mapping spec note B.16.

    orphan_attrs_in_re = sorted(set(referenced_attrs.keys()) - attr_ids)
    orphan_attrs_in_cad = sorted(attr_ids - set(referenced_attrs.keys()))

    # Question references — same regex extraction for compound triggers.
    qref_fields = [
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
    referenced_qs: Dict[str, List[str]] = {}
    compound_q_expressions: List[str] = []
    for section, field in qref_fields:
        for rec in re_doc.get(section, []):
            val = rec.get(field)
            tokens = extract_tokens(val, Q_TOKEN_RE)
            # Detect compound expressions for the audit ("Q12 + Q14")
            raw_items = val if isinstance(val, list) else [val] if isinstance(val, str) else []
            for raw in raw_items:
                if isinstance(raw, str) and len(Q_TOKEN_RE.findall(raw)) > 1:
                    compound_q_expressions.append(
                        f"{section}/{rec.get('source',{}).get('row')}: {raw!r}"
                    )
            for it in tokens:
                referenced_qs.setdefault(it, []).append(
                    f"{section}/{rec.get('source',{}).get('row')}"
                )

    orphan_qs = sorted(set(referenced_qs.keys()) - qids)
    unused_qs = sorted(qids - set(referenced_qs.keys()))

    # Pillar cross-check
    re_pillars_scoring = {r["pillar"] for r in re_doc.get("scoring_engine", []) if r.get("pillar")}
    re_pillars_rules = {r["pillar"] for r in re_doc.get("pillar_score_rules", []) if r.get("pillar")}
    missing_pillar_rules = sorted(re_pillars_scoring - re_pillars_rules)
    extra_pillar_rules = sorted(re_pillars_rules - re_pillars_scoring)

    return {
        "attr_ids_in_cad": len(attr_ids),
        "attr_ids_referenced_by_re": len(referenced_attrs),
        "orphan_attrs_in_re": orphan_attrs_in_re,
        "orphan_attrs_in_cad": orphan_attrs_in_cad,
        "multi_line_singular_attrs": multi_line_singular_attrs,
        "compound_q_expressions": compound_q_expressions,
        "qids_in_master": len(qids),
        "qids_referenced_by_re": len(referenced_qs),
        "orphan_qs_in_re": orphan_qs,
        "unused_qs_in_re": unused_qs,
        "missing_pillar_rules": missing_pillar_rules,
        "extra_pillar_rules": extra_pillar_rules,
    }


# ---------------------------------------------------------------------------
# Manifest update + atomic writes
# ---------------------------------------------------------------------------
def write_pretty_json(path: Path, data: Dict[str, Any]) -> str:
    """Write JSON deterministically (sorted keys not used to preserve insertion
    order which mirrors the spec). Returns the SHA-256 of the written bytes.
    """
    payload = json.dumps(data, ensure_ascii=False, indent=2)
    payload_bytes = payload.encode("utf-8")
    path.write_bytes(payload_bytes)
    return sha256_of_bytes(payload_bytes)


def update_manifest(cad_json_sha: str, cad_src_sha: str,
                    re_json_sha: str, re_src_sha: str,
                    audit: Dict[str, Any]) -> Dict[str, Any]:
    with MANIFEST_PATH.open("r", encoding="utf-8") as fp:
        manifest = json.load(fp)

    # Preserve existing ffq_master entry; add new ones.
    manifest["manifest_generated_at"] = ISO_NOW

    manifest["configs"]["cad"] = {
        "version": "1.0.0",
        "file": "cad.json",
        "sha256": cad_json_sha,
        "source_file": CAD_SRC_NAME,
        "source_sha256": cad_src_sha,
        "status": "CERTIFIED",
        "attributes_count": audit["attr_ids_in_cad"],
    }

    manifest["configs"]["rules_engine"] = {
        "version": "3.0.0",
        "file": "rules_engine.json",
        "sha256": re_json_sha,
        "source_file": RE_SRC_NAME,
        "source_sha256": re_src_sha,
        "status": "CERTIFIED",
        "cad_reference_required": "cad@1.0.0",
    }

    # Version compatibility matrix (Sprint 3 invariant — checked at boot)
    manifest["version_compatibility"] = {
        "ffq_master@3.0.0": {
            "compatible_with": ["rules_engine@3.0.0", "cad@1.0.0"],
        },
        "rules_engine@3.0.0": {
            "requires": ["cad@1.0.0", "ffq_master@3.0.0"],
        },
        "cad@1.0.0": {
            "compatible_with": ["rules_engine@3.0.0", "ffq_master@3.0.0"],
        },
    }

    # Drop delivered configs from the awaiting-delivery list.
    awaiting = manifest.get("configs_awaiting_delivery", [])
    manifest["configs_awaiting_delivery"] = [
        x for x in awaiting if x not in ("rules_engine", "cad")
    ]

    # Add Sprint 3 DCPs if needed (DCP-046 already present)
    # No new DCPs registered here — boot invariants are already governed by DCP-046.

    return manifest


# ---------------------------------------------------------------------------
# Audit markdown
# ---------------------------------------------------------------------------
def write_audit_md(cad: Dict[str, Any], re_doc: Dict[str, Any], audit: Dict[str, Any],
                   cad_json_sha: str, cad_src_sha: str,
                   re_json_sha: str, re_src_sha: str,
                   ffq_master_sha: str) -> None:
    lines: List[str] = []
    a = lines.append

    def block(title: str):
        a(f"\n## {title}\n")

    a("# Sprint 3 — Conversion Spot Audit")
    a("")
    a(f"**Generated:** {ISO_NOW}  ")
    a(f"**Generator:** `{GENERATOR}`  ")
    a("**Status:** 🟡 AWAITING FREEZE APPROVAL")
    a("")
    a("This is the post-generation audit of the deterministic XLSX→JSON conversion executed per `/app/memory/ffq_v3_sprint3_mapping_spec.md`.")
    a("")

    block("1. Source provenance (canonical paths preserved)")
    a("| Artifact | Path | SHA-256 |")
    a("|---|---|---|")
    a(f"| CAD source workbook | `/tmp/cad_v1.xlsx` (`{CAD_SRC_NAME}`) | `{cad_src_sha}` |")
    a(f"| Rules Engine source workbook | `/tmp/re_certified.xlsx` (`{RE_SRC_NAME}`) | `{re_src_sha}` |")
    a(f"| `cad.json` (emitted) | `/app/backend/v3/config/cad.json` | `{cad_json_sha}` |")
    a(f"| `rules_engine.json` (emitted) | `/app/backend/v3/config/rules_engine.json` | `{re_json_sha}` |")
    a(f"| `ffq_master.json` (existing, unchanged) | `/app/backend/v3/config/ffq_master.json` | `{ffq_master_sha}` |")
    a("")

    block("2. Record counts vs spec expectations")
    expected_re = {
        "score_bands": 7,
        "scoring_engine": 24,
        "pillar_score_rules": 6,
        "behaviour_attribute_rules": 98,
        "behaviour_engine_rules": 106,
        "contradiction_rules": 98,
        "opportunity_rules": 51,
        "readiness_rules": 5,
        "financial_age_rules": 6,
        "financial_age_bands": 6,
        "lead_qualification_rules": 90,
        "archetype_rules": 8,
        "modular_context_modules": 3,
        "narrative_assembly_rules": 10,
    }
    a("### CAD")
    a("| Section | Expected | Emitted | Status |")
    a("|---|---:|---:|---|")
    a(f"| attributes | 45 | {len(cad['attributes'])} | {'✅' if len(cad['attributes'])==45 else '❌'} |")
    a(f"| governance_rules | 5 | {len(cad['governance_rules'])} | {'✅' if len(cad['governance_rules'])==5 else '❌'} |")
    a(f"| attribute_categories | 7 | {len(cad['attribute_categories'])} | {'✅' if len(cad['attribute_categories'])==7 else '❌'} |")
    a("")
    a("### Rules Engine")
    a("| Section | Expected | Emitted | Status |")
    a("|---|---:|---:|---|")
    for section, exp in expected_re.items():
        got = len(re_doc.get(section, []))
        a(f"| {section} | {exp} | {got} | {'✅' if got==exp else '❌'} |")
    a("")

    block("3. Boot invariants (will be enforced by loader)")
    a("| # | Invariant | Result |")
    a("|---|---|---|")
    a(f"| 1 | CAD attributes count == 45 | {'✅' if len(cad['attributes'])==45 else '❌'} |")
    a(f"| 2 | Rules Engine scoring_engine == 24 | {'✅' if len(re_doc['scoring_engine'])==24 else '❌'} |")
    a(f"| 3 | Rules Engine pillar_score_rules == 6 | {'✅' if len(re_doc['pillar_score_rules'])==6 else '❌'} |")
    a(f"| 4 | Every ATTR_* in RE exists in CAD (no orphans) | {'✅' if not audit['orphan_attrs_in_re'] else '❌ FAIL: ' + ', '.join(audit['orphan_attrs_in_re'])} |")
    a(f"| 5 | Every question id in RE exists in FFQ Master | {'✅' if not audit['orphan_qs_in_re'] else '❌ FAIL: ' + ', '.join(audit['orphan_qs_in_re'])} |")
    a(f"| 6 | Every Scoring pillar appears in pillar_score_rules | {'✅' if not audit['missing_pillar_rules'] else '❌ FAIL: ' + ', '.join(audit['missing_pillar_rules'])} |")
    a("")
    a("**Extraction posture:** ATTR_* and Q-id references are validated by regex extraction (`ATTR_[A-Z0-9_]+`, `Q\\d+`) — robust to source-workbook quirks (multi-line content in singular columns, compound triggers like `Q12 + Q14`).")
    a("")
    a("**Source-data observations (recorded, not failures):**")
    a("")
    if audit.get('multi_line_singular_attrs'):
        a(f"- 🟡 {len(audit['multi_line_singular_attrs'])} 'singular' canonical_attribute_id cells in BAR/Readiness actually contain multiple newline-separated ATTRs. JSON preserves the raw verbatim string per mapping spec; loader uses regex extraction for reference validation. Affected rows:")
        for entry in audit['multi_line_singular_attrs']:
            a(f"  - `{entry}`")
    else:
        a("- ✅ Every 'singular' canonical_attribute_id cell holds exactly one ATTR.")
    a("")
    if audit.get('compound_q_expressions'):
        a(f"- 🟡 {len(audit['compound_q_expressions'])} compound question expressions detected (Cross-Question rules). JSON preserves verbatim; Sprint 3 evaluator parses these as 'all-of' conjunctions. Examples:")
        for entry in audit['compound_q_expressions']:
            a(f"  - `{entry}`")
    else:
        a("- ✅ No compound Q-expressions detected.")
    a("")
    a("**Soft warnings (do NOT fail boot, recorded for governance):**")
    a("")
    if audit['orphan_attrs_in_cad']:
        a(f"- 🟡 {len(audit['orphan_attrs_in_cad'])} ATTR_* defined in CAD but not referenced anywhere in Rules Engine: `{', '.join(audit['orphan_attrs_in_cad'])}`")
    else:
        a("- ✅ Every CAD attribute is referenced at least once by the Rules Engine.")
    if audit['unused_qs_in_re']:
        a(f"- 🟡 Questions defined in FFQ Master but not referenced by RE: `{', '.join(audit['unused_qs_in_re'])}`")
    else:
        a("- ✅ Every FFQ Master question is referenced by the Rules Engine.")
    if audit['extra_pillar_rules']:
        a(f"- 🟡 Pillar rules with no matching Scoring_Engine pillar: `{', '.join(audit['extra_pillar_rules'])}`")
    a("")

    block("4. Yes/No coercion warnings (CAD cols J, L, N–R)")
    yn_warnings = [w for w in WARNINGS if w.startswith("yes_no")]
    if yn_warnings:
        for w in yn_warnings[:50]:
            a(f"- {w}")
    else:
        a("- ✅ Every Yes/No cell was canonical (`Yes` or `No`). No nulls emitted.")
    a("")

    block("5. Other warnings emitted by converter")
    other_warnings = [w for w in WARNINGS if not w.startswith("yes_no")]
    if other_warnings:
        for w in other_warnings:
            a(f"- {w}")
    else:
        a("- ✅ None.")
    a("")

    block("6. Spot Audit — representative CAD records")
    a("```json")
    sample_attrs = []
    if cad['attributes']:
        sample_attrs.append(cad['attributes'][0])  # ATTR_FIN_RESILIENCE (row 2)
    mid_idx = len(cad['attributes']) // 2
    if mid_idx and mid_idx < len(cad['attributes']):
        sample_attrs.append(cad['attributes'][mid_idx])
    if len(cad['attributes']) >= 3:
        sample_attrs.append(cad['attributes'][-1])
    a(json.dumps(sample_attrs, ensure_ascii=False, indent=2))
    a("```")
    a("")
    a("CAD `attribute_categories` (all 7):")
    a("```json")
    a(json.dumps(cad['attribute_categories'], ensure_ascii=False, indent=2))
    a("```")
    a("")

    block("7. Spot Audit — representative Rules Engine records")

    def sample(section, key):
        items = re_doc.get(section, [])
        if not items:
            return []
        if len(items) <= 2:
            return items
        return [items[0], items[len(items)//2]]

    for section in ["score_bands", "scoring_engine", "pillar_score_rules",
                    "behaviour_attribute_rules", "behaviour_engine_rules",
                    "contradiction_rules", "opportunity_rules", "readiness_rules",
                    "financial_age_rules", "financial_age_bands",
                    "lead_qualification_rules", "archetype_rules",
                    "modular_context_modules", "narrative_assembly_rules"]:
        a(f"### {section} (first + middle row)")
        a("```json")
        a(json.dumps(sample(section, "source"), ensure_ascii=False, indent=2))
        a("```")
        a("")

    block("8. Server-side-only fields (must never leak to client)")
    a("Per mapping spec §B.13 the following Lead_Qualification_Rules fields are internal:")
    a("- `severity_rule`")
    a("- `crm_tag`")
    a("- `why_it_matters`")
    a("- `suggested_internal_action`")
    a("")
    a("These remain present in `rules_engine.json` server-side. The Sprint 3 API layer (forthcoming) MUST strip them before any client serialization. The boot loader will enforce this in a stripper test once the API surface is implemented.")
    a("")

    block("9. Version compatibility matrix (recorded in manifest)")
    a("- `ffq_master@3.0.0` ↔ `rules_engine@3.0.0` ↔ `cad@1.0.0`")
    a("- `rules_engine@3.0.0` requires `cad@1.0.0` and `ffq_master@3.0.0`")
    a("- Boot loader will fail closed on any mismatch.")
    a("")

    block("10. Decision: freeze or remediate?")
    failures = []
    if len(cad['attributes']) != 45: failures.append("CAD attribute count")
    if len(re_doc['scoring_engine']) != 24: failures.append("Scoring_Engine row count")
    if len(re_doc['pillar_score_rules']) != 6: failures.append("Pillar_Score_Rules count")
    if audit['orphan_attrs_in_re']: failures.append("orphan ATTR_* in RE")
    if audit['orphan_qs_in_re']: failures.append("orphan Q* in RE")
    if audit['missing_pillar_rules']: failures.append("missing pillar rules")
    if failures:
        a(f"❌ **REMEDIATE** — failures: {', '.join(failures)}")
    else:
        a("✅ **READY TO FREEZE** — all boot invariants pass, all expected row counts match, no orphan references. Awaiting user/ChatGPT explicit `FREEZE` before Sprint 3 implementation work begins.")
    a("")

    AUDIT_OUT.write_text("\n".join(lines), encoding="utf-8")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    # 0. Pre-flight
    for p in (CAD_SRC, RE_SRC, MANIFEST_PATH, FFQ_MASTER_PATH):
        if not p.exists():
            print(f"FATAL: missing required file {p}", file=sys.stderr)
            return 2

    # 1. Hash sources
    cad_src_sha = sha256_of(CAD_SRC)
    re_src_sha = sha256_of(RE_SRC)
    ffq_master_sha = sha256_of(FFQ_MASTER_PATH)

    # 2. Convert
    cad = convert_cad(cad_src_sha)
    re_doc = convert_rules_engine(re_src_sha)

    # 3. Write JSONs first so we can hash the canonical on-disk bytes
    cad_json_sha = write_pretty_json(CAD_OUT, cad)
    re_json_sha = write_pretty_json(RE_OUT, re_doc)

    # 4. Cross-reference audit (uses ffq_master.json on disk)
    with FFQ_MASTER_PATH.open("r", encoding="utf-8") as fp:
        ffq_master = json.load(fp)
    audit = audit_cross_refs(cad, re_doc, ffq_master)

    # 5. Update manifest with hashes + compatibility matrix
    manifest = update_manifest(cad_json_sha, cad_src_sha, re_json_sha, re_src_sha, audit)
    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    # 6. Write audit markdown
    write_audit_md(cad, re_doc, audit,
                   cad_json_sha, cad_src_sha,
                   re_json_sha, re_src_sha,
                   ffq_master_sha)

    # 7. Console summary
    print("=" * 78)
    print("Sprint 3 conversion complete")
    print("=" * 78)
    print(f"  cad.json sha256:          {cad_json_sha}")
    print(f"  cad source sha256:        {cad_src_sha}")
    print(f"  rules_engine.json sha256: {re_json_sha}")
    print(f"  rules_engine src sha256:  {re_src_sha}")
    print(f"  ffq_master.json sha256:   {ffq_master_sha}")
    print()
    print(f"  CAD attributes: {len(cad['attributes'])} (expected 45)")
    print(f"  RE scoring_engine: {len(re_doc['scoring_engine'])} (expected 24)")
    print(f"  RE behaviour_engine_rules: {len(re_doc['behaviour_engine_rules'])} (expected 106)")
    print(f"  RE contradiction_rules: {len(re_doc['contradiction_rules'])} (expected 98)")
    print(f"  RE opportunity_rules: {len(re_doc['opportunity_rules'])} (expected 51)")
    print(f"  RE lead_qualification_rules: {len(re_doc['lead_qualification_rules'])} (expected 90)")
    print()
    print(f"  ORPHAN ATTRs in RE (fail closed): {len(audit['orphan_attrs_in_re'])}")
    if audit['orphan_attrs_in_re']:
        print(f"    → {audit['orphan_attrs_in_re']}")
    print(f"  ORPHAN Qs in RE (fail closed):    {len(audit['orphan_qs_in_re'])}")
    if audit['orphan_qs_in_re']:
        print(f"    → {audit['orphan_qs_in_re']}")
    print(f"  Orphan ATTRs in CAD (warn only):   {len(audit['orphan_attrs_in_cad'])}")
    print(f"  Missing pillar rules (fail):       {len(audit['missing_pillar_rules'])}")
    print(f"  Audit markdown: {AUDIT_OUT}")
    print()
    print(f"  Yes/No coercion warnings: {len([w for w in WARNINGS if w.startswith('yes_no')])}")
    print(f"  Other warnings:           {len([w for w in WARNINGS if not w.startswith('yes_no')])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
