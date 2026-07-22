# R01 Empirical Validation Report v1 (Draft)

**Status:** R01 validation completed. Report **only**. **NOT ACTIVATED. No thresholds altered.**
**Location:** `/app/memory/recovery_drafts/r01_empirical_validation_report_v1.draft.md`
**Executed under:** R01 gate in `_ac_decisions_ledger.md`.
**Scope:** Empirical validation of G03 candidate confidence rule + G04 candidate readiness thresholds against all 50 GVD CVCs.
**Method:** Deterministic replay through the certified Sprint 3 scoring pipeline (`normalize_and_weight` → `compute_pillar_scores` → `compute_overall_ffq`), then evaluate G03 rule on `valid_pillar_ratio` + G04 rule on per-dim weighted averages. Predictions compared to `expected_crp.confidence` and `expected_crp.readiness` from GVD.
**Constraint honoured:** *Do not alter thresholds to fit results.* Every mismatch is recorded as an AC review item; no threshold was tuned during this run.
**Governance:** FROZEN STATE preserved. No `/backend/v3/config/` writes. No manifest changes. No engine activation. Baseline **167 passed / 38 strict xfailed** unchanged.

---

## 1. Executive summary

| Rule under test | Corpus | Match | Mismatch | Precision | Verdict |
|---|---|---|---|---|---|
| **G03 candidate confidence rule** (spec-doc thresholds 0.83 / 1.0 on `valid_pillar_ratio`) | 50 CVCs | 30 | 20 | **60.0%** | **FAIL** (perfect HIGH recall, zero MEDIUM detection) |
| **G04 candidate readiness state rule** (5-dim per G06 ruling; state thresholds from spec-doc candidates) | 50 CVCs | 10 | 40 | **20.0%** | **FAIL** (severe under-prediction of READY_002 Medium) |

**Neither candidate rule reproduces the observed GVD distribution.** Both require AC re-authorship. No implementation change was made.

---

## 2. Rules under test (verbatim from `_ac_decisions_ledger.md`)

### 2.1 G03 candidate confidence rule
```
IF valid_pillar_ratio < 0.5                        → confidence: null
ELIF not all_age_components_present                → LOW
ELIF valid_pillar_ratio >= 1.0                     → HIGH
ELIF valid_pillar_ratio >= 0.83                    → MEDIUM
ELSE                                               → LOW
```
`valid_pillar_ratio = valid_pillar_count / total_pillar_count` (from Sprint 3 `compute_overall_ffq`).
`all_age_components_present` = every certified age-rule contributing question has a non-null response.

### 2.2 G04 candidate readiness state rule
```
Per-dim band (5 dims: Awareness, Willingness, Openness, Accountability, Capacity for Change):
    dim_score >= 75  → High
    50 <= dim_score < 75 → Medium
    dim_score < 50   → Low

State classifier (candidate B per readiness draft §composite_states):
    all 5 dims High                         → READY_004 Exceptional
    ≥3 dims High AND 0 dims Low             → READY_003 High
    ≥3 dims Low                             → READY_001 Low
    otherwise                               → READY_002 Medium
```
`dim_score` = weighted average of Q_Normalized for the dim's `contributing_questions` (per `readiness_rules[*].calculation`). `Q_Normalized = ((Q_Score - 1) / 6) × 100` per Sprint 3.

---

## 3. Replay method

- **Corpus:** 50 CVCs in `/app/backend/v3/config/gvd.json`.
- **Pipeline:** existing Sprint 3 functions (`normalize_and_weight`, `compute_pillar_scores`, `compute_overall_ffq`) — no mutation, no fork.
- **Inputs:** each CVC's `input_responses` (Q1..Q24 raw scores) wrapped as `{qid: {"normalized_score": v, "excluded_from_scoring": False, "is_na": False}}`.
- **G03 predictor:** applies §2.1 rule to `valid_pillar_ratio` + `all_age_components_present`.
- **G04 predictor:** computes each dim's weighted-average Q_Normalized using each rule's `contributing_questions`, bands per §2.2, then applies the state classifier.
- **Determinism:** replay re-run yields byte-identical output; no random state, no time-dependent branches.
- **Baseline:** 167 passed / 38 xfailed pre-replay and post-replay.

---

## 4. G03 confidence rule — results

### 4.1 Distribution

| | HIGH | MEDIUM | LOW | null |
|---|---|---|---|---|
| **Expected (GVD)** | 30 | 20 | 0 | 0 |
| **Predicted** | 50 | 0 | 0 | 0 |

