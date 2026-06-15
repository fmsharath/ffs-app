# Mapping Spec — `reflection_gap_fln_mapping_v1.json`

**Status:** 🟡 DRAFT (awaiting Architecture Council review).
**Sprint dependency:** Blocks Sprint 5 Primary FLN engine. Hard prerequisite for `fln_identity_mapping_v1.json` (cross-reference).
**Workflow:** mapping spec → review → generation → SHA lock → boot validation → freeze approval.

---

## Problem

DIMM v1.0 Draft (Section 6) declares: *"Reflection Gap → FLN Matrix — Reflection Gaps deterministically resolve to Primary Financial Life Narratives."* No certified content exists.

The GVD certifies **10 Primary FLN labels** across the 50 cases:
- `FLN_001 Successful but Scattered Achiever`
- `FLN_002 Knowledge Collector`
- `FLN_003 Accidental Wealth Builder`
- `FLN_004 Family Anchor`
- `FLN_005 Outsourced Decision Maker`
- `FLN_006 Busy Professional`
- `FLN_007 Reactive Money Manager`
- `FLN_008 Disciplined Executor Without Direction`
- (FLN_009, FLN_010 — assumed to exist by ID range)

The rule that maps a Reflection Gap *pattern* → Primary FLN is unpublished.

## Constitutional invariants

1. **Exactly 1 Primary FLN** per assessment (per Project Constitution v2.0 Frozen Principles — *"Single Primary FLN Principle"*).
2. **No Secondary FLNs as canonical outputs** (per Architecture Council 2026-06-15: "Showing multiple narratives weakens recognition. The user should walk away saying 'That's me.'").
3. Candidate FLNs may exist *internally* for debugging/confidence scoring but MUST NOT be rendered to the user.
4. **Deterministic.** Same Reflection Gap set → same Primary FLN, always.
5. **Tie-break policy mandatory.**

## Proposed schema

```json
{
  "schema_version": "1.0.0",
  "version": "1.0.0",
  "source_file": "<governed XLSX or hand-authored JSON>",
  "source_sha256": "<computed>",
  "tie_break_policy": "<exact deterministic policy>",
  "fln_catalog": {
    "FLN_001": "Successful but Scattered Achiever",
    "FLN_002": "Knowledge Collector",
    ...
  },
  "rules": [
    {
      "rule_id": "FLN_RULE_001",
      "primary_fln_id": "FLN_001",
      "match_criteria": {
        "reflection_gap_pattern": {
          "any_of": [
            { "contradiction_rule_id": "C001", "rank_max": 1 },
            { "contradiction_rule_id": "C006", "rank_max": 2 }
          ]
        },
        "additional_attr_evidence": {
          "all_of": [
            { "attr_id": "ATTR_FIN_RESILIENCE", "band": "Medium" },
            { "attr_id": "ATTR_EXECUTION_DISCIPLINE", "band": "Low" }
          ]
        }
      },
      "internal_candidate_confidence_logic": {
        "high":   { "all_of": [...] },
        "medium": { "all_of": [...] },
        "low":    "default"
      }
    },
    ...
  ]
}
```

### Atom grammar — reuses contradiction-conditions vocabulary

| Atom | Meaning |
|---|---|
| `{ "contradiction_rule_id": "C0nn", "fired": true\|false, "rank_max": int? }` | Was this contradiction in the top-N reflection gaps? |
| `{ "attr_id": "ATTR_X", "band": "High\|Medium\|Low" }` | ATTR Store band check |
| `{ "qid": "Qn", "op": "...", "value": int }` | Q-score |
| Logical: `all_of` / `any_of` / `not` | composition |

### Required boot invariants

- Every `primary_fln_id` referenced exists in `fln_catalog`.
- Every `fln_catalog` key follows the pattern `FLN_\d{3}` and matches GVD's `expected_crp.primary_fln` ID convention.
- Every `contradiction_rule_id` referenced exists in `rules_engine.contradiction_rules`.
- Every `ATTR_*` referenced exists in CAD.
- `tie_break_policy` non-empty.
- Every rule has either reflection_gap_pattern, additional_attr_evidence, or both — never empty match_criteria.

### Open architectural questions

1. Reflection Gaps are capped at 3 per assessment — does the FLN matcher key on the ORDERED top-3, or on the UNORDERED set?
2. If no reflection gaps fire (rare — Sprint 4 currently reports 6 executable contradictions only), is there a default FLN, or does the engine emit `executable: false, reason: "no_reflection_gaps_fired"`?
3. The candidate-confidence logic — does it produce a confidence label that's later embedded in the Identity engine output, or stays internal only?

## Success criteria

- `/finalize` response emits `primary_fln = { fln_id, fln_label }` (no `secondary_flns` per AC ruling).
- `sprint5_engine_status.fln = "executable"`.
- GVD CVCs whose only block was FLN derivation flip out of xfail set.

## Out of scope

- Multiple/secondary FLN output to client (forbidden by Project Constitution).
- AI narrative generation of FLN text (Sprint 6).
