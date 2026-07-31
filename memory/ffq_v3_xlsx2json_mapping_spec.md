# FFQ Master v3.0 — XLSX → JSON Column Mapping Spec (FOR REVIEW)

**Status:** 🟡 AWAITING APPROVAL — no JSON has been generated. This spec must be approved (by you + ChatGPT) before the one-time governed conversion is executed.
**Source file:** `FFQ_Master_v3_0_Certified_Frozen.xlsx` (SHA-256 to be computed post-approval)
**Inspection method:** `openpyxl`, deterministic, no AI parsing. Inventory at `/tmp/ffq_inventory.txt`.
**Target:** `/app/backend/v3/config/ffq_master.json` (consumed by Sprint 2 Question Engine + Sprint 3 Rules Engine input)

---

## 1. Source file structure (confirmed by inspection)

- **6 sheets total.** Only `FFQ Master` is used for `ffq_master.json`. The other 5 sheets (`Migration_Log_v3_0`, `FFQ_MASTER_CERTIFICATION`, `CHANGE_LOG`, `FREEZE_CERTIFICATE`, `DI_REGISTRY_REFERENCE`) are governance metadata, not runtime.
- **Sheet `FFQ Master`:** 104 rows × 55 columns.
  - Row 1 = decorative (mostly empty).
  - Row 2 = **real header row.**
  - Rows 3+ = data. Exactly **24 question rows** (Q1–Q24, identified by `Question ID` starting with `Q`). Non-question rows are spacers/visual separators and must be skipped.
- The Certified Frozen file already includes the canonical ATTR-migration columns (AX–BC). The separate `CANONICAL_ATTR_MIGRATED.xlsx` is a subset variant (51 cols vs 55) and is **NOT** the conversion source. Certified Frozen is authoritative.

---

## 2. 55-column header inventory (verbatim from row 2)

```
A  : (blank — sometimes holds row index)
B  : (blank — sometimes holds a question-framing string for the pillar)
C  : "Pillar " (trailing space — preserved as-is from file)
D  : "Question ID"
E  : "Question No"
F  : "Question"
G  : "Human Purpose"
H  : "Explanation"
I  : "Sub Segment"
J  : "Construct"
K  : "Weight Classification"
L  : "N/A Logic"
M  : "Score 7"
N  : "Score 6"
O  : "Score 5"
P  : "Score 4"
Q  : "Score 3"
R  : "Score 2"
S  : "Score 1"
T  : "High Score Coach"
U  : "Medium Score Coach"
V  : "Low Score Coach"
W  : "Follow Up 1 Trigger"
X  : "Follow Up 1 Type"
Y  : "Follow-Up 1 Question"
Z  : "Follow-Up 1 Options"
AA : "Follow-Up 1 Category"
AB : "Follow-Up 2 Trigger"
AC : "Follow Up 2 Type"
AD : "Follow-Up 2 Question"
AE : "Follow-Up 2 Options"
AF : "Follow-Up 2 Category"
AG : "Follow-Up Interpretation"
AH : "Strong Advisory Signals"
AI : "Secondary Tags"
AJ : "Behavioural Attributes"
AK : "Canonical Attribute IDs (ATTR_*)"
AL : "Behaviour Engine Mapping"
AM : "Contradiction Opportunities"
AN : "Opportunity Engine Mapping"
AO : "Readiness Engine Contribution"
AP : "Financial Age Contribution"
AQ : "Lead Signals"
AR : "Edge Cases"
AS : "Principles Applied"
AT : "Confidence Source Required"
AU : "Developer Notes"
AV : "Sample Narrative"
AW : "PFA Extension"
AX : "Primary_ATTR_ID"
AY : "Secondary_ATTR_IDs"
AZ : "Primary_DI_ID"
BA : "PFA_Classification"
BB : "Mapping_Status"
BC : "Certification_Notes"
```

---

## 3. Observed value-set ground truth (from 24 data rows)

