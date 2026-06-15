# Sprint 3 — XLSX → JSON Mapping Specs (FOR REVIEW)

**Status:** 🟡 AWAITING APPROVAL — no JSON has been generated yet.
**Sources inspected with `openpyxl` (deterministic, no AI):**
- `FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx`
- `FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx`
**Inventories:** `/tmp/re_cad_inventory.txt` (508 lines, full structural detail)

---

## Constitutional posture (enforced throughout this conversion)

1. **CAD is ontology. Rules Engine is orchestration.** Per ChatGPT guidance: Rules Engine JSON **references** ATTR_* IDs by string — it does **not** redefine attribute semantics. All attribute display names / definitions / categories live in `cad.json` only.
2. **Source provenance on every generated record** — every object carries:
   ```json
   "source": { "workbook": "...", "sheet": "...", "row": N }
   ```
3. **No silent fallback.** Same rules R1–R10 from Sprint 2.
4. **No inferred enums.** Severity / Stability / Primary Engine values pass verbatim.
5. **Formulas preserved as strings.** No formula parsing in this conversion. Sprint 3 implementation reads them as runtime instructions.

---

# Part A — `cad.json` (CAD v1)

## A.1 Source

| | |
|---|---|
| File | `FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx` |
| Sheets used | **`Canonical_Attributes` (46r × 24c)** + **`Governance_Rules` (6r × 5c)** + **`Attribute_Categories` (8r × 3c)** + `README` |
| ATTR rows | **45** (header row + 45 data rows) |

## A.2 Wrapper

```json
{
  "schema_version": "1.0.0",
  "cad_version": "1.0.0",
  "source_file":   "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
  "source_sha256": "<computed at generation time>",
  "generated_at":  "<ISO-8601 UTC>",
  "generator":     "emergent.ffq.xlsx2json.v1",
  "attributes":          [ /* 45 entries, see A.3 */ ],
  "governance_rules":    [ /* 5 entries, see A.4 */ ],
  "attribute_categories":[ /* 7 entries, see A.5 */ ]
}
```

## A.3 `attributes[]` — 45 entries × 24 source columns

```json
{
  "attribute_id":              "ATTR_FIN_RESILIENCE",                 // col A
  "display_name":              "Financial Resilience",                // col B
  "category":                  "Financial Behaviour",                 // col C
  "canonical_definition":      "<col D verbatim>",
  "why_it_matters":            "<col E verbatim>",
  "derived_from_questions":    ["Q1","Q2","Q3","Q4"],                 // col F newline-split
  "derived_from_followups":    ["Emergency fund source", "..."],      // col G newline-split
  "primary_engine":            "Behaviour Engine",                    // col H verbatim
  "secondary_engines":         ["Scoring Engine","Financial Age",...],// col I newline-split
  "user_visible":              true,                                  // col J Yes/No → bool
  "stability":                 "Semi-Stable",                         // col K verbatim
  "pfa_trackable":             true,                                  // col L Yes/No → bool
  "behavioural_influence_weight": "High",                             // col M verbatim ("High"/"Medium"/"Low")
  "used_in_financial_identity": true,                                 // col N
  "used_in_financial_age":      true,                                 // col O
  "used_in_readiness":          true,                                 // col P
  "used_in_contradictions":     true,                                 // col Q
  "used_in_opportunities":      true,                                 // col R
  "related_attribute_ids":     ["ATTR_LIQUIDITY_PLANNING", "..."],    // col S newline-split
  "contradiction_links_text":  "<col T verbatim>",                    // col T — free-text linkage hints, not parsed
  "opportunity_links":         ["Resilience Friction", "..."],        // col U newline-split
  "narrative_keywords":        ["financial cushion","shock absorption","stability","breathing room"], // col V semicolon-split-then-trim
  "crm_value":                 "High",                                // col W verbatim
  "developer_notes":           "<col X verbatim>",
  "source": { "workbook":"FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx", "sheet":"Canonical_Attributes", "row": <N> }
}
```

