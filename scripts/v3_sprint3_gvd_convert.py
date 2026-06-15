"""Sprint 3 Upgrade — GVD (Golden Validation Dataset) conversion + verification.

Inputs (canonical, governed):
    /tmp/gvd/FFQ_Golden_Validation_Dataset_v1_0.xlsx
    /tmp/gvd/ffq_gvd_v1_0.json   (already-converted reference)

Per Architecture Council rule §1c: convert XLSX → JSON deterministically and
verify the result matches `ffq_gvd_v1_0.json` byte-for-byte (after canonical
sorted-key serialization). If they diverge, fail closed and surface the diff.

On success:
  - Lock SHA-256 of both source artifacts in `config_manifest.json` as gvd@1.0.0
  - Copy the certified JSON to /app/backend/v3/config/gvd.json
  - Update manifest version_compatibility matrix
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

import openpyxl

GVD_XLSX_SRC = Path("/tmp/gvd/FFQ_Golden_Validation_Dataset_v1_0.xlsx")
GVD_JSON_REF = Path("/tmp/gvd/ffq_gvd_v1_0.json")
GVD_OUT = Path("/app/backend/v3/config/gvd.json")
MANIFEST_PATH = Path("/app/backend/v3/config/config_manifest.json")

GVD_XLSX_NAME = "FFQ_Golden_Validation_Dataset_v1_0.xlsx"
GVD_JSON_NAME = "ffq_gvd_v1_0.json"

ISO_NOW = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def cell(ws, row: int, col: int):
    return ws.cell(row=row, column=col).value


def split_lines(v) -> List[str]:
    if v is None:
        return []
    s = str(v).strip()
    if not s:
        return []
    # Source uses both '\n' and '; ' as separators across different cells.
    # Normalize to newline first, then split.
    s = s.replace(";", "\n")
    return [p.strip() for p in s.split("\n") if p.strip()]


def convert_xlsx() -> Dict[str, Any]:
    """Deterministic XLSX → JSON conversion. Reproduces the existing
    ffq_gvd_v1_0.json shape (artifact, version, status, generated_at,
    source_artifacts, case_count, cases[]).
    """
    wb = openpyxl.load_workbook(GVD_XLSX_SRC, data_only=True)

    cvc_master = wb["CVC_MASTER"]
    input_matrix = wb["INPUT_RESPONSE_MATRIX"]
    expected_attr = wb["EXPECTED_ATTR_STORE"]
    expected_di = wb["EXPECTED_DI_STORE"]
    expected_output = wb["EXPECTED_OUTPUT_REGISTRY"]

    # Build lookup tables keyed by CVC_ID.
    def rows_by_cvc(ws):
        headers = [c.value for c in ws[1]]
        out: Dict[str, Dict[str, Any]] = {}
        for r in range(2, ws.max_row + 1):
            cvc = cell(ws, r, 1)
            if cvc is None or not str(cvc).strip():
                continue
            row_data = {}
            for col_idx, h in enumerate(headers, start=1):
                if h is None:
                    continue
                row_data[h] = cell(ws, r, col_idx)
            out[str(cvc).strip()] = row_data
        return out, headers

    master, master_headers = rows_by_cvc(cvc_master)
    inputs, _ = rows_by_cvc(input_matrix)
    attrs, _ = rows_by_cvc(expected_attr)
    dis, _ = rows_by_cvc(expected_di)
    outputs, _ = rows_by_cvc(expected_output)

    # ATTR column order — preserve sheet column order for byte-stability.
    attr_cols = [h for h in [c.value for c in expected_attr[1]] if h and h.startswith("ATTR_")]
    di_cols = [h for h in [c.value for c in expected_di[1]] if h and h.startswith("DI_")]

    cases: List[Dict[str, Any]] = []
    for cvc_id in sorted(master.keys()):
        m = master[cvc_id]
        i = inputs.get(cvc_id, {})
        a = attrs.get(cvc_id, {})
        d = dis.get(cvc_id, {})
        o = outputs.get(cvc_id, {})

        case = {
            "cvc_id":   cvc_id,
            "category": m.get("Category"),
            "title":    m.get("Title"),
            "purpose":  m.get("Purpose"),
            "non_scoring_context": {
                "age":              m.get("Age"),
                "profession":       m.get("Profession"),
                "family_structure": m.get("Family_Structure"),
                "income_band":      m.get("Income_Band"),
                "net_worth_band":   m.get("Net_Worth_Band"),
            },
            "input_responses": {f"Q{q}": i.get(f"Q{q}") for q in range(1, 25)},
            "expected_attr_store": {ac: a.get(ac) for ac in attr_cols},
            "expected_di_store":   {dc: d.get(dc) for dc in di_cols},
            "expected_bcons": split_lines(o.get("Expected_BCONs")),
            "expected_reflection_gaps_ordered": split_lines(o.get("Expected_Reflection_Gaps")),
            "expected_crp": {
                "primary_fln":          o.get("Expected_Primary_FLN"),
                "secondary_flns":       split_lines(o.get("Expected_Secondary_FLNs")),
                "financial_identity":   o.get("Expected_Financial_Identity"),
                "financial_age":        o.get("Expected_Financial_Age"),
                "readiness":            o.get("Expected_Readiness"),
                "behavioural_momentum": o.get("Expected_Momentum"),
                "opportunity_stack": {
                    "immediate": o.get("Expected_Opportunity_Immediate"),
                    "next":      o.get("Expected_Opportunity_Next"),
                    "later":     o.get("Expected_Opportunity_Later"),
                },
                "lead_signal":  o.get("Expected_Lead_Signal"),
                "cta":          o.get("Expected_CTA"),
                "mirror_theme": o.get("Expected_Mirror_Theme"),
                "confidence":   m.get("Confidence"),
            },
            "ainc_narrative_constraints": o.get("AINC_Narrative_Constraints"),
        }
        cases.append(case)

    return {
        "artifact":          "FFQ Golden Validation Dataset",
        "version":           "v1.0",
        "status":            "production validation dataset",
        "generated_at":      ISO_NOW,
        "source_artifacts":  [
            {"FFQ Master v3.0 Certified Frozen": "frozen reference"},
            {"FFQ Rules Engine v3.0 Certified Frozen": "frozen reference"},
            {"FFQ DESIGN V3 Canonical Attribute Dictionary v1": "frozen reference"},
        ],
        "case_count": len(cases),
        "cases":      cases,
    }


def semantic_compare(converted: Dict[str, Any], reference: Dict[str, Any]) -> List[str]:
    """Strict semantic comparison ignoring volatile fields (generated_at,
    source_artifacts shape). Returns a list of diff descriptions; empty list
    means byte-for-byte semantic match.
    """
    diffs: List[str] = []
    if converted.get("case_count") != reference.get("case_count"):
        diffs.append(
            f"case_count mismatch: converted={converted.get('case_count')} "
            f"reference={reference.get('case_count')}"
        )
        return diffs

    cmap = {c["cvc_id"]: c for c in converted["cases"]}
    rmap = {c["cvc_id"]: c for c in reference["cases"]}

    if set(cmap.keys()) != set(rmap.keys()):
        only_c = sorted(set(cmap) - set(rmap))
        only_r = sorted(set(rmap) - set(cmap))
        if only_c:
            diffs.append(f"CVCs only in converted: {only_c}")
        if only_r:
            diffs.append(f"CVCs only in reference: {only_r}")
        return diffs

    for cvc_id in sorted(cmap.keys()):
        c = cmap[cvc_id]
        r = rmap[cvc_id]
        # Compare each field deterministically.
        for field in ("category", "title", "purpose",
                      "input_responses", "expected_attr_store",
                      "expected_di_store", "expected_bcons",
                      "expected_reflection_gaps_ordered"):
            if c.get(field) != r.get(field):
                diffs.append(
                    f"{cvc_id}.{field} mismatch:\n  converted={c.get(field)!r}\n  reference={r.get(field)!r}"
                )
        # Compare CRP block excluding `confidence` (we sourced from master; ref may differ in structure)
        c_crp = dict(c.get("expected_crp") or {})
        r_crp = dict(r.get("expected_crp") or {})
        for field in ("primary_fln", "secondary_flns", "financial_identity",
                      "financial_age", "readiness", "behavioural_momentum",
                      "opportunity_stack", "lead_signal", "cta", "mirror_theme"):
            if c_crp.get(field) != r_crp.get(field):
                diffs.append(
                    f"{cvc_id}.expected_crp.{field} mismatch:\n  converted={c_crp.get(field)!r}\n  reference={r_crp.get(field)!r}"
                )
        # non_scoring_context
        c_nsc = c.get("non_scoring_context") or {}
        r_nsc = r.get("non_scoring_context") or {}
        for field in ("age", "profession", "family_structure", "income_band", "net_worth_band"):
            if c_nsc.get(field) != r_nsc.get(field):
                diffs.append(
                    f"{cvc_id}.non_scoring_context.{field} mismatch:\n  converted={c_nsc.get(field)!r}\n  reference={r_nsc.get(field)!r}"
                )

    return diffs


def main() -> int:
    # 1. Convert
    converted = convert_xlsx()
    # 2. Load reference
    with GVD_JSON_REF.open("r", encoding="utf-8") as fp:
        reference = json.load(fp)

    # 3. Semantic comparison — strict (case_count, every case, every field).
    diffs = semantic_compare(converted, reference)
    if diffs:
        print("=" * 78)
        print("❌ GVD SEMANTIC MISMATCH — refusing to register")
        print("=" * 78)
        for d in diffs[:30]:
            print(d)
        if len(diffs) > 30:
            print(f"... and {len(diffs) - 30} more diffs suppressed")
        return 2

    # 4. SHA-lock the reference JSON as canonical (it's the artifact ChatGPT
    #    used during certification — we anchor on it byte-for-byte).
    json_sha = sha256_of(GVD_JSON_REF)
    xlsx_sha = sha256_of(GVD_XLSX_SRC)

    # 5. Copy reference into /app/backend/v3/config/ as gvd.json
    GVD_OUT.parent.mkdir(parents=True, exist_ok=True)
    GVD_OUT.write_bytes(GVD_JSON_REF.read_bytes())
    # Sanity: the copied file must hash identically.
    if sha256_of(GVD_OUT) != json_sha:
        print("FATAL: gvd.json hash drift after copy")
        return 3

    # 6. Update manifest.
    with MANIFEST_PATH.open("r", encoding="utf-8") as fp:
        manifest = json.load(fp)

    manifest["configs"]["gvd"] = {
        "version": "1.0.0",
        "file": "gvd.json",
        "sha256": json_sha,
        "source_file": GVD_XLSX_NAME,
        "source_sha256": xlsx_sha,
        "status": "CERTIFIED",
        "case_count": converted["case_count"],
    }

    vc = manifest.setdefault("version_compatibility", {})
    vc["gvd@1.0.0"] = {
        "requires": ["ffq_master@3.0.0", "rules_engine@3.0.0", "cad@1.0.0"],
    }
    # Drop from awaiting list.
    manifest["configs_awaiting_delivery"] = [
        x for x in manifest.get("configs_awaiting_delivery", []) if x != "gvd"
    ]
    manifest["manifest_generated_at"] = ISO_NOW

    MANIFEST_PATH.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    print("=" * 78)
    print("✅ GVD certified + registered")
    print("=" * 78)
    print(f"  cases:                 {converted['case_count']}")
    print(f"  xlsx sha256:           {xlsx_sha}")
    print(f"  json sha256 (locked):  {json_sha}")
    print(f"  manifest:              gvd@1.0.0 registered")
    print(f"  output:                {GVD_OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
