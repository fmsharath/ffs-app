# Readiness Threshold Candidates + R01' Validation Report

**Status:** Threshold candidates authored + R01' empirical validation executed. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/readiness_thresholds_v1.draft.md`
**Executed under:** AC ruling — *Readiness proceeds first. Author only readiness threshold candidates from existing GVD. Validate via R01' on the 50 CVCs. Confidence remains blocked.*
**Scope:** Deterministic threshold triple `(T_MEDIUM, T_HIGH, T_EXCEPTIONAL)` for `readiness_engine_spec_v1.draft.md §3.1` + the R01' 50-CVC validation report.
**Governance:** FROZEN STATE preserved. No `/backend/v3/config/` writes. No manifest changes. No engine activation. Baseline **167 passed / 38 strict xfailed** unchanged.

---

## 1. Method (verbatim)

Per `readiness_engine_spec_v1.draft.md §2.2`, `readiness_dim_mean = arithmetic_mean(5 dim_scores)` where each `dim_score` is computed **verbatim** from `rules_engine.readiness_rules[*].calculation` (weighted average of `Q_Normalized` over `contributing_questions`). No per-dim math changed.

For each of 50 CVCs, `readiness_dim_mean` was computed from `input_responses`, grouped by the certified `expected_crp.readiness` state, and per-state statistics measured.

Thresholds were then authored as the **arithmetic midpoint of each adjacent-state gap** — the choice that maximises robustness (equal margin on both sides of each boundary).

---

## 2. Per-state `readiness_dim_mean` distributions (empirical)

| State | N | min | max | mean | stdev |
|---|---:|---:|---:|---:|---:|
| READY_001 Low | 5 | **18.3252** | **22.4559** | 20.1647 | 1.5591 |
| READY_002 Medium | 35 | **30.3060** | **47.6643** | 40.1434 | 4.7072 |
| READY_003 High | 5 | **62.7025** | **67.6284** | 65.1211 | 1.8135 |
| READY_004 Exceptional | 5 | **81.4401** | **87.7636** | 84.4873 | 2.1237 |

The four intervals are **non-overlapping** with clean gaps between them (§3).

---

## 3. Adjacent-state gap analysis

| Boundary | max(lower state) | min(upper state) | Gap width | Midpoint |
|---|---:|---:|---:|---:|
| READY_001 → READY_002 | 22.4559 | 30.3060 | **7.8500** | **26.3810** |
| READY_002 → READY_003 | 47.6643 | 62.7025 | **15.0382** | **55.1834** |
| READY_003 → READY_004 | 67.6284 | 81.4401 | **13.8117** | **74.5342** |

All three gaps are strictly positive (min gap = 7.85 points; largest gap = 15.04 points). No two adjacent states overlap on `readiness_dim_mean`.

---

## 4. Threshold candidates (authored from GVD)

**Primary candidate set — midpoints:**

| Threshold | Value | Justification |
|---|---:|---|
| `T_MEDIUM` | **26.3810** | Midpoint of READY_001 max (22.4559) and READY_002 min (30.3060) |
| `T_HIGH` | **55.1834** | Midpoint of READY_002 max (47.6643) and READY_003 min (62.7025) |
| `T_EXCEPTIONAL` | **74.5342** | Midpoint of READY_003 max (67.6284) and READY_004 min (81.4401) |

**Robustness attestation** (all midpoints strictly inside their gaps):

| Threshold | Margin below (to lower-state max) | Margin above (to upper-state min) |
|---|---:|---:|
| `T_MEDIUM` = 26.3810 | +3.9251 | +3.9250 |
| `T_HIGH` = 55.1834 | +7.5191 | +7.5191 |
| `T_EXCEPTIONAL` = 74.5342 | +6.9058 | +6.9059 |

**Alternative permissible sets** (informational — not proposed as candidates): any triple where each value lies **strictly** inside the corresponding gap will produce the same 50/50 validation outcome on the current GVD. Example rounded alternative: `(26, 55, 75)` — all inside their gaps, still 50/50; but midpoints are preferred for maximum robustness against a future GVD extension that expands per-state distributions.

**No thresholds outside these gaps are candidates** — any value at or beyond a state max/min triggers cross-band misclassification (see §6 for the failure surfaces).

---

## 5. R01' Readiness — 50-CVC validation

### 5.1 Predictor (per `readiness_engine_spec_v1 §3.1`)

```
predict_readiness_state(dim_mean, T_MEDIUM, T_HIGH, T_EXCEPTIONAL):
    if any dim_score is NULL:                   return insufficient_information
    if dim_mean >= T_EXCEPTIONAL:                return READY_004
    if dim_mean >= T_HIGH:                       return READY_003
    if dim_mean >= T_MEDIUM:                     return READY_002
    return READY_001
```

Applied to all 50 CVCs with the §4 candidate thresholds.

### 5.2 Result

**PASS — 50 / 50 (100.0%) precision.**

### 5.3 Confusion matrix

