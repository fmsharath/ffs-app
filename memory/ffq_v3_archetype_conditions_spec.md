# Mapping Spec — `archetype_conditions_v1.json`

**Status:** 🟡 DRAFT (awaiting Architecture Council review).
**Sprint dependency:** Blocks Sprint 5 Archetype Resolution engine.
**Workflow:** mapping spec → review → generation → SHA lock → boot validation → freeze approval.

---

## Problem

`rules_engine.json:archetype_rules` (8 rows) carry prose `primary_conditions` like *"High Purpose + High Agency + Medium/High Execution"* — structurally identical to the contradictions C001–C092 governance wall. Per Architecture Council ruling (2026-06-15) — **no free-text interpreter is permitted**.

The 8 certified archetypes:
1. ARCH_RULE_001 → Intentional Builder
2. ARCH_RULE_002 → Structured Wealth Builder
3. ARCH_RULE_003 → Prepared Guardian
4. ARCH_RULE_004 → Thoughtful Delegator
5. ARCH_RULE_005 → Overwhelmed Optimist
6. ARCH_RULE_006 → Reactive Navigator
7. ARCH_RULE_007 → Direction Seeker
8. ARCH_RULE_008 → Financial Isolate

## Constitutional invariants

1. **Exactly 1 Archetype** per assessment.
2. **Identity ≠ Archetype.** Both may coexist (e.g. Identity: "Wealth Protector", Archetype: "Strategic Builder"). Identity is canonical behavioural truth; Archetype is the communication layer.
3. **When forced to choose, Identity always wins** (per AC 2026-06-15).
4. **Tie-break policy mandatory.**

## Proposed schema

```json
{
  "schema_version": "1.0.0",
  "version": "1.0.0",
  "source_file": "<governed XLSX or hand-authored JSON>",
  "source_sha256": "<computed>",
  "tie_break_policy": "<deterministic policy — e.g. 'lowest archetype_rule_id wins'>",
  "rules": [
    {
      "archetype_rule_id": "ARCH_RULE_001",
      "archetype": "Intentional Builder",
      "primary_conditions": {
        "all_of": [
          { "attr_id": "ATTR_PURPOSE_ORIENTATION", "band": "High" },
          { "attr_id": "ATTR_FINANCIAL_AGENCY", "band": "High" },
          { "attr_id": "ATTR_EXECUTION_DISCIPLINE", "band": { "any_of": ["Medium", "High"] } }
        ]
      },
      "secondary_conditions": {
        "all_of": [
          { "not": { "contradiction_rule_id": { "any_of": ["C_Q23_*", "C_Q24_*"] }, "fired": true } }
        ]
      }
    },
    ...
  ]
}
```

(Atom grammar reuses contradiction-conditions vocabulary; see `ffq_v3_fln_identity_mapping_spec.md` for full atom table.)

### Required boot invariants

- Exactly 8 rules (one per certified archetype).
- Every `archetype_rule_id` matches the corresponding row in `rules_engine.json:archetype_rules` (provenance preserved).
- Every `attr_id` exists in CAD.
- Every `contradiction_rule_id` referenced exists in `rules_engine.contradiction_rules`.
- `tie_break_policy` non-empty.
- Pass: snapshot evaluation against any GVD CVC produces exactly one archetype OR the engine emits a fail-closed `executable: false` with a documented reason.

### Open architectural questions

1. Does Archetype fire AFTER Identity (so Identity-vs-Archetype tie-break runs explicitly), or are both independent and the rendering layer resolves conflicts?
2. Multi-rule firing: if 2+ archetypes pass primary_conditions, does secondary_conditions discriminate, then tie_break_policy?

## Success criteria

- `/finalize` response emits `archetype = { archetype_rule_id, archetype }`.
- `sprint5_engine_status.archetype = "executable"`.
- GVD CVCs depending on Archetype flip out of xfail set.

## Out of scope

- AI narrative description of the archetype (Sprint 6).
- Display layout of Identity-vs-Archetype dual display (UXRB).