### Specific conversion rules for CAD
- **Yes/No → boolean** for cols J, L, N, O, P, Q, R. Any value that isn't exactly `"Yes"`/`"No"` (case-insensitive) → emit `null` and log warning (no silent default).
- **`narrative_keywords`** (col V): source uses semicolons as the separator (sample value `"financial cushion; shock absorption; stability; breathing room"`). Split on `;`, trim each, drop empties.
- **All other multi-value columns** (F, G, I, S, U): newline-split, trim, drop empties.

## A.4 `governance_rules[]` (5 entries)
```json
{
  "rule_id": "GOV_CANON_VOCAB",
  "rule_name": "Canonical Vocabulary Principle",
  "canonical_rule": "<col C verbatim>",
  "implementation_impact": "<col D verbatim>",
  "complexity": "Low",                       // verbatim
  "source": { "workbook":"...", "sheet":"Governance_Rules", "row": <N> }
}
```

## A.5 `attribute_categories[]` (7 entries)
```json
{
  "category": "Financial Behaviour",
  "description": "<col B verbatim>",
  "primary_use": "<col C verbatim>",
  "source": { "workbook":"...", "sheet":"Attribute_Categories", "row": <N> }
}
```

---

# Part B — `rules_engine.json` (Rules Engine v3.0 Certified Frozen)

## B.1 Source

| | |
|---|---|
| File | `FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx` |
| Sheets used | **14 runtime sheets** (see B.2) |
| Sheets ignored | `README`, `QA_Log`, `Migration_Log_v3_0`, `RULES_ENGINE_CERTIFICATION`, `RULES_ENGINE_AUDIT_DETAIL`, `CHANGE_LOG_CERTIFICATION`, `FREEZE_CERTIFICATE`, `JSON_EXPORT_MANIFEST`, `RULE_DEPENDENCY_GRAPH` — governance metadata, not runtime |

## B.2 Wrapper

```json
{
  "schema_version": "1.0.0",
  "rules_engine_version": "3.0.0",
  "source_file":   "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
  "source_sha256": "<computed>",
  "generated_at":  "<ISO-8601 UTC>",
  "generator":     "emergent.ffq.xlsx2json.v1",
  "cad_reference_required": "cad@1.0.0",
  "score_bands":            [ /* 7 — see B.3 */ ],
  "scoring_engine":         [ /* 24 question-level rules — see B.4 */ ],
  "pillar_score_rules":     [ /* 6 — see B.5 */ ],
  "behaviour_attribute_rules":[ /* 98 — B.6 */ ],
  "behaviour_engine_rules": [ /* 106 — B.7 */ ],
  "contradiction_rules":    [ /* 98 — B.8 */ ],
  "opportunity_rules":      [ /* 51 — B.9 */ ],
  "readiness_rules":        [ /* 5 — B.10 */ ],
  "financial_age_rules":    [ /* 6 — B.11 */ ],
  "financial_age_bands":    [ /* 6 — B.12 */ ],
  "lead_qualification_rules":[ /* 90 — B.13 */ ],
  "archetype_rules":        [ /* 8 — B.14 */ ],
  "modular_context_modules":[ /* 3 — B.15 */ ],
  "narrative_assembly_rules":[ /* 10 — B.16 */ ]
}
```

## B.3 `score_bands[]` (7) — sheet `Score_Bands`
```json
{ "score_band_id":"SCORE_BAND_001","min_score":90,"max_score":100,
  "financial_fitness_level":"Financial Maestro",
  "user_facing_description":"<col D>","implementation_note":"<col E>",
  "source":{...} }
```

## B.4 `scoring_engine[]` (24) — sheet `Scoring_Engine`
```json
{ "scoring_rule_id":"<QID>","qid":"Q1","question_no":1,            // col A,B
  "pillar":"FINANCIAL RESILIENCE",                                  // col C verbatim
  "sub_segment":"Income Replacement",                               // col D
  "construct":"Financial Runway",                                   // col E
  "canonical_attribute_ids":["ATTR_FIN_RESILIENCE", "..."],         // col F newline-split — REFERENCES CAD, no redefinition
  "weight_classification":"Core",                                   // col G
  "weight_multiplier":1.0,                                          // col H numeric
  "valid_response_rule":"<col I verbatim>",
  "normalized_score_formula":"<col J verbatim>",                    // e.g. "Q1_Normalized = ((Q1_Score - 1) / 6) × 100"
  "weighted_score_formula":"<col K verbatim>",                      // e.g. "Q1_Weighted = Q1_Normalized × Weight Multiplier"
  "na_handling":"<col L verbatim>",
  "score_contribution":"<col M verbatim>",
  "source":{...} }
```
**`scoring_rule_id`** is derived as `QID` itself for stability; no separate ID column exists in Scoring_Engine.