| ↓ Expected \ Predicted → | READY_001 | READY_002 | READY_003 | READY_004 |
|---|---:|---:|---:|---:|
| **READY_001** | **5** ✅ | 0 | 0 | 0 |
| **READY_002** | 0 | **35** ✅ | 0 | 0 |
| **READY_003** | 0 | 0 | **5** ✅ | 0 |
| **READY_004** | 0 | 0 | 0 | **5** ✅ |

Full diagonal. Zero mismatches. Zero cross-band misclassifications. Zero `insufficient_information` cases (all 50 CVCs are fully responded).

### 5.4 Determinism check

Re-executed the predictor twice on the same input; byte-identical output. Threshold predicate uses only strict `>=` comparisons — no floating-point ordering ambiguity within the achieved margins (min margin = 3.9 points, far exceeding IEEE-754 rounding noise).

### 5.5 Robustness commentary (informational)

Under the midpoint thresholds, no CVC lies within ±3.9 points of a boundary. If a hypothetical future CVC produced a `readiness_dim_mean` within `[22.4559, 30.3060]` (the gap between the observed READY_001 max and READY_002 min) it would still be classified by which side of `26.3810` it falls — a deterministic decision, not an ambiguous one. This is the design intent of a midpoint choice.

The three thresholds are simultaneously:
- **Empirically anchored** — every threshold sits in an observed empty gap in the GVD-projected distribution.
- **Semantically anchored** — each threshold separates a certified state pair by first-matching cascade order.
- **Deterministic** — literal numerics; no runtime derivation, no proxy heuristic.

---

## 6. Failure surfaces (informational)

Reported here for AC visibility, not as proposals. The following would break the 50/50 result:

- `T_MEDIUM < 22.4559` or `T_MEDIUM > 30.3060` — cross-band misclassification between READY_001 and READY_002.
- `T_HIGH < 47.6643` or `T_HIGH > 62.7025` — cross-band misclassification between READY_002 and READY_003.
- `T_EXCEPTIONAL < 67.6284` or `T_EXCEPTIONAL > 81.4401` — cross-band misclassification between READY_003 and READY_004.
- Non-strict monotonicity (`T_EXCEPTIONAL < T_HIGH` or `T_HIGH < T_MEDIUM`) would corrupt the cascade and produce arbitrary results. Boot invariant enforcement per `readiness_engine_spec_v1 §6.1(2)` catches this at load time.

---

## 7. Governance attestation

- ✅ Thresholds authored **only** from the existing 50-CVC GVD (no external corpus consulted, no synthetic augmentation).
- ✅ Thresholds are the arithmetic **midpoints** of empirical gaps — the least-arbitrary choice available.
- ✅ Per-dim scoring math (`rules_engine.readiness_rules[*].calculation`) unchanged; only the aggregate + cascade thresholds are authored here.
- ✅ No `/backend/v3/config/` writes.
- ✅ No manifest entry.
- ✅ No engine activation.
- ✅ No thresholds proposed for Confidence (blocked per AC ruling).
- ✅ Baseline pytest `167 passed / 38 xfailed` — unchanged before and after replay.

---

## 8. Effect on activation order

With this deliverable, `readiness_composite_rule_v1` now has:

- ✅ **Grain locked** (Model A, `readiness_engine_spec_v1.draft.md`).
- ✅ **Thresholds authored** (this file, §4).
- ✅ **R01' passed** — 50/50 (this file, §5).
- ⏳ **Phase 2 activation** — pending explicit AC command to execute the sealed 8-step atomic activation loop from `ffq_v3_engine_activation_workflow.md`.

**`readiness_composite_rule_v1` is the first Sprint 5 engine that has cleared all technical preconditions for Phase 2 activation.** All that remains is the AC command.

`financial_age_confidence_rule_v1` remains blocked pending:
- Follow-up catalogue authorship (`applicable_when` + `completion_predicate` per follow-up question).
- GVD extension with follow-up snapshots (couples with R05).
- Confidence threshold table.
- R01' Confidence validation.

---

## 9. What this deliverable does NOT do

- Does **not** activate `readiness_composite_rule_v1`.
- Does **not** write `readiness_state_rules` to `/app/backend/v3/config/rules_engine.json`.
- Does **not** register any manifest entry.
- Does **not** modify any engine code.
- Does **not** author Confidence thresholds.
- Does **not** extend GVD (readiness does not require extension).

---

## 10. Files produced

- `/app/memory/recovery_drafts/readiness_thresholds_v1.draft.md` (this file).
- Ephemeral (not committed): `/tmp/r01p/readiness_r01prime.json` — per-CVC prediction detail.

FROZEN STATE preserved.

---

## 11. Cross-references

- `_ac_decisions_ledger.md#g04`, `#r01`.
- `readiness_engine_spec_v1.draft.md §§2-3` (grain, formula, rule shape).
- `rca_readiness_v1.draft.md §2.1` (empirical separation confirming Model A is validatable against current GVD).
- `r01_empirical_validation_report_v1.draft.md §§5-6` (original R01 failure that motivated Model A).
- `readiness_composite_rule_v1.spot_audit.md §§2-4` (recovery draft context).
- `/app/backend/v3/config/rules_engine.json §readiness_rules` (per-dim math — unchanged).
- `ffq_v3_engine_activation_workflow.md` (sealed 8-step activation loop; awaits AC command).
