# Mapping Spec — `readiness_composite_rule_v1.json`

**Status:** 🟡 DRAFT (awaiting Architecture Council review).
**Sprint dependency:** Blocks Sprint 5 Behavioural Readiness composite engine.
**Workflow:** mapping spec → review → generation → SHA lock → boot validation → freeze approval.

---

## Problem

Sprint 3 implements per-dimension readiness scores (5 dimensions: Willingness, Capacity, Openness, Accountability, +1 from `readiness_rules` sheet — each emits High/Medium/Low band). DIMM Section 9 declares: *"FLN → Readiness Matrix — Readiness derives from Willingness, Capacity, Openness and Accountability."* — but **no composite rule** (5 dim bands → 1 final state) exists.

GVD certifies **4 composite states**:
- `READY_001 Low`
- `READY_002 Medium`
- `READY_003 High`
- `READY_004 Exceptional`

## Constitutional invariants

1. **Exactly 1 final Behavioural Readiness state** per assessment (per AC 2026-06-15).
2. Per-dimension scores remain INTERNAL — only the composite state is canonical.
3. **Deterministic.** Same 5 dim bands → same composite, always.

## Proposed schema

```json
{
  "schema_version": "1.0.0",
  "version": "1.0.0",
  "source_file": "<governed source>",
  "source_sha256": "<computed>",
  "dimensions": [
    "Willingness", "Capacity", "Openness", "Accountability", "..."
  ],
  "composite_rules": [
    {
      "state_id": "READY_004",
      "state_label": "Exceptional",
      "condition": { "all_of": [
        { "dim": "Willingness", "band": "High" },
        { "dim": "Capacity", "band": "High" },
        { "dim": "Openness", "band": "High" },
        { "dim": "Accountability", "band": "High" }
      ]}
    },
    {
      "state_id": "READY_003",
      "state_label": "High",
      "condition": { "any_of": [...] }
    },
    {
      "state_id": "READY_002",
      "state_label": "Medium",
      "condition": { "any_of": [...] }
    },
    {
      "state_id": "READY_001",
      "state_label": "Low",
      "condition": "default"
    }
  ],
  "evaluation_order": ["READY_004", "READY_003", "READY_002", "READY_001"]
}
```

### Atom grammar (readiness-specific)

| Atom | Meaning |
|---|---|
| `{ "dim": "<dim name>", "band": "High\|Medium\|Low" }` | Exact band match for a readiness dimension |
| `{ "dim": "<dim>", "band": { "any_of": [...] } }` | Band in a set |
| `{ "dim_count_at_band": { "band": "High", "min": 3 } }` | "At least 3 dimensions are High" |
| Logical: `all_of` / `any_of` / `not` |

### Required boot invariants

- Exactly 4 rules (one per certified state, READY_001..004).
- `evaluation_order` is a permutation of all 4 state_ids — first matching rule wins (deterministic).
- Last rule MUST be `"condition": "default"` to ensure no assessment is left without a Readiness state.
- Every `dim` referenced in conditions exists in `dimensions` array.

### Open architectural questions

1. Are all 5 readiness rules (per `rules_engine.readiness_rules`) used, or only the 4 named in DIMM (Willingness, Capacity, Openness, Accountability)?
2. Does "Exceptional" require ALL 4 dims at High, or 4 of 5, or a weighted threshold?
3. Are insufficient_information dimensions treated as Low, Medium, or excluded? (Affects fail-closed posture.)

## Success criteria

- `/finalize` response emits `behavioural_readiness = { state_id, state_label }` (composite, single value).
- The per-dimension scores remain available in the internal pipeline result for debugging but are not part of the client-facing canonical output.
- `sprint5_engine_status.readiness_composite = "executable"`.

## Out of scope

- Re-deriving the per-dimension scores (already in Sprint 3).
- AI narrative explanation of readiness (Sprint 6).