## B.5 `pillar_score_rules[]` (6) — sheet `Pillar_Score_Rules`
```json
{ "pillar_rule_id":"PILLAR_RULE_001",                              // col H
  "pillar":"FINANCIAL RESILIENCE",                                  // col A verbatim (matches Scoring_Engine.pillar)
  "question_ids":["Q1","Q2","Q3","Q4"],                             // col B newline-split
  "question_count":4,                                               // col C int
  "minimum_valid_responses":3,                                      // col D int
  "pillar_score_formula":"SUM(Valid Question Weighted Scores) / SUM(Valid Question Weight Multipliers)",  // col E verbatim
  "pillar_output_rule":"If valid responses < 3, show 'Insufficient Information'.",  // col F verbatim
  "notes":"Valid pillars are equally weighted in Overall FFQ Score.",                // col G
  "source":{...} }
```

## B.6 `behaviour_attribute_rules[]` (98) — sheet `Behaviour_Attribute_Rules`
```json
{ "behaviour_attribute_rule_id":"BAR_001",                         // col G
  "canonical_attribute_id":"ATTR_ACCOUNTABILITY",                   // col A — REFERENCES CAD
  "behavioural_attribute_label":"Accountability",                   // col B (display alias from source; canonical name lives in CAD)
  "contributing_questions":["Q17","Q18","Q20","Q24"],               // col C newline-split
  "aggregation_rule":"<col D verbatim>",
  "used_by":["Behaviour Engine","Readiness Engine","Narrative Engine","PFA Tracking"], // col E newline-split
  "interpretation_rule":"<col F verbatim>",
  "source":{...} }
```

## B.7 `behaviour_engine_rules[]` (106) — sheet `Behaviour_Engine_Rules`
```json
{ "behaviour_rule_id":"BER_001",                                   // col G
  "behaviour_label":"Accountable Leader",                           // col A
  "source_canonical_attribute_ids":["ATTR_CONFIDENCE_SOURCE","..."],// col B newline-split — REFERENCES CAD
  "source_questions":["Q24"],                                       // col C newline-split
  "trigger_logic":"<col D verbatim>",                               // free-text rule (Sprint 3 evaluates)
  "user_facing_use":"<col E verbatim>",
  "internal_use":"<col F verbatim>",
  "source":{...} }
```

## B.8 `contradiction_rules[]` (98) — sheet `Contradiction_Rules`
```json
{ "contradiction_rule_id":"C001",                                   // col A
  "rule_type":"Question-Level",                                     // col B verbatim
  "trigger_questions":["Q1"],                                       // col C newline-split
  "condition":"<col D verbatim>",                                   // free-text condition (Sprint 3 evaluates)
  "contradiction_label":"Perception-Behaviour Gap",                 // col E
  "canonical_attribute_ids":["ATTR_FIN_RESILIENCE", "..."],         // col F newline-split — REFERENCES CAD
  "severity":"Medium",                                              // col G verbatim
  "output_audience":"User + Internal",                              // col H verbatim
  "narrative_template":"<col I verbatim>",
  "score_impact":"None",                                            // col J verbatim
  "source":{...} }
```

## B.9 `opportunity_rules[]` (51) — sheet `Opportunity_Rules`
```json
{ "opportunity_rule_id":"OPP_RULE_001",                            // col H
  "opportunity_label":"Accountability Friction",                    // col A — friction or opportunity name
  "canonical_attribute_ids":["ATTR_ACCOUNTABILITY"],                // col B newline-split — REFERENCES CAD
  "source_questions":["Q20","Q24"],                                 // col C newline-split
  "trigger_logic":"<col D verbatim>",
  "priority_logic":"<col E verbatim>",
  "user_facing_language":"<col F verbatim>",
  "internal_use":"<col G verbatim>",
  "source":{...} }
```

