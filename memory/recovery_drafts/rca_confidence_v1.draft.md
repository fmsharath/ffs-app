# RCA — Confidence Discriminator (AI-R01-01 / AI-R01-02)

**Status:** Root-cause analysis. Deliverable-only. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/rca_confidence_v1.draft.md`
**Executed under:** AC ruling on AI-R01-01/AI-R01-02 — *re-author the confidence discriminator; do not tune thresholds until discriminator is defined.*
**Scope:** Root-cause of R01 G03 confidence-rule failure. Produces 3 alternative deterministic discriminator models. **No winner selected.**
**Governance:** FROZEN STATE preserved. No `/backend/v3/config/` writes. No manifest changes. No engine activation. Baseline **167 passed / 38 xfailed** unchanged.

---

## 1. Failure recap

R01 candidate rule = `valid_pillar_ratio ≥ 1.0 → HIGH`, `≥ 0.83 → MEDIUM`, else `LOW`.
Corpus: 50 GVD CVCs. Result: 30/50 match (60%). All 50 CVCs have `valid_pillar_ratio = 1.0` → rule collapses to a single HIGH branch. Zero MEDIUM detection.

---

## 2. Root-cause finding — the discriminator axis does not exist in the response corpus

### 2.1 Positional structure of the GVD confidence labels

Across all 10 FLN 5-CVC blocks, the confidence labels follow a **perfectly deterministic position pattern**:

| Position in FLN block | Category | Title suffix | Confidence |
|---|---|---|---|
| 1 | Baseline | "Baseline pattern" | HIGH |
| 2 | Behavioural Variant | "Wealth/income variation" | HIGH |
| 3 | Boundary Case | "Boundary-adjacent variant" | MEDIUM |
| 4 | Behavioural Variant | "Mixed-strength variant" | MEDIUM |
| 5 | Extreme Guardrail | "Extreme / negative guardrail variant" | HIGH |

This holds for **all 10 FLNs / 50 CVCs, without exception**. Pattern shape: `[H, H, M, M, H]`.

### 2.2 Response-derived signals do NOT discriminate

Empirical measurement across the 50 CVCs of every pipeline-derived signal available:

| Signal | HIGH (n=30) | MEDIUM (n=20) | Discriminates? |
|---|---|---|---|
| `valid_pillar_ratio` | 1.00 (all) | 1.00 (all) | ❌ |
| `overall_ffq_score` mean | 48.7 | 47.0 | ❌ overlap |
| `pillar_min` mean | 35.1 | 35.8 | ❌ |
| `pillar_max` mean | 63.1 | 57.1 | ❌ overlap |
| `pillar_range` mean | 28.0 | 21.3 | ❌ overlap |
| `pillar_mean` | 48.7 | 47.0 | ❌ |
| `reflection_gap_count` histogram | {2:24, 3:6} | {2:16, 3:4} | ❌ same shape |
| `financial_age` distribution | AGE_001:3, 002:18, 003:6, 005:3 | AGE_001:2, 002:12, 003:4, 005:2 | ❌ preserves 3:2 ratio |
| `readiness` distribution | READY_001:3, 002:21, 003:3, 004:3 | READY_001:2, 002:14, 003:2, 004:2 | ❌ preserves 3:2 ratio |
| `primary_fln` distribution | 3 per FLN | 2 per FLN | ❌ preserves 3:2 ratio |

**Every measured axis preserves the 3:2 ratio within the group.** No response-derived quantity separates HIGH from MEDIUM.

### 2.3 Correlated axis is *fixture-authorial*, not response-derived

Category correlates cleanly with confidence:

| Category | HIGH | MEDIUM |
|---|---|---|
| Baseline | 10 | 0 |
| Extreme Guardrail | 10 | 0 |
| Boundary Case | 0 | 10 |
| Behavioural Variant | 10 | 10 (split by title) |

Category is a **test-authoring annotation** ("this CVC exists to validate the archetype boundary" vs "this CVC exists as the canonical exemplar"). It is not present in a live assessment payload; the runtime has no equivalent field.

### 2.4 Root cause statement

**The GVD `confidence` label encodes the CVC-authoring intent, not a signal derivable from a live response snapshot.** Any deterministic rule operating on the certified pipeline outputs will fail to reproduce the observed 3:2 split because the discriminating variable is not present in the response corpus.

The failure of R01 G03 is therefore **structural, not tunable**. Threshold adjustment on any pipeline-derived axis will not improve precision materially. AC must decide whether:
- (α) confidence is meant to be response-derivable → GVD must be extended with response variance that induces a signal, OR
- (β) confidence is intended as an authoring annotation → the runtime confidence label must be derived from a different mechanism (e.g., follow-up enrichment presence, ATTR band-boundary distance, or explicit fixture policy).

---

## 3. Alternative deterministic models (no recommendation)

Per AC directive, three alternative models are enumerated. Each is deterministic, engine-implementable, and produces `{HIGH, MEDIUM, LOW, null}` from a completed assessment snapshot. **No winner is selected.** AC selects the discriminator axis first; thresholds follow.

### Model A — Follow-Up Enrichment Signal

**Axis:** presence and count of follow-up responses beyond the base 24-question snapshot.

**Rule shape (illustrative — thresholds pending post-selection):**
```
IF valid_pillar_ratio < 0.5                          → confidence: null
ELIF followup_response_count >= T_HIGH               → HIGH
ELIF followup_response_count >= T_MEDIUM             → MEDIUM
ELSE                                                 → LOW
```

**Rationale:** Follow-up questions in Sprint 3+ elicit *evidence enrichment*. More follow-up responses = more corroborating evidence = higher confidence in the derived canonical outputs. The rule is response-only, deterministic, and available in the pipeline via `question_engine`/`followup_store`.

**Preconditions to validate empirically:**
- GVD must be extended with follow-up response snapshots that vary by CVC.
- Current GVD only records `input_responses` for the 24 base Qs; follow-up presence is undocumented in the fixture.

**Ambiguities the AC would need to resolve:**
- What counts as a "meaningful" follow-up (any response vs non-null vs non-`I prefer not to say`)?
- Is the count over all questions or gated to a specific question set (e.g., primary_fln contributing questions)?
- What is `T_HIGH` / `T_MEDIUM`?

### Model B — Pipeline Signal Variance (Response-Consistency)

**Axis:** variance / entropy across pipeline outputs (per-pillar scores, per-ATTR bands).

**Rule shape (illustrative):**
```
IF valid_pillar_ratio < 0.5                          → confidence: null
ELIF pillar_range <= T_TIGHT AND attr_boundary_count <= T_LOW
                                                     → HIGH
