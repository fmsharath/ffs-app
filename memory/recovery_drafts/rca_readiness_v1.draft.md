# RCA — Readiness Classifier (AI-R01-03 / AI-R01-04)

**Status:** Root-cause analysis. Deliverable-only. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/rca_readiness_v1.draft.md`
**Executed under:** AC ruling on AI-R01-03/AI-R01-04 — *re-author the readiness classifier before revisiting thresholds.*
**Scope:** Root-cause of R01 G04 readiness-rule failure. Produces 3 alternative deterministic classifier models. **No winner selected.**
**Governance:** FROZEN STATE preserved. No `/backend/v3/config/` writes. No manifest changes. No engine activation. Baseline **167 passed / 38 xfailed** unchanged.

---

## 1. Failure recap

R01 candidate rule =
- Per-dim band: `≥ 75 High / 50-74 Medium / < 50 Low` (from `rules_engine.readiness_rules`).
- State classifier (candidate B):
  - `all 5 dims High → READY_004 Exceptional`
  - `≥ 3 dims High AND 0 dims Low → READY_003 High`
  - `≥ 3 dims Low → READY_001 Low`
  - `else → READY_002 Medium`

Corpus: 50 GVD CVCs. Result: 10/50 match (20%). Extremes (READY_001, READY_004) at 100% recall. Middle bands under-predicted: all 35 READY_002 → READY_001; all 5 READY_003 → READY_002.

---

## 2. Root-cause finding — classifier grain is discrete-count over a signal that is continuous

### 2.1 The certified GVD state distribution is cleanly separated on continuous aggregate axes

Measured per-state ranges from the pipeline:

| State | `overall_ffq_score` range | dim-score mean range | dim-band pattern (most common) | Count |
|---|---|---|---|---|
| READY_001 Low | 20.3 – 24.5 | 15 – 25 | `(L, L, L, L, L)` (5/5) | 5 |
| READY_002 Medium | 33.3 – 50.1 | 30 – 50 | `(L, L, L, L, L)` (23/35), rest have 1–2 Medium dims | 35 |
| READY_003 High | 64.5 – 68.8 | 60 – 70 | `(M, M, M, M, M)` (4/5) + `(M, M, M, M, H)` (1/5) | 5 |
| READY_004 Exceptional | 81.2 – 86.1 | 80 – 90 | `(H, H, H, H, H)` (5/5) | 5 |

**The four `overall_ffq_score` intervals do not overlap.** They are separated by wide gaps (`24.5 → 33.3`; `50.1 → 64.5`; `68.8 → 81.2`).

The **discrete-band-count classifier fails** because it maps `(L,L,L,L,L)` uniformly to READY_001, but GVD certifies 23 such patterns as READY_002 (differentiated only by the *magnitude* of the underlying dim scores, e.g., mean ~20 vs mean ~40).

### 2.2 Discrete band-count grain destroys information

The certified `rules_engine.readiness_rules` per-dim band thresholds (`≥75 H / 50-74 M / < 50 L`) map:
- Dim score 20 → Low.
- Dim score 40 → Low.
- Dim score 49 → Low.
- Dim score 50 → Medium.

But GVD's READY_001 clusters at ~20 while READY_002 clusters at ~40 — both collapse to Low under the band rule. The state signal lives in the **magnitude** of the dim scores, not the band count.

**The classifier grain (discrete bands, ≥3-count logic) is at the wrong level of abstraction for the signal actually present in GVD.**

### 2.3 Root cause statement

**Readiness state is a continuous property emitted by GVD in four cleanly separated numeric bands; the candidate classifier collapses to discrete band-counts that lose the separating information.** No threshold adjustment on the band-count classifier will fix this — the classifier operates on the wrong feature space.

The failure of R01 G04 is therefore **grain, not threshold**. AC must re-author the classifier before considering any threshold tuning. Threshold questions become meaningful only after the grain question is answered.

---

## 3. Alternative deterministic models (no recommendation)

Per AC directive, three alternative models are enumerated. Each is deterministic, engine-implementable, and produces one of `{READY_001, READY_002, READY_003, READY_004, insufficient_information}` from a completed assessment snapshot. **No winner is selected.** AC selects the classifier grain first; thresholds follow.

### Model A — Continuous Mean of Dim Scores

**Grain:** arithmetic mean (or weighted mean) of the 5 dim scores, mapped to 4 bands.

**Rule shape (illustrative — thresholds pending post-selection):**
```
dim_mean = mean(dim_score[Awareness],
                dim_score[Willingness],
                dim_score[Openness],
                dim_score[Accountability],
                dim_score[Capacity for Change])