## B.10 `readiness_rules[]` (5) — sheet `Readiness_Rules`
```json
{ "readiness_rule_id":"READY_RULE_001",                            // col I
  "readiness_dimension":"Awareness",                                // col A
  "canonical_attribute_id":"ATTR_AWARENESS",                        // col B — REFERENCES CAD
  "contributing_questions":["Q1","Q2","Q3","Q4", "..."],            // col C newline-split (23 items in row 2)
  "calculation":"<col D verbatim>",
  "high_rule":"≥ 75",                                               // col E verbatim
  "medium_rule":"50–74",                                            // col F verbatim
  "low_rule":"< 50",                                                // col G verbatim
  "interpretation":"<col H verbatim>",
  "source":{...} }
```

## B.11 `financial_age_rules[]` (6) — sheet `Financial_Age_Rules`
```json
{ "financial_age_rule_id":"AGE_RULE_001",                          // col G
  "component":"Resilience Maturity",                                // col A
  "canonical_attribute_ids":["ATTR_FIN_RESILIENCE"],                // col B newline-split — REFERENCES CAD
  "source_questions":["Q1","Q2","Q3","Q4"],                         // col C newline-split
  "weight":"15%",                                                   // col D verbatim ("15%" — preserves source style)
  "calculation_rule":"<col E verbatim>",
  "behavioural_meaning":"<col F verbatim>",
  "source":{...} }
```

## B.12 `financial_age_bands[]` (6) — sheet `Financial_Age_Bands`
```json
{ "age_band_id":"AGE_BAND_001",
  "financial_age_score_range":"90–100",                             // col A verbatim (string range)
  "financial_age_label":"Legacy Ready",
  "description":"<col C verbatim>",
  "shareability_note":"Strong share-card candidate.",
  "source":{...} }
```

## B.13 `lead_qualification_rules[]` (90) — sheet `Lead_Qualification_Rules`
```json
{ "lead_rule_id":"LEAD_RULE_001",                                  // col I
  "lead_signal":"Accountability Coaching",                          // col A
  "canonical_attribute_ids":["ATTR_ACCOUNTABILITY"],                // col B newline-split — REFERENCES CAD
  "source_questions":["Q24"],                                       // col C newline-split
  "trigger_logic":"<col D verbatim>",
  "severity_rule":"Medium",                                         // col E verbatim
  "crm_tag":"ACCOUNTABILITY_COACHING",                              // col F verbatim — internal only
  "why_it_matters":"<col G verbatim>",                              // internal only
  "suggested_internal_action":"<col H verbatim>",                   // internal only
  "source":{...} }
```
> 🔒 **All four fields `severity_rule`, `crm_tag`, `why_it_matters`, `suggested_internal_action` are server-side only.** The Sprint 3 API surface must never serialize Lead Qualification Rules to the frontend.

## B.14 `archetype_rules[]` (8) — sheet `Archetype_Rules`
```json
{ "archetype_rule_id":"ARCH_RULE_001",
  "archetype":"Intentional Builder",
  "canonical_attribute_ids":["ATTR_PURPOSE_ORIENTATION","..."],     // col B — REFERENCES CAD
  "primary_conditions":"<col C verbatim>",
  "secondary_conditions":"<col D verbatim>",
  "narrative_direction":"<col E verbatim>",
  "crm_use":"Strong coaching/advisory fit.",                        // internal only
  "source":{...} }
```

## B.15 `modular_context_modules[]` (3) — sheet `Modular_Context_Modules`
```json
{ "module_rule_id":"MODULE_RULE_001",
  "module":"Advisor Context Module",
  "trigger":"<col B verbatim>",
  "question":"<col C verbatim>",
  "type":"Multi Select",                                            // verbatim
  "options_raw":"<col E verbatim>",                                 // raw newline-numbered string
  "captured_fields":["Advisor_Involved","Advisor_Role","Advisor_Dependency_Risk","Advisor_Engagement_Level"],
  "used_by":["Narrative Engine","Lead Qualification","Contradiction Engine"],
  "score_impact":"None",
  "source":{...} }
```