ELIF pillar_range <= T_LOOSE OR attr_boundary_count > T_LOW
                                                     → MEDIUM
ELSE                                                 → LOW
```

Where:
- `pillar_range` = `max(pillar_score) - min(pillar_score)` across the 6 pillars.
- `attr_boundary_count` = number of ATTR values whose score is within a certified `boundary_delta` of a High/Medium or Medium/Low threshold.

**Rationale:** A tight, coherent set of pillar scores + ATTR values clearly inside their bands = HIGH confidence. Wide dispersion or many band-boundary ATTRs = lower confidence.

**Preconditions to validate empirically:**
- GVD is currently response-invariant along this axis for the HIGH/MEDIUM split (pillar_range mean HIGH=28.0 vs MEDIUM=21.3 → overlaps by ~60% by inspection). GVD would need CVCs deliberately authored on both sides of these axes.

**Ambiguities the AC would need to resolve:**
- Which signal is authoritative (`pillar_range`, `attr_boundary_count`, or a weighted composite)?
- Should the axis be normalised (0..1) or use raw quantities?
- Define `boundary_delta` per band.

### Model C — Explicit Fixture Policy (Non-Signal-Derived)

**Axis:** a runtime-computable proxy for the fixture-authored category signal identified in §2.3.

**Rule shape (illustrative):**
```
IF valid_pillar_ratio < 0.5                          → confidence: null
ELIF <"canonical exemplar" heuristic>                → HIGH
ELIF <"boundary-adjacent" heuristic>                 → MEDIUM
ELSE                                                 → LOW
```

Where the heuristics operationalise the fixture authorial signal by response-only proxies. Candidate proxies:
- **C.1 Distance-to-nearest-other-archetype** — for each CVC, compute distance in ATTR-band space from the resolved FLN's *centroid* to the *nearest other FLN's centroid*. Small distance = boundary-adjacent = MEDIUM. Large distance = canonical exemplar = HIGH.
- **C.2 Rule-firing coverage** — HIGH = every rule that would participate in the resolved FLN's signature fires; MEDIUM = at least one rule in the signature fails to fire but the FLN still resolves via tie-break/default.
- **C.3 Extremity marker** — HIGH = any ATTR at extreme end of its band (top decile); MEDIUM = all ATTRs mid-band.

**Rationale:** Preserves the intent behind the authored `category` field by translating it into a purely response-derived, deterministic signal available at runtime.

**Preconditions to validate empirically:**
- Requires reference ATTR-band centroids per FLN (constitutional artifact — currently absent).
- Requires certified `boundary_delta` per ATTR (absent).

**Ambiguities the AC would need to resolve:**
- Which proxy (C.1 / C.2 / C.3 / composite)?
- If centroids required, AC must certify a centroid table.
- Whether MEDIUM is a "step down from HIGH" or a distinct semantic class.

---

## 4. Comparison matrix (Models A / B / C)

| Dimension | Model A: Follow-up | Model B: Variance | Model C: Fixture-proxy |
|---|---|---|---|
| Response-only derivable | ✅ | ✅ | ✅ (with cert. tables) |
| Fits current GVD | ❌ (needs GVD ext.) | ❌ (overlapping in current data) | ❌ (needs centroids) |
| Constitutional anchor exists | Partial (`followup_store`) | Full (pipeline emits both signals) | Partial (FLN catalogue exists; centroids do not) |
| Complexity | Low | Medium | High |
| Compatibility class implication | Forward Compatible | Forward Compatible | Forward Compatible + new constitutional artifact |
| Preserves GVD 30-HIGH / 20-MEDIUM split | Only if GVD extended | Only if GVD extended | Only if GVD extended AND centroids certified |
| Runtime cost | O(1) | O(pillars + attrs) | O(FLN × ATTRs) |

**No winner is proposed. All three models are viable candidates.** The blocker upstream of any winner is the AC ruling on the discriminator axis (Model A axis / Model B axis / Model C axis).

---

## 5. Preconditions for R01' (Confidence)

Regardless of chosen model, the following must precede R01' re-execution for confidence:

1. **AC selects the discriminator axis** (A / B / C or a novel option).
2. **GVD extension.** Current GVD is response-invariant on all measured axes for the HIGH/MEDIUM split. R01' cannot validate any candidate rule without GVD CVCs that vary along the chosen axis. Couples with R05.
3. **AC authors the candidate rule** (thresholds enter here — after axis is chosen).
4. **Empirical replay** using the R01 harness (§3 of R01 report; harness is reusable, only predictor changes).

---

## 6. What this RCA does NOT do

- Does **not** select a discriminator axis.
- Does **not** propose threshold values.
- Does **not** amend GVD.
- Does **not** modify any engine or code path.
- Does **not** rescope G03 beyond documenting the axis-selection prerequisite.

---

## 7. AC decisions required before R01' can run

| ID | Decision | Blocks |
|---|---|---|
| AI-R01-01a | Select discriminator axis (Model A / B / C / other) | R01' confidence pass |
| AI-R01-01b | Author candidate rule on selected axis (thresholds may enter here) | R01' confidence pass |
| AI-R01-01c | Extend GVD to vary along the chosen axis (couples with R05) | R01' confidence validation |
| AI-R01-02 | Confirm 20-MEDIUM count is retained after GVD extension (or ruled acceptable to change) | R01' confidence acceptance |

---

## 8. Files produced

- `/app/memory/recovery_drafts/rca_confidence_v1.draft.md` (this file).

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. Baseline **167 passed / 38 xfailed** unchanged.

---

## 9. Cross-references

- `_ac_decisions_ledger.md#g03`, `#r01`.
- `r01_empirical_validation_report_v1.draft.md §§4, 7`.
- `financial_age_confidence_rule_v1.spot_audit.md §3, §4`.
- `fln_identity_mapping_v1.spot_audit.md §2 (Signal 2, 3)`.
- `/app/backend/v3/services/scoring_pipeline.py` (source of `overall_ffq_score`, `valid_pillar_ratio`, per-pillar signals).
- `/app/backend/v3/services/question_engine.py`, `followup_store.py` (referenced by Model A).
- `/app/backend/v3/config/rules_engine.json §financial_age_rules` (referenced by all models via age components).