IF dim_mean IS NULL OR any dim_score IS NULL         → insufficient_information
ELIF dim_mean >= T_EXCEPTIONAL                       → READY_004
ELIF dim_mean >= T_HIGH                              → READY_003
ELIF dim_mean >= T_MEDIUM                            → READY_002
ELSE                                                 → READY_001
```

**Rationale:** GVD's per-state dim-mean ranges are non-overlapping (§2.1). A single continuous aggregate cleanly reproduces the certified 5/35/5/5 distribution.

**Constitutional anchoring:**
- Uses the existing `readiness_rules[*].calculation` per-dim computation unchanged (no re-authoring of dim math).
- Introduces one new aggregate step (mean of 5 dims) with a 4-band threshold table.

**Ambiguities the AC would need to resolve:**
- Arithmetic mean vs weighted mean (weights per dim)?
- Threshold values `T_EXCEPTIONAL`, `T_HIGH`, `T_MEDIUM` (these come *after* grain selection; not proposed here).
- How to handle a `NULL` dim (insufficient responses in one dim) — fail-closed to `insufficient_information` or exclude and average the remaining?

### Model B — Direct `overall_ffq_score` Band Mapping

**Grain:** the Sprint-3-emitted `overall_ffq_score` mapped to 4 bands.

**Rule shape (illustrative):**
```
IF overall_ffq_score IS NULL                         → insufficient_information
ELIF overall_ffq_score >= T_EXCEPTIONAL              → READY_004
ELIF overall_ffq_score >= T_HIGH                     → READY_003
ELIF overall_ffq_score >= T_MEDIUM                   → READY_002
ELSE                                                 → READY_001
```

**Rationale:** `overall_ffq_score` also cleanly separates the four states (§2.1). Requires zero new computation — the signal is already emitted by Sprint 3 and hashed into `canonical_outputs`.

**Constitutional anchoring:**
- Sprint 3 `compute_overall_ffq` is already active and certified. No new pipeline step.
- Readiness engine becomes a pure classifier over an existing canonical output — smallest surface change.

**Ambiguities the AC would need to resolve:**
- Whether behavioural readiness should be a **function of `overall_ffq_score`** rather than a **function of dim scores**. This is a semantic question: the constitutional intent of "readiness" per DIMM/rules_engine is dim-composed. Reducing it to `overall_ffq_score` reframes readiness as a projection of overall FFQ, which may or may not match constitutional intent.
- Threshold values (post-selection).
- What happens under `overall_ffq_score.status = "INSUFFICIENT_INFORMATION"` — likely `insufficient_information` state.

### Model C — Ordered-Predicate Cascade on Per-Dim Magnitudes

**Grain:** ordered evaluation of predicates over per-dim score magnitudes (not band counts).

**Rule shape (illustrative):**
```
IF any dim_score IS NULL                             → insufficient_information
ELIF min(dim_scores) >= T_EXCEPTIONAL_MIN            → READY_004
ELIF min(dim_scores) >= T_HIGH_MIN                   → READY_003
ELIF max(dim_scores) < T_LOW_MAX                     → READY_001
ELSE                                                 → READY_002
```

**Rationale:** Preserves the dim-level constitutional signal (per-dim scoring is unchanged) while using magnitude predicates rather than band counts. Reads as: "all dims must clear a floor for Exceptional / High; no dim may exceed a ceiling for Low."

**Constitutional anchoring:**
- Retains per-dim computation as authored in `rules_engine.readiness_rules`.
- Uses `min` and `max` predicates over the 5 dim scores (well-defined; deterministic).
- Backward-compatible with the fail-closed cascade contract (each state is a first-matching-rule outcome).

**Ambiguities the AC would need to resolve:**
- Whether to use `min` (all-dims-clear) or a `count` predicate (≥ k dims clear).
- Threshold values `T_EXCEPTIONAL_MIN`, `T_HIGH_MIN`, `T_LOW_MAX` (post-selection).
- Definition of the middle state (READY_002) — is it a default, or should it require an explicit predicate?
- Handling of `null` dim scores.

---

## 4. Comparison matrix (Models A / B / C)

| Dimension | Model A: Dim Mean | Model B: overall_ffq | Model C: Per-Dim Predicates |
|---|---|---|---|
| Response-only derivable | ✅ | ✅ | ✅ |
| Fits current GVD (with post-selection thresholds) | ✅ (dim means separate cleanly) | ✅ (overall_ffq separates cleanly) | ✅ (min/max separate cleanly) |
| Preserves constitutional dim-level semantics | ✅ | ⚠ (projects to `overall_ffq`) | ✅ (strongest anchor) |
| New pipeline computation | 1 aggregate (mean of 5 dims) | 0 (reuses existing) | 0 (min/max are trivial) |
| Compatibility class implication | Forward Compatible | Forward Compatible | Forward Compatible |
| Runtime cost | O(1) | O(1) | O(1) |
| Threshold surface | 3 thresholds on 1 axis | 3 thresholds on 1 axis | 3 thresholds on 3 predicates |
| Interaction with G09 tie-break | Ordered evaluation preserves determinism | Ordered evaluation preserves determinism | Native ordered evaluation |
| GVD paydown expectation | Full 50/50 if thresholds fit | Full 50/50 if thresholds fit | Full 50/50 if thresholds fit |

**All three models can, in principle, reproduce the GVD 5/35/5/5 distribution once thresholds are authored.** The choice is a governance question about *what readiness means*, not a technical question about *whether it can be computed*.

**No winner is proposed.**

---

## 5. Preconditions for R01' (Readiness)

Regardless of chosen model:

1. **AC selects the classifier grain** (A / B / C or a novel option).
2. **AC authors the candidate rule** (thresholds enter here — after grain is chosen).
3. **Empirical replay** using the R01 harness (§3 of R01 report; harness is reusable, only predictor changes).
4. **GVD paydown check** — every readiness-blocked xfail should flip green with the certified rule.

**Note:** unlike Confidence RCA, GVD does not need to be extended for Readiness — the current 50 CVCs already separate cleanly on all three candidate grains. Threshold authorship is directly validatable against the existing corpus.

---

## 6. What this RCA does NOT do

- Does **not** select a classifier grain.
- Does **not** propose threshold values.
- Does **not** amend `rules_engine.readiness_rules`.
- Does **not** modify any engine or code path.
- Does **not** re-open G06 dim-count decision (5 dims remains as ruled).

---

## 7. AC decisions required before R01' can run

| ID | Decision | Blocks |
|---|---|---|
| AI-R01-03a | Select classifier grain (Model A / B / C / other) | R01' readiness pass |
| AI-R01-03b | Author candidate rule on selected grain (thresholds may enter here) | R01' readiness pass |
| AI-R01-04 | Confirm READY_003 misclassification is resolved under selected grain (verified during R01') | R01' readiness acceptance |
| — | Non-blocking: confirm `insufficient_information` treatment for null-dim cases (per G10) | Full readiness cert. |

---

## 8. Files produced

- `/app/memory/recovery_drafts/rca_readiness_v1.draft.md` (this file).

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. Baseline **167 passed / 38 xfailed** unchanged.

---

## 9. Cross-references

- `_ac_decisions_ledger.md#g04`, `#g06`, `#r01`.
- `r01_empirical_validation_report_v1.draft.md §§5, 7`.
- `readiness_composite_rule_v1.draft.json §composite_states`.
- `readiness_composite_rule_v1.spot_audit.md §2, §3, §4`.
- `/app/backend/v3/config/rules_engine.json §readiness_rules` (per-dim scoring formula).
- `/app/backend/v3/services/scoring_pipeline.py §compute_overall_ffq` (Model B input).