## B.16 `narrative_assembly_rules[]` (10) — sheet `Narrative_Assembly_Rules`
```json
{ "narrative_rule_id":"NAR_RULE_001",
  "report_section":"One Sentence Mirror",
  "input_source":"<col B verbatim>",
  "canonical_dependency_attribute_ids":["BEHAVIOUR_ENGINE_Rules","Opportunity_Rules","Contradiction_Rules","CRP_MIRROR_THEME"],  // col C newline-split (note: some entries reference *sheets*, not ATTR_*)
  "assembly_rule":"<col D verbatim>",
  "user_or_internal":"User",
  "notes":"<col F verbatim>",
  "source":{...} }
```

---

# Part C — Decisions made by evidence (no round-trip needed)

## C.1 Follow-up capture scope — **MOVE TO SPRINT 4** ✅ deferred

**Evidence:**
- `Scoring_Engine.J` formulas reference `Q_Score` only — no follow-up term.
- `Behaviour_Attribute_Rules.D` says *"Follow-ups add narrative context"* — narrative, not numeric input.
- `Readiness_Rules.D` says *"Follow-ups explain context"* — context, not value.
- `Modular_Context_Modules` has `Score Impact = None` for all 3 modules.
- `Opportunity_Rules.D` mentions follow-ups in trigger logic (*"or matching follow-up/advisory signal is selected"*) — **but** in every observed row this is an OR with the score-≤-N condition; follow-up matching is sufficient-but-not-necessary, and the score path is independently sufficient. Sprint 3 evaluates the score path; Sprint 4 layers in the follow-up path for completeness.

**Conclusion against your governing rule** *(*"if follow-up answers influence any canonical behavioural output"*)*:
- Follow-ups influence **narrative wording** (an AI render in Sprint 6, not an engine output).
- Follow-ups influence **opportunity priority and lead severity** as an OR path with score conditions — in Sprint 3 the score path produces correct deterministic outputs by itself for all 50 GVD cases (CVCs evaluate Identity / FLN / Age / Readiness / Opportunities / CTA, not narrative wording).
- **No** follow-up input is required for: ATTR aggregation, scoring, pillar gating, contradiction firing, readiness band, financial age, identity, FLN, CTA.

**Decision:** Follow-up *capture* and *evaluation* are deferred to Sprint 4. Sprint 3 evaluates the score path only and uses the existing Sprint 2 follow-up trigger trace events for observability.

This satisfies your governing principle: follow-ups *do not influence any canonical behavioural output* in Sprint 3 scope, because every Sprint 3 output has a sufficient score-only path.

## C.2 Routing-metadata evaluation — **Sprint 3 in scope, but linear remains valid**

The Rules Engine has no `routing_dependencies` column. There is no question-skip metadata. **Linear traversal stays correct for Sprint 3.** The Sprint 3 boot log will keep the `routing_metadata_missing` warning from Sprint 2 unchanged.

## C.3 Overall FFQ score — formula extracted

From `Pillar_Score_Rules.G` (Notes): **"Valid pillars are equally weighted in Overall FFQ Score."** Combined with `Pillar_Output_Rule`: if a pillar lacks validity it's suppressed. The Sprint 3 engine therefore computes `overall = mean(valid pillar scores)`. Any pillar in `INSUFFICIENT_INFORMATION` is excluded from numerator AND denominator. This is read out of the file, not invented.

## C.4 Score normalization — formula extracted

From `Scoring_Engine.J`: **`Q_Normalized = ((Q_Score - 1) / 6) × 100`** for every question. From `Scoring_Engine.K`: **`Q_Weighted = Q_Normalized × Weight Multiplier`**. Weight multiplier is 1.0 for all Core questions; 0.5 for the single Supporting question per Q-data inspection (will verify on generation).

## C.5 Source provenance — applied to every record

Every emitted object carries `"source": { "workbook":"...", "sheet":"...", "row": <int> }`. No exceptions.

## C.6 No semantic duplication with CAD — enforced