### 4.2 Confusion matrix (rows = expected, cols = predicted)

| ↓ Expected \ Predicted → | HIGH | MEDIUM | LOW | null |
|---|---|---|---|---|
| HIGH | **30** ✅ | 0 | 0 | 0 |
| MEDIUM | 20 ❌ | 0 | 0 | 0 |
| LOW | 0 | 0 | 0 | 0 |
| null | 0 | 0 | 0 | 0 |

### 4.3 Diagnostic finding — the discriminator does not discriminate

Across all 50 CVCs, **`valid_pillar_ratio = 1.0`** universally. All 50 CVCs have all 24 questions answered and all 6 pillars valid; `all_age_components_present = True` universally. The candidate rule collapses to a single branch (HIGH) for the entire corpus.

**Consequence:** the candidate `valid_pillar_ratio ≥ 0.83 / ≥ 1.0` split cannot distinguish HIGH from MEDIUM within the GVD corpus because the corpus contains no partial-response cases. The rule is technically well-formed but **operationally indistinguishable** on the certified fixtures.

### 4.4 Sample of mismatches (first 5 of 20)

| CVC | `valid_pillar_ratio` | `all_age_present` | Expected | Predicted |
|---|---|---|---|---|
| CVC_003 | 1.00 | True | MEDIUM | HIGH |
| CVC_004 | 1.00 | True | MEDIUM | HIGH |
| CVC_008 | 1.00 | True | MEDIUM | HIGH |
| CVC_009 | 1.00 | True | MEDIUM | HIGH |
| CVC_013 | 1.00 | True | MEDIUM | HIGH |

Full row-level detail: `/tmp/r01/replay_detail.json` (ephemeral artefact, not committed).

### 4.5 Root cause (structural, not tuning)

The candidate rule uses **response completeness** (`valid_pillar_ratio`, `all_age_components_present`) as the sole HIGH-vs-MEDIUM discriminator. GVD's HIGH-vs-MEDIUM split is orthogonal to response completeness in this corpus — all 50 CVCs are fully populated. The discriminator must be sourced from a **different empirical axis** (see §7 AC review items).

---

## 5. G04 readiness state rule — results

### 5.1 Distribution

| | READY_001 (Low) | READY_002 (Medium) | READY_003 (High) | READY_004 (Exceptional) |
|---|---|---|---|---|
| **Expected (GVD)** | 5 | 35 | 5 | 5 |
| **Predicted** | 40 | 5 | 0 | 5 |

### 5.2 Confusion matrix

| ↓ Expected \ Predicted → | READY_001 | READY_002 | READY_003 | READY_004 |
|---|---|---|---|---|
| READY_001 | **5** ✅ | 0 | 0 | 0 |
| READY_002 | 35 ❌ | 0 | 0 | 0 |
| READY_003 | 0 | 5 ❌ | 0 | 0 |
| READY_004 | 0 | 0 | 0 | **5** ✅ |

READY_001 (5/5 correct) and READY_004 (5/5 correct) match at the extremes; READY_002 (0/35) and READY_003 (0/5) are misclassified downward by one band.

### 5.3 Per-dim-band pattern distribution across the 50 CVCs

| Dim-band pattern (Awareness, Willingness, Openness, Accountability, Capacity) | Count |
|---|---|
| Low, Low, Low, Low, Low | 28 |
| Low, Low, Low, Medium, Low | 6 |
| High, High, High, High, High | 5 |
| Medium, Medium, Medium, Medium, Medium | 4 |
| Low, Low, Low, Low, Medium | 3 |
| Medium, Low, Low, Medium, Low | 2 |
| Low, Low, Low, Medium, Medium | 1 |
| Medium, Medium, Medium, Medium, High | 1 |

**Total distinct patterns:** 8.

### 5.4 Diagnostic finding — the dim-band ≥75 threshold is too high for the GVD response range

Under the current `Q_Normalized = ((Q_Score - 1) / 6) × 100` formula (assumes 1-to-7 scale), a Q_Score of `7` → 100, `6` → 83.3, `5` → 66.7 (**Medium**), `4` → 50 (**Medium** boundary), `3` → 33.3 (**Low**), `2` → 16.7 (**Low**), `1` → 0 (**Low**).

