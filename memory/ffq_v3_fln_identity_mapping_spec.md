# Mapping Spec — `fln_identity_mapping_v1.json`

**Status:** 🟡 DRAFT (awaiting Architecture Council review).
**Sprint dependency:** Blocks Sprint 5 Financial Identity engine.
**Workflow:** mapping spec → review → generation → SHA lock → boot validation → freeze approval (same as `gvd@1.0.0` / `cad@1.0.0` / `rules_engine@3.0.0`).

---

## Problem

The DIMM v1.0 Draft (Section 7) declares a *"FLN → Financial Identity Matrix — Primary FLN plus behavioural context resolves Financial Identity"* — but **no certified content** for this matrix exists in any frozen artifact (CTT v1.0 is a 20-chapter stub; DFMRS v2.0 specifies orchestration not content; AINC v2.0 assumes derived outputs already populated).

The GVD certifies **7 distinct Identity labels** across the 50 cases:
- Calm Architect
- Delegated Steward
- Disciplined Executor
- Emerging Organizer
- Fragmented Accumulator
- Reactive Operator
- Thoughtful Learner

…but the *rule* that derives these from a Primary FLN + behavioural context is not published anywhere.

## Constitutional invariants this artifact must honour

1. **Exactly 1 Identity** per assessment (per Project Constitution v2.0 Frozen Principles).
2. **Never zero, never multiple, never tied.** If ties occur internally, the artifact MUST declare a deterministic tie-break policy.
3. **Identity is canonical.** When Archetype and Identity disagree, Identity wins (per Architecture Council 2026-06-15 directive).
4. **Identity includes confidence label** `{ confidence ∈ "High"|"Medium"|"Low" }` — same shape as Financial Age.

## Proposed schema (open for review)

```json
{
  "schema_version": "1.0.0",
  "version": "1.0.0",
  "source_file": "<governed XLSX or hand-authored JSON>",
  "source_sha256": "<computed at certification>",
  "generated_at": "<ISO8601>",
  "tie_break_policy": "<exact policy string — e.g. 'lowest fln_id wins'>",
  "rules": [
    {
      "rule_id": "FI_001",
      "fln_id": "FLN_001",
      "additional_conditions": { "all_of": [ <atoms> ] },
      "identity_label": "Calm Architect",
      "confidence_logic": {
        "high":   { "all_of": [<atoms describing strong evidence>] },
        "medium": { "all_of": [<atoms describing moderate>] },
        "low":    "default"
      }
    },
    ...
  ]
}
```

### Atom grammar (reuse from `contradiction_conditions_v1.json` spec)

| Atom | Meaning |
|---|---|
| `{ "attr_id": "ATTR_X", "band": "High\|Medium\|Low" }` | ATTR Store band check |
| `{ "qid": "Qn", "op": ">=\|<=\|>\|<\|==\|!=", "value": int }` | Q-score comparison |
| `{ "contradiction_rule_id": "C0nn", "fired": true\|false }` | Contradiction firing check |
| `{ "pillar": "<pillar name>", "op": "...", "value": float }` | Pillar score comparison |
| `{ "all_of": [<atoms>] }` / `{ "any_of": [...] }` / `{ "not": <atom> }` | Logical composition |

### Required boot invariants (loader will enforce)

- Exactly 1 rule per Identity label OR a many-to-one mapping with explicit `tie_break_policy`.
- Every `fln_id` referenced must exist in the corresponding `reflection_gap_fln_mapping_v1.json` artifact (cross-artifact reference resolution).
- Every `ATTR_*` referenced must exist in CAD.
- Every `Qn` referenced must exist in FFQ Master.
- Every `contradiction_rule_id` referenced must exist in `rules_engine.contradiction_rules`.
- `tie_break_policy` is mandatory non-empty string.
- `identity_label` set must be a strict subset of certified Identity labels (validated against GVD `expected_crp.financial_identity` value set).

### Open architectural questions for Council

1. Is Identity derived strictly from FLN_id + ATTR bands, or do contradictions / archetype evidence also feed in?
2. Is `confidence` derived from snapshot evidence-quality (e.g. `valid_pillar_count / total_pillar_count`) or from the strength of matching atoms?
3. Should the confidence rule be in this artifact, or in a separate `identity_confidence_rule_v1.json`?

## Success criteria

When this artifact freezes and lands:
- `pytest` Sprint 5 Identity tests flip from `executable: false` to passing GVD CVCs.
- `/finalize` response emits `financial_identity = { identity_id, identity_label, confidence }`.
- `sprint5_engine_status.identity = "executable"` instead of `"pending_artifact"`.
- GVD CVCs whose blockers were Identity-only flip out of `GVD_AWAITING_SPRINT_4_5` in the same PR.

## Out of scope

- AI narrative generation (Sprint 6 AINC).
- Display formatting (UXRB).
- The certified content itself — this spec defines the contract; the content is authored separately by Architecture Council.