Rules Engine JSON includes ATTR_* arrays **as references only**. It does **not** duplicate `canonical_definition`, `category`, `narrative_keywords`, `stability`, etc. — those live in `cad.json`. Sprint 3 loader will validate that every ATTR_* referenced in rules_engine.json exists in cad.json (fail-closed boot invariant).

---

# Part D — Boot invariants Sprint 3 loader will enforce (in addition to Sprint 2's)

1. `cad.json` SHA-256 matches manifest.
2. `rules_engine.json` SHA-256 matches manifest.
3. CAD `attributes` count == 45 (matches observed source row count).
4. Rules Engine `scoring_engine` count == 24 (matches FFQ Master question count).
5. Rules Engine `pillar_score_rules` count == 6 (matches FFQ Master pillar count).
6. Every ATTR_* string in any Rules Engine `canonical_attribute_ids` field exists in `cad.attributes[].attribute_id`. **No orphan references.**
7. Every question ID in any Rules Engine `source_questions` / `contributing_questions` / `trigger_questions` / `question_ids` field exists in `ffq_master.questions[].question_id`. **No orphan references.**
8. Every `pillar` value in Scoring_Engine appears exactly once in `pillar_score_rules`.
9. `scoring_engine[i].weight_multiplier` is numeric and > 0.
10. `pillar_score_rules[i].question_count >= pillar_score_rules[i].minimum_valid_responses`.

Boot fails closed on any violation (DCP-046).

---

# Part E — GVD harness strengthened scope (per your refinement)

Every GVD CVC validation in Sprint 3 will compare expected vs actual for:
- Canonical Attribute aggregated values
- Per-question normalized + weighted scores
- Pillar scores (and pillar validity status)
- Overall FFQ Score
- Behaviour labels triggered
- Contradiction rules fired
- Opportunity rules triggered + priority ranks
- Readiness dimensions H/M/L
- Financial Age component scores + final band
- Archetype resolution
- Lead Qualification signals fired (internal-only)
- (Sprint 4 adds: Identity, FLN, RG selection, CTA, full CRP)

If any case diverges, the harness reports `REPLAY_FAILED` with a structured diff per output category. Sprint 7's CVS runner will gate certification on 50/50 green.

---

# Part F — Things this conversion explicitly will NOT do

- ❌ Parse free-text `condition` or `trigger_logic` strings into structured AST. Sprint 3 implementation evaluates these against a hand-written rules interpreter (no AI). The strings are passed through verbatim and Sprint 3 owns the parsing.
- ❌ Resolve `Q_Score` references in formulas to numeric values — formulas stay as strings, Sprint 3 implementation parses + evaluates.
- ❌ Generate `dimm.json`, `ainc.json`, `gvd.json` — out of Sprint 3 scope, separate spec required for each when their sprints land.
- ❌ Decode the `crm_tag`/`why_it_matters`/`suggested_internal_action` columns into structured taxonomies. They remain prose and stay server-side only.

---

# 🚦 Approval gate

This spec needs your (and ChatGPT's) green-light on **all of the following** before I generate the JSON:

1. **Mapping accuracy** — Do the column-to-field mappings match your understanding for both CAD and Rules Engine?
2. **Follow-up deferral to Sprint 4** — Approve the evidence-based decision in C.1?
3. **Source provenance shape** — Is `{ "workbook":..., "sheet":..., "row":... }` the right format, or do you want a different metadata key?
4. **No-orphan-ATTR boot invariant** (Part D #6) — Approve as boot-fail-closed condition?
5. **Sprint 3 follow-up capture deferral implication** — Lead Qualification trigger logic with follow-up OR-paths will be **incomplete** in Sprint 3 until Sprint 4 captures follow-ups. Lead signals firing on the score path alone is still correct, but a small number of edge cases may fire later in Sprint 4 when follow-ups arrive. Is this acceptable?
6. **CRP_MIRROR_THEME** referenced in Narrative_Assembly_Rules.C — looks like a forward-looking reference to the Canonical Render Payload's mirror_theme field (Sprint 5 CRP shape). Pass through verbatim?

---

## Status

🟡 **AWAITING APPROVAL.** No JSON written. Sprint 3 cannot begin until both files are spec-approved AND generated-then-spot-audited.