The certified `expected_attr_store` values in GVD show many **Medium** ATTR bands even where per-dim weighted average lands in **Low** (< 50). This suggests one or more of the following, which **only AC can adjudicate** (this report does not resolve):

1. GVD response scale intent differs from the Q_Normalized formula's assumed scale (e.g., 1-to-5 rather than 1-to-7), so band thresholds `≥75 / 50-74 / < 50` are being evaluated against a truncated numeric range.
2. The dim's actual scoring uses a different formula (e.g., excludes some contributing questions, applies band-inflation).
3. The candidate readiness state classifier (§2.2) is at the wrong grain (state should not fall to READY_001 merely because ≥3 dim scores are `< 50`).

**Consequence:** with 28/50 CVCs computing to 5×Low dim bands (which classifier maps to READY_001) but GVD certifying READY_002, the candidate rule is **systematically biased low**.

### 5.5 Sample of mismatches (first 5 of 40)

| CVC | Dim bands | Expected | Predicted |
|---|---|---|---|
| CVC_001 | Low, Low, Low, Low, Low | READY_002 | READY_001 |
| CVC_002 | Low, Low, Low, Low, Low | READY_002 | READY_001 |
| CVC_003 | Low, Low, Low, Low, Low | READY_002 | READY_001 |
| CVC_004 | Low, Low, Low, Low, Low | READY_002 | READY_001 |
| CVC_005 | Low, Low, Low, Medium, Low | READY_002 | READY_001 |

### 5.6 Positive signals

- **READY_001 recall = 5/5 (100%).** All 5 Low-outcome cases correctly classified.
- **READY_004 recall = 5/5 (100%).** All 5 Exceptional cases have all 5 dims at High; classifier fires correctly.
- The extremes are stable; the failure is in the middle bands.

---

## 6. Baseline verification

Test baseline before and after the replay: **167 passed / 38 strict xfailed** — no regression.
No files under `/backend/v3/config/` were written or mutated.
No manifest entries created.
No engine activation.
Replay artefact (`/tmp/r01/replay_detail.json`) is ephemeral; not committed to the codebase.

---

## 7. AC review items (mismatch dispositions)

Per instruction: *any mismatch becomes a documented AC review item, not an implementation change.* The following items are surfaced for explicit AC ruling before G03/G04 can be certified.

### AI-R01-01 — G03 discriminator axis is wrong (P0)
- **Description:** Response-completeness (`valid_pillar_ratio`) is uniform across 50 CVCs and therefore cannot split HIGH from MEDIUM. The certified 30-HIGH / 20-MEDIUM pattern must be driven by a **different empirical axis**.
- **Candidate axes for AC consideration (this report does not select):**
  - (a) Minimum pillar status among the 6 pillars (`min_pillar_status`).
  - (b) Contradiction firing count above a threshold.
  - (c) ATTR band spread (variance / entropy of the 13 ATTR bands).
  - (d) Presence of `INSUFFICIENT_INFORMATION` in any per-pillar status.
  - (e) A composite of `overall_ffq_score` band + valid_pillar_ratio.
  - (f) Something else entirely (e.g., follow-up enrichment metric — see GAP_AGE_004).
