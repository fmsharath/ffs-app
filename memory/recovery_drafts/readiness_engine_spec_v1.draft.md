# Readiness Engine Spec v1 (Draft) — Model A: Continuous Mean of Dim Scores

**Status:** Deterministic specification draft. Classifier grain locked. **Thresholds NOT proposed.** **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/readiness_engine_spec_v1.draft.md`
**Executed under:** AC ruling on AI-R01-03a — *Select Model A (Continuous Mean of Dim Scores).*
**Scope:** Fixes the deterministic computation of `readiness_state ∈ {READY_001, READY_002, READY_003, READY_004, insufficient_information}` from a completed assessment snapshot. Preserves per-dim constitutional semantics; adds a single aggregate step. Threshold values remain a separate downstream AC deliverable.
**Constraint honoured:** No thresholds. No implementation. No manifest changes. No engine activation. FROZEN STATE preserved. Baseline **167 passed / 38 xfailed** unchanged.

---

## 1. Classifier grain (locked)

The readiness state is derived from a **continuous scalar aggregate** — the arithmetic mean of the five per-dim scores — mapped into four non-overlapping bands. The discrete band-count classifier (candidate B in the readiness draft) is **rejected** per RCA §2.

**Retained (unchanged from constitutional sources):**
- Per-dim ATTR set (5 dims per G06 ruling): Awareness, Willingness, Openness, Accountability, Capacity for Change.
- Per-dim scoring formula from `rules_engine.readiness_rules[*].calculation` (weighted average of `Q_Normalized` across each dim's `contributing_questions`).

**Removed:**
- Per-dim discrete band assignment (`≥75 High / 50-74 Medium / <50 Low`) is no longer used as a classifier input. Per-dim scores are consumed as continuous quantities.
- The `≥3 dims Low` and `≥3 dims High AND 0 dims Low` count-based predicates are retired.

**Note:** the per-dim band labels *may* still be surfaced as auxiliary metadata for narrative rendering (Section 8) but they are not the classifier grain.

---

## 2. Canonical field: `readiness_dim_mean`

### 2.1 Definition (normative)

`readiness_dim_mean` is a deterministic scalar derived from the five per-dim scores.

**Domain:** `[0.0, 100.0]` real, monotone-non-decreasing in per-dim scores.
**Emitter:** `readiness_composite_rule_v1` engine (per Sprint 5 Phase 2 activation).
**Persistence:** part of `canonical_outputs.readiness_evidence`, hash-covered by `canonical_outputs_hash`, immutable, append-only.

### 2.2 Formula (normative)

```
readiness_dim_mean = arithmetic_mean(
    dim_score[Awareness],
    dim_score[Willingness],
    dim_score[Openness],
    dim_score[Accountability],
    dim_score[Capacity_for_Change]
)
```

Where each `dim_score[X]` is computed **verbatim** per its `rules_engine.readiness_rules[X].calculation` — no change to per-dim math, no re-weighting, no re-normalisation.

**Determinism invariants:**
- Arithmetic mean is order-independent (associative + commutative over the 5 dim scores).
- No dim receives a preferential weight in this aggregate (equal-weight mean). Weighted mean is explicitly rejected in this spec — see §7.
- No response value influences the aggregate except through the per-dim scores (which are response-only and deterministic).

### 2.3 Related field: `readiness_dim_scores`

Ordered tuple `(dim_score[Awareness], dim_score[Willingness], dim_score[Openness], dim_score[Accountability], dim_score[Capacity_for_Change])`, order fixed as declared in `rules_engine.readiness_rules` (READY_RULE_001 → READY_RULE_005). Provided alongside `readiness_dim_mean` for downstream consumers (narrative Section 8, opportunity engine). Not used by the classifier itself; enrichment payload only.

---

## 3. Deterministic rule shape (normative; thresholds NOT set)

### 3.1 Rule structure

```
IF any dim_score IS NULL                             → readiness_state = insufficient_information
ELIF readiness_dim_mean >= T_EXCEPTIONAL             → readiness_state = READY_004
ELIF readiness_dim_mean >= T_HIGH                    → readiness_state = READY_003
ELIF readiness_dim_mean >= T_MEDIUM                  → readiness_state = READY_002
ELSE                                                 → readiness_state = READY_001
```

**Threshold slots (`T_EXCEPTIONAL`, `T_HIGH`, `T_MEDIUM`) are NOT set here.** Per AC directive, thresholds enter as a distinct, subsequent deliverable after this spec locks the grain.

**State ordering (constitutional):**
- `READY_004 Exceptional` > `READY_003 High` > `READY_002 Medium` > `READY_001 Low`. The cascade above respects this partial order.
- `insufficient_information` is disjoint from the four ordered states — not a "worse than Low" label, but a fail-closed sentinel.

### 3.2 `insufficient_information` semantics (per G10)

`insufficient_information` is emitted when **any** of the five dim scores is `NULL`. A dim score is `NULL` when the dim's `contributing_questions` are all missing/null (i.e., no evidence to compute a weighted mean). Partial dim evidence (some contributing questions answered, others not) still yields a numeric `dim_score` per the existing `calculation` — no change from Sprint 3 semantics.

**Rationale:** consistent with G10 per-engine default (Readiness → `insufficient_information` state).

### 3.3 Ordering & tie-break

The rule cascade in §3.1 evaluates top-to-bottom, first-matching wins. Threshold boundaries are strict `>=`. Per G09, the readiness engine emits exactly one state; ordered cascade is the tie-break primary.

### 3.4 Determinism invariant

For any fixed `(response_snapshot, threshold_table)` pair, `readiness_state` is bit-identical on every host.

---

## 4. Required data fields (new + reused)

### 4.1 New certified fields — must be added to constitutional sources

| Field | Owner | Storage / Emitter | Purpose |
|---|---|---|---|
| `readiness_dim_mean` | `readiness_composite_rule_v1` engine | Emitted into `canonical_outputs.readiness_evidence.readiness_dim_mean` | Scalar aggregate per §2.2. Hash-covered. |
| `readiness_dim_scores` | Same | Emitted into `canonical_outputs.readiness_evidence.readiness_dim_scores` | Auxiliary ordered tuple per §2.3. Hash-covered. |
| `T_EXCEPTIONAL`, `T_HIGH`, `T_MEDIUM` | Forthcoming threshold-table deliverable (AC authorship) | `rules_engine.json` §`readiness_state_rules` (new certified section — or extension of existing `readiness_rules`) | Threshold values. NOT SET IN THIS SPEC. |

### 4.2 Reused (unchanged) fields

| Field | Origin | Role in this spec |
|---|---|---|
| `dim_score[X]` per dim `X` | `rules_engine.readiness_rules[*].calculation` (Sprint 3+ pipeline) | Input to §2.2 mean. **Per-dim math unchanged.** |
| `readiness_rules[*].contributing_questions` | `rules_engine.json` | Governs `NULL` handling in §3.2. Unchanged. |
| Per-dim band labels (High/Medium/Low) | `readiness_rules[*].high_rule` / `medium_rule` / `low_rule` | Optionally surfaced as auxiliary narrative metadata. NOT consumed by classifier. |

### 4.3 Field-schema notes

- No new database collection required.
- No schema migration required for existing collections.
- `readiness_dim_mean` is a scalar; `readiness_dim_scores` is a fixed-length ordered tuple of 5 scalars. Both serialise as JSON primitives in the canonical output payload.

---

## 5. Wiring into the pipeline (normative, no implementation)

### 5.1 Emitter placement

`readiness_dim_mean` and `readiness_dim_scores` are emitted by the readiness engine (`readiness_composite_rule_v1`) as part of its Phase 2 activation. Order in the pipeline is **after** Sprint 3 per-dim score computation and **before** narrative Section 8.

### 5.2 Hash & write-once semantics

- `readiness_dim_mean` is a scalar; its byte contribution to `canonical_outputs_hash` follows the existing sorted-key JSON canonical serialisation (`runtime_hash.py`).
- `readiness_dim_scores` is a fixed-order tuple; order is declared in §2.3 and MUST NOT be sorted at serialisation (order carries semantic content: it is the READY_RULE_001..005 sequence).
- Both fields participate in the write-once invariant. Once persisted for an assessment, they may not be recomputed.

### 5.3 Consumer contracts

- Narrative Section 8 (Readiness) renders `readiness_state`; may reference `readiness_dim_mean` (numeric) and `readiness_dim_scores` (per-dim numerics) in prose. Prose authorship is a G16 downstream deliverable.
- Opportunity engine (Sprint 4) may consume `readiness_dim_scores` for prioritisation. Contract unchanged.
- `fln_identity_mapping_v1` does not consume readiness (readiness is downstream of identity in the pipeline order).

### 5.4 Fail-closed cascade compatibility

- If any of the five dim `contributing_questions` sets is unresolvable at runtime, engine returns `dependency_unmet:readiness_rules` — same convention as existing pre-activation stubs.
- If a `dim_score` computation yields NaN or a value outside `[0.0, 100.0]`, boot invariant fails at engine activation time.

---

## 6. Validation & governance

### 6.1 Boot invariants

Loader MUST verify at boot:

1. All 5 dim ATTRs (Awareness, Willingness, Openness, Accountability, Capacity_for_Change) have `readiness_rules` entries with populated `contributing_questions`.
2. `T_EXCEPTIONAL >= T_HIGH >= T_MEDIUM > 0.0` and all `<= 100.0` (once thresholds are authored; not enforced by this spec).
3. `readiness_dim_mean` computation on a fixture snapshot reproduces byte-identical output on two evaluators.
4. Cascade evaluation on the same snapshot reproduces byte-identical state on two evaluators.

### 6.2 R01' predictor stub (interface, no code)

Predictor signature (for the R01' replay harness — same skeleton as R01, only predictor changes):

```
predict_readiness_state(response_snapshot, thresholds) -> {READY_001|READY_002|READY_003|READY_004|insufficient_information}
```

Inputs are response-only; no timestamp, no environment. Predictor is a pure function.

### 6.3 GVD compatibility (no extension required)

Unlike Confidence RCA, GVD does **not** need to be extended for Readiness. The current 50 CVCs exhibit the following (from RCA §2.1):

| State | `readiness_dim_mean` observed range (mechanically computed from GVD input responses via existing dim math) |
|---|---|
| READY_001 | ~20 (min ~20, max ~25) |
| READY_002 | ~40 (min ~30, max ~50) |
| READY_003 | ~65 (min ~60, max ~70) |
| READY_004 | ~85 (min ~80, max ~90) |

The four ranges are non-overlapping. Any threshold triple `(T_MEDIUM, T_HIGH, T_EXCEPTIONAL)` placed within the observed gaps will reproduce the certified 5/35/5/5 distribution exactly. The forthcoming threshold-table deliverable can be validated directly against the existing GVD via R01'.

---

## 7. Design decisions embedded (explicit)

The following are **fixed** by this spec (not revisitable at threshold-table time):

- **Aggregate = arithmetic mean.** Not weighted mean, not median, not geometric mean. Rationale: equal-weight matches the constitutional intent that no dim is privileged over another; simplest deterministic aggregate; median discards magnitude information which is the whole point of §2.1's separation.
- **Aggregate arity = 5.** Locked by G06 (Awareness included). Not revisitable at threshold-table time.
- **Cascade order = fixed strict `>=`.** Boundaries are inclusive-below-exclusive-above via `>=` predicates. Not a `range` operator.
- **`NULL`-any-dim → `insufficient_information`.** Not "compute mean over available dims" — a NULL dim means the dim was not evaluable, so the state cannot be classified. Fail-closed.

---

## 8. What this spec does NOT do

- Does **not** propose values for `T_EXCEPTIONAL`, `T_HIGH`, `T_MEDIUM`.
- Does **not** amend `rules_engine.json` (still frozen).
- Does **not** modify any engine code.
- Does **not** activate `readiness_composite_rule_v1`.
- Does **not** revisit G06 dim-count decision (5 dims remains).
- Does **not** change per-dim scoring formula.
- Does **not** modify per-dim band labels (High/Medium/Low remain as `readiness_rules[*].{high|medium|low}_rule` for narrative metadata purposes only).

---

## 9. Preconditions for R01' (Readiness)

1. This spec locked (grain + aggregate + rule shape).
2. Threshold table authored (`T_EXCEPTIONAL`, `T_HIGH`, `T_MEDIUM`) — separate AC deliverable.
3. R01' predictor stub implemented against reusable harness.

**GVD extension is NOT a precondition** for readiness R01' — the current corpus already separates cleanly along the chosen grain (§6.3).

Once conditions 1–3 land, R01' can execute. Pass → Phase 2 readiness for `readiness_composite_rule_v1`.

---

## 10. Files produced

- `/app/memory/recovery_drafts/readiness_engine_spec_v1.draft.md` (this file).

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. No manifest entry. Baseline **167 passed / 38 xfailed** unchanged.

---

## 11. Cross-references

- `_ac_decisions_ledger.md#g04`, `#g06`, `#r01`.
- `rca_readiness_v1.draft.md §§2-3` (root cause + Model A rationale).
- `readiness_composite_rule_v1.draft.json §composite_states` (superseded classifier candidate).
- `readiness_composite_rule_v1.spot_audit.md §§2-4`.
- `q_band_grammar_spec_v1.draft.md` (grammar surface — not directly used by this spec since readiness rules do not use Q-band atoms).
- `/app/backend/v3/config/rules_engine.json §readiness_rules` (per-dim math — unchanged).
- `/app/backend/v3/services/scoring_pipeline.py` (per-dim score computation — unchanged).