| Column | Observed values (counts) |
|---|---|
| Question ID | `Q1` … `Q24` (24 unique) |
| Pillar | **Only first row of each pillar carries the label** (6 named values); subsequent rows have `None` due to Excel merged-cell display. **Forward-fill required** (Excel semantics: a merged cell value covers all rows within the merge). 6 pillars confirmed: `FINANCIAL RESILIENCE`, `FINANCIAL CONTROL`, `Intentional Wealth Creation`, `FUTURE READINESS`, `Financial Confidence`, `FINANCIAL STEWARDSHIP`. Each appears 4 times after fill. |
| Weight Classification | `Core` (23) · `Supporting` (1) |
| PFA_Classification | `FFQ_PFA_SEED` (24/24 — uniform) |
| Mapping_Status | `CERTIFIED` (24/24) |
| Follow Up 1 Trigger | `Always` (21) · `Score 5 to 7` (3) — *3 rows blank in trigger column according to deeper inspection needed* |
| Follow Up 1 Type | `Single Select` (4) · `Multi Select` (20) |
| N/A Logic | **Free-form prose**, 23 distinct variants. Not an enum. Each question has bespoke applicability text. |

---

## 4. Proposed JSON shape per question

Each of the 24 questions becomes one element in `ffq_master.questions[]`:

```json
{
  "question_id": "Q1",                              // ← from col D (verbatim)
  "question_no": 1,                                 // ← from col E (parsed as int)
  "pillar": "FINANCIAL RESILIENCE",                 // ← from col C (forward-filled, trimmed)
  "sub_segment": "Income Replacement",              // ← from col I (trimmed)
  "construct": "Financial Runway",                  // ← from col J (trimmed)

  "question_text": "<col F verbatim>",              // ← from col F (string, preserved exactly)
  "human_purpose": "<col G verbatim>",              // ← from col G
  "explanation": "<col H verbatim>",                // ← from col H

  "weight_classification": "Core",                  // ← from col K (string, no enum forced)
  "na_logic_text": "<col L verbatim>",              // ← from col L (prose, not an enum)

  "response_options": [                             // ← built from cols M-S in REVERSE order so option 1 is the lowest score
    { "score": 1, "label": "<col S verbatim>" },    // (Score 1 = lowest behavioural maturity)
    { "score": 2, "label": "<col R verbatim>" },
    { "score": 3, "label": "<col Q verbatim>" },
    { "score": 4, "label": "<col P verbatim>" },
    { "score": 5, "label": "<col O verbatim>" },
    { "score": 6, "label": "<col N verbatim>" },
    { "score": 7, "label": "<col M verbatim>" }     // (Score 7 = highest behavioural maturity)
  ],

  "coach": {                                        // ← cols T, U, V
    "high":   "<col T verbatim>",
    "medium": "<col U verbatim>",
    "low":    "<col V verbatim>"
  },

  "follow_ups": [                                   // ← always length 2 (one entry per follow-up slot)
    {                                               //   if a slot is empty in source → entry value is null per its field
      "slot": 1,
      "trigger": "<col W verbatim or null>",        // ← "Always" | "Score 5 to 7" | null
      "type":    "<col X verbatim or null>",        // ← "Single Select" | "Multi Select" | null
      "question_text": "<col Y verbatim or null>",
      "options_raw":   "<col Z verbatim or null>",  // ← preserved as numbered prose; parsing deferred to Sprint 2 if needed
      "category":      "<col AA verbatim or null>"
    },
    {
      "slot": 2,
      "trigger": "<col AB or null>",
      "type":    "<col AC or null>",
      "question_text": "<col AD or null>",
      "options_raw":   "<col AE or null>",
      "category":      "<col AF or null>"
    }
  ],
  "follow_up_interpretation": "<col AG verbatim or null>",

  "advisory_signals_text": "<col AH verbatim>",     // ← prose, not parsed
  "secondary_tags_text":   "<col AI verbatim>",     // ← prose, multi-line

  "behavioural_attributes_text": "<col AJ verbatim>",     // ← human-readable list (multi-line)
  "behaviour_engine_mapping_text": "<col AL verbatim>",   // ← human-readable list (multi-line)
  "contradiction_opportunities_text": "<col AM verbatim>",
  "opportunity_engine_mapping_text": "<col AN verbatim>",
  "readiness_engine_contribution_text": "<col AO verbatim>",
  "financial_age_contribution_text": "<col AP verbatim>",
  "lead_signals_text": "<col AQ verbatim>",

  "edge_cases_text": "<col AR verbatim>",
  "principles_applied_text": "<col AS verbatim>",
  "confidence_source_required": "<col AT verbatim>",  // ← typically "Not Applicable" or specific source
  "developer_notes": "<col AU verbatim>",
  "sample_narrative": "<col AV verbatim>",
  "pfa_extension_text": "<col AW verbatim>",

  // ── Canonical ATTR migration (cols AK + AX-BC) ──
  "canonical_attribute_ids": ["ATTR_FIN_RESILIENCE", "..."],  // ← from col AK split on newline; whitespace trimmed; empties removed
  "primary_attr_id":         "ATTR_FIN_RESILIENCE",            // ← from col AX (verbatim, trimmed)
  "secondary_attr_ids":      ["ATTR_LIQUIDITY_PLANNING", "..."], // ← from col AY split on newline; trimmed; empties removed
  "primary_di_id":           "DI_010",                          // ← from col AZ
  "pfa_classification":      "FFQ_PFA_SEED",                    // ← from col BA (current data is uniform; passed verbatim)

  "mapping_status":     "CERTIFIED",                            // ← from col BB
  "certification_notes":"<col BC verbatim>"
}
```

