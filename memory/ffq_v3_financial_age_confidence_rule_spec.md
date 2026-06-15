# Mapping Spec — `financial_age_confidence_rule_v1.json`

**Status:** 🟡 DRAFT (awaiting Architecture Council review).
**Sprint dependency:** Blocks Sprint 5 Financial Age confidence enrichment. (The Age SCORE is already computed deterministically in Sprint 3 — only the CONFIDENCE label needs certification.)
**Workflow:** mapping spec → review → generation → SHA lock → boot validation → freeze approval.

---

## Problem

Sprint 3 computes `financial_age_score` deterministically via the certified `financial_age_rules` (6 components × weights) + `financial_age_bands` (6 bands). The Architecture Council (2026-06-15) locked the canonical Age contract as:

```json
{ "age": 42, "confidence": "High" }
```

— *single integer + single confidence label, never a range.*

The Age score and band derive from the existing structured rules. The **confidence label** does not. AINC v2.0 declares `confidence ∈ {high, medium, low}` in the payload schema but provides no derivation rule.

## Constitutional invariants

1. **Exactly 1 Financial Age + Exactly 1 Confidence label** per assessment.
2. Confidence describes CERTAINTY, never an age range.
3. **Deterministic.** Same evidence-quality snapshot → same confidence, always.

## Proposed schema

```json
{
  "schema_version": "1.0.0",
  "version": "1.0.0",
  "source_file": "<governed source>",
  "source_sha256": "<computed>",
  "rules": [
    {
      "confidence": "High",
      "condition": { "all_of": [
        { "evidence_metric": "valid_pillar_ratio", "op": ">=", "value": 1.0 },
        { "evidence_metric": "all_age_components_present", "op": "==", "value": true }
      ]}
    },
    {
      "confidence": "Medium",
      "condition": { "all_of": [
        { "evidence_metric": "valid_pillar_ratio", "op": ">=", "value": 0.83 }
      ]}
    },
    {
      "confidence": "Low",
      "condition": "default"
    }
  ],
  "evaluation_order": ["High", "Medium", "Low"]
}
```

### Evidence metric vocabulary (deterministic, computable from snapshot)

| Metric | Definition |
|---|---|
| `valid_pillar_ratio` | `valid_pillar_count / total_pillar_count` from existing Sprint 3 overall_ffq output |
| `valid_age_component_count` | Count of `financial_age_rules` components with at least one non-N/A contributing question |
| `all_age_components_present` | Boolean — every age component has ≥1 valid response |
| `min_pillar_status` | Worst pillar status across all 6 pillars (VALID / INSUFFICIENT_INFORMATION) |
| `na_count` | Total number of N/A responses in the snapshot |

### Required boot invariants

- Exactly 3 rules (one per confidence label High/Medium/Low).
- Last rule MUST be `"condition": "default"`.
- `evaluation_order` is a permutation of `["High","Medium","Low"]`.
- Every `evidence_metric` referenced exists in the metric vocabulary above.

### Open architectural questions

1. Should confidence consider FOLLOW-UP enrichment evidence quality, or only score-path evidence?
2. Does AGE_005 ("Highly Intentional") require confidence:High by definition, or can it land at Medium?
3. Is "Low" the floor, or can the engine emit `confidence: null` when too little evidence to even attempt? (Affects fail-closed posture for very partial assessments.)

## Success criteria

- `/finalize` response upgrades `financial_age` to `{ age, age_band, confidence }`.
- `sprint5_engine_status.financial_age_confidence = "executable"`.
- GVD CVCs comparing `expected_crp.financial_age` confidence flip out of xfail set.

## Out of scope

- Re-deriving the financial_age_score (Sprint 3 already).
- Display formatting (UXRB).
- AI narrative of "your financial age is X because Y" (Sprint 6).