- **AC decision required:** Select discriminator axis (or axes) → re-express G03 candidate rule → schedule re-run of R01 (as R01') on the new candidate.
- **Governance note:** This is an axis-selection decision, not a threshold-tuning decision. It rescopes G03.

### AI-R01-02 — G03 rule under-detects MEDIUM (P0)
- **Description:** Zero MEDIUM predictions across the whole corpus. Recall for MEDIUM = 0/20.
- **Coupling:** Same root cause as AI-R01-01; resolution shares the discriminator selection.

### AI-R01-03 — G04 dim-band thresholds mis-calibrated for GVD range (P0)
- **Description:** 28/50 CVCs classify all 5 dims as Low under the ≥75 / 50-74 / <50 candidate; GVD expects most of these to be READY_002 Medium. Candidate state classifier maps 5×Low → READY_001, which conflicts with GVD 35× READY_002.
- **Candidate resolutions for AC consideration:**
  - (a) Confirm response-scale assumption (Q_Normalized formula denominator).
  - (b) Adjust per-dim band thresholds (e.g., ≥60 → High, 40-59 → Medium, <40 → Low) — **would need to be a certified AC decision, not tuning**.
  - (c) Redefine READY_001 classifier ("≥3 dims Low" is too aggressive; e.g., require all 5 dims Low).
  - (d) Composite score-based classifier rather than dim-band-count classifier (e.g., weighted mean of dim scores).
- **AC decision required:** Confirm which axis is off (formula, thresholds, or classifier logic) → re-express G04 candidate → re-run R01.

### AI-R01-04 — G04 READY_003 misclassified to READY_002 (P1)
- **Description:** All 5 expected READY_003 cases are predicted READY_002. Their dim-band pattern is `Medium, Medium, Medium, Medium, High` (1 case) or is otherwise not qualifying under the "≥3 dims High AND 0 dims Low" clause.
- **Candidate resolutions:**
  - (a) Relax READY_003 threshold to "≥2 dims High AND 0 dims Low".
  - (b) Add a composite condition (e.g., mean dim score ≥ 65).
- **Coupling:** Likely resolved as a side effect of AI-R01-03 axis correction.

### AI-R01-05 — Structural signal that all-populated corpus limits R01 (advisory)
- **Description:** GVD has no partial-response CVCs. G03's `null` branch (very-partial evidence, ratio < 0.5) and LOW branch (structurally partial) cannot be validated against the current corpus.
- **AC decision required:** Extend GVD (couple with R05) to add sparse-response CVCs → then re-validate the null/LOW branches.

### AI-R01-06 — Baseline preservation confirmed (informational)
- **Description:** No test regression, no config write, no manifest change during the R01 execution.
- **Status:** No action required. Recorded for governance audit trail.

---

## 8. What R01 did **NOT** do (constraint attestation)

- Did **not** alter any candidate threshold.
- Did **not** move any file into `/backend/v3/config/`.
- Did **not** register any manifest entry.
- Did **not** activate any engine.
- Did **not** modify existing code paths.
- Did **not** create a new engine, config, or draft (this report is a **report**, not a spec).
- Did **not** infer a new discriminator or re-tune to fit GVD.

---

## 9. Verdict & next AC ruling required

| G03 (confidence) | G04 (readiness) |
|---|---|
| **FAIL** — candidate rule cannot distinguish HIGH from MEDIUM on the certified corpus | **FAIL** — candidate rule under-predicts by one band across ~80% of cases |

**Neither candidate is certified.** Both are returned to AC with:
- **AI-R01-01, AI-R01-02** — G03 requires a new discriminator axis (AC selects; recovery agent does not).
- **AI-R01-03, AI-R01-04** — G04 requires resolution of formula/threshold/classifier grain (AC decides).
- **AI-R01-05** — GVD extension advisable (couples with R05).

**Follow-up gate:** R01' — re-execute this validation report against AC's revised G03/G04 candidates once ruled. The pipeline harness in §3 is reusable; only the predictor functions change.

**Effect on activation order:** `financial_age_confidence_rule_v1` and `readiness_composite_rule_v1` **do not enter Phase 2 readiness** on R01 alone. They now require:
1. AC ruling on AI-R01-01/02/03/04.
2. R01' pass.
3. Then the 8-step atomic activation loop.

**All other residuals remain pending** (R03–R10) as previously ordered.

---

## 10. Files produced / touched

- **Produced:** `/app/memory/recovery_drafts/r01_empirical_validation_report_v1.draft.md` (this file).
- **Touched (updated):** `/app/memory/recovery_drafts/_ac_decisions_ledger.md` — R01 marked with outcome + AC review items.
- **Ephemeral (not committed):** `/tmp/r01/replay_detail.json` — 50-row detail; regeneratable from GVD.

FROZEN STATE preserved. Baseline **167 passed / 38 strict xfailed** unchanged.

---

## 11. Cross-references

- `_cross_artifact_gaps.md#g03-shared-confidence-model`; `_cross_artifact_gaps.md#g04-numeric-threshold-certification`.
- `_ac_decisions_ledger.md#g03`, `#g04`, `#r01`.
- `readiness_composite_rule_v1.draft.json §composite_states` (candidate thresholds).
- `readiness_composite_rule_v1.spot_audit.md §2, §4` (recovered derivations and gaps).
- `financial_age_confidence_rule_v1.draft.json` (candidate confidence rule).
- `financial_age_confidence_rule_v1.spot_audit.md §3, §4` (candidate thresholds; empirical validation path).
- `/app/backend/v3/services/scoring_pipeline.py §compute_overall_ffq` (source of `valid_pillar_count / total_pillar_count`).
- `/app/backend/v3/config/rules_engine.json §readiness_rules` (dim definitions and band thresholds).