### Top-level wrapper

```json
{
  "schema_version": "1.0.0",
  "ffq_master_version": "3.0.0",
  "source_file":   "FFQ_Master_v3_0_Certified_Frozen.xlsx",
  "source_sha256": "<computed at generation time>",
  "generated_at":  "<ISO-8601 UTC>",
  "generator":     "emergent.ffq.xlsx2json.v1",
  "frozen_principles_acknowledged": [
    "DCP-042 (manifest-led, version-locked, validation-gated, fail-closed)",
    "DCP-046 (no silent fallback)",
    "Constitution v2 §11 (Build First, but STOP on ambiguity)"
  ],
  "questions": [ /* 24 entries — see schema above */ ],
  "pillars": [
    { "id": "FINANCIAL_RESILIENCE",     "display": "FINANCIAL RESILIENCE",     "question_count": 4, "question_ids": ["Q1","Q2","Q3","Q4"] },
    { "id": "FINANCIAL_CONTROL",        "display": "FINANCIAL CONTROL",        "question_count": 4, "question_ids": ["Q5","Q6","Q7","Q8"] },
    { "id": "INTENTIONAL_WEALTH_CREATION","display": "Intentional Wealth Creation","question_count": 4, "question_ids": ["Q9","Q10","Q11","Q12"] },
    { "id": "FUTURE_READINESS",         "display": "FUTURE READINESS",         "question_count": 4, "question_ids": ["Q13","Q14","Q15","Q16"] },
    { "id": "FINANCIAL_CONFIDENCE",     "display": "Financial Confidence",     "question_count": 4, "question_ids": ["Q17","Q18","Q19","Q20"] },
    { "id": "FINANCIAL_STEWARDSHIP",    "display": "FINANCIAL STEWARDSHIP",    "question_count": 4, "question_ids": ["Q21","Q22","Q23","Q24"] }
  ]
}
```

> **Pillar IDs are derived deterministically** as `pillar.upper().strip().replace(" ", "_")`. The display value is preserved verbatim from the xlsx. If you want different pillar IDs (e.g. shorter codes from Rules Engine's `Pillar Definitions` sheet), say so — I'll re-map.

---

## 5. Explicit conversion rules

| Rule | Behaviour |
|---|---|
| **R1.** Whitespace trimming | All string values: leading/trailing whitespace stripped. Internal whitespace preserved. |
| **R2.** Empty strings → null | Cells that are `""` or whitespace-only become JSON `null`. |
| **R3.** Newline-delimited lists | Columns AK + AY contain newline-separated `ATTR_*` IDs. Split on `\n`, trim each, drop empties, emit `[]` if none. |
| **R4.** Numeric coercion | Only `Question No` (col E) is coerced to int. All other "numeric-looking" cells stay as strings (per fail-closed: no silent type promotion). |
| **R5.** Pillar forward-fill | When col C is empty on a question row, inherit the **most recent non-empty value from a prior row in the same sheet**. (This is the standard Excel merged-cell pattern; the inspection confirms exactly 6 non-empty values across the 24 question rows.) |
| **R6.** Question ID gate | A row is treated as a "question row" if and only if `Question ID` matches `^Q\d+$`. All other rows skipped. |
| **R7.** Verbatim prose preservation | Coach copy, narratives, N/A logic, edge cases, principles, signals — preserved character-for-character including line breaks. Mojibake / smart-quote cleanup explicitly NOT done in this conversion. |
| **R8.** No inferred fields | If a column is empty in source → field is `null` in JSON. No defaulting. No "if missing then assume X." |
| **R9.** No enum coercion | `weight_classification`, `pfa_classification`, `mapping_status`, follow-up `trigger` and `type` — emitted as their literal source strings. No mapping to constants. |
| **R10.** Source verification | Pre-conversion: compute and record SHA-256 of source xlsx. Post-conversion: produce a "row count audit" log proving 24 question rows in → 24 elements out. |

---

## 6. What this spec EXPLICITLY does not do

- ❌ **Does not normalize or rescore.** Per DCP F3: score values stay as-is verbatim.
- ❌ **Does not map question text into ATTR contributions.** The `Behavioural Attributes` / `Behaviour Engine Mapping` / `Contradiction Opportunities` columns are prose and are preserved as prose. The deterministic mapping lives in Rules Engine (Sprint 3) + DIMM (Sprint 4), not here.
- ❌ **Does not parse Follow-Up Options strings into structured option arrays.** They stay as `options_raw` string. If Sprint 2 needs structured follow-up options, a separate parser spec gets approved first.
- ❌ **Does not generate `rules_engine.json`, `cad.json`, `dimm.json`, `ainc.json`, or `gvd.json`.** Each will require its own approved mapping spec when those sprints land.
- ❌ **Does not assume canonical pillar IDs from Rules Engine.** Uses the FFQ Master sheet's own pillar values, forward-filled.

---

## 7. After this spec is approved

1. I generate `/app/backend/v3/config/ffq_master.json` per the rules above.
2. I compute `sha256sum ffq_master.json` and `sha256sum FFQ_Master_v3_0_Certified_Frozen.xlsx`.
3. I generate `/app/backend/v3/config/config_manifest.json` with the locked versions + checksums:
   ```json
   {
     "schema_version": "1.0.0",
     "constitution_version": "2.0",
     "dcp_register": ["DCP-035","DCP-036",...,"DCP-046"],
     "configs": {
       "ffq_master":  { "version": "3.0.0", "file": "ffq_master.json",  "sha256": "<...>" }
     }
   }
   ```
4. I submit both files (paths + SHA-256s + row-audit log) back here **for review before Sprint 2 consumes them.**
5. On your green-light, Sprint 2 begins.

---

## ❓ Specific items to confirm before approval

1. **Pillar IDs** — Use auto-derived `FINANCIAL_RESILIENCE` style, OR wait for Rules Engine `Pillar Definitions` sheet to provide canonical IDs?
2. **`pfa_classification` value** — All 24 rows currently say `FFQ_PFA_SEED`. My earlier proposed enum (NONE / FOUNDATION / etc.) is **NOT what's in the file**. Confirm we pass `FFQ_PFA_SEED` verbatim?
3. **N/A Logic** — Source is bespoke prose per question, not a flag. Sprint 1's `is_na` boolean stays as the runtime state; the prose just informs UI copy. Confirm OK?
4. **Follow-up options parsing** — Defer to Sprint 2 as `options_raw` string for now, parsed when Sprint 2 needs them? Or generate parsed structure here?
5. **The trailing space on "Pillar "** — I'm trimming it on output (key becomes `pillar`). Confirm.
6. **Sheets ignored** — `Migration_Log_v3_0`, `FFQ_MASTER_CERTIFICATION`, `CHANGE_LOG`, `FREEZE_CERTIFICATE`, `DI_REGISTRY_REFERENCE` are not converted. Confirm.

---

## 🚦 Status

**🟡 AWAITING APPROVAL.** No JSON written. Sprint 2 still parked. Once you (with ChatGPT's review) confirm the 6 questions above + the overall spec, I run the one-time governed conversion and submit `ffq_master.json` + `config_manifest.json` for a final review before Sprint 2 consumes them.
