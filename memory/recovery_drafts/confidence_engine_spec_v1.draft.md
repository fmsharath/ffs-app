# Confidence Engine Spec v1 (Draft) — Model A: Follow-Up Enrichment Signal

**Status:** Deterministic specification draft. Discriminator axis locked. **Thresholds NOT proposed.** **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/confidence_engine_spec_v1.draft.md`
**Executed under:** AC ruling on AI-R01-01a — *Select Model A (Follow-Up Enrichment Signal).*
**Scope:** Fixes the deterministic computation of `confidence ∈ {HIGH, MEDIUM, LOW, null}` from a completed assessment snapshot using follow-up enrichment as the sole discriminator axis. Names the required data fields. Threshold values remain a separate downstream AC deliverable.
**Constraint honoured:** No thresholds. No implementation. No manifest changes. No engine activation. FROZEN STATE preserved. Baseline **167 passed / 38 xfailed** unchanged.

---

## 1. Discriminator axis (locked)

The confidence value emitted by `financial_age_confidence_rule_v1` (owner) and consumed by `fln_identity_mapping_v1` (per G03 provisional decision) is derived **solely** from the *follow-up enrichment signal* — a certified, response-only measure of how much post-primary evidence the respondent supplied.

**Rejected axes (per RCA):** `valid_pillar_ratio`, `overall_ffq_score`, `pillar_range`, `attr_boundary_count`, `contradiction_firing_count`. None discriminates HIGH from MEDIUM in the current corpus and none is retained as a discriminator; they may still appear as gating inputs (see §3.2) but they are not the axis.

---

## 2. Canonical field: `followup_enrichment_index`

### 2.1 Definition (normative)

`followup_enrichment_index` (FEI) is a deterministic scalar derived from the follow-up store for a single assessment.

**Domain:** `[0.0, 1.0]` real, monotone-non-decreasing in enrichment.
**Emitter:** Sprint 3+ pipeline (new certified emitter; see §4 for wiring).
**Persistence:** part of `canonical_outputs.confidence_evidence`, hash-covered by `canonical_outputs_hash`, immutable, append-only.

### 2.2 Formula (normative)

```
FEI = eligible_completed / eligible_available
```

Where:

- `eligible_available` = count of follow-up questions that are **applicable** to the respondent given their primary-response snapshot (each follow-up question in the certified follow-up catalogue declares an `applicable_when` predicate over primary responses; predicate is boolean-deterministic and Q-band-grammar compliant under `q_band_grammar_spec_v1`).
- `eligible_completed` = count of applicable follow-ups for which the respondent supplied a **non-null**, **non-skip** response (`signal_value` is not null and `signal_label` is not `"prefer_not_to_say"` and not `"skip"`).

**Determinism invariants:**
- Order of counting does not affect the result (set-cardinality operation).
- No response value influences the count except through the applicability predicate (which is response-only and deterministic).
- If `eligible_available == 0`, FEI is defined as `1.0` (vacuous max — see §3.3).

### 2.3 Related field: `followup_evidence_gaps`

Set of `question_id`s where `applicable == true` and `completed == false`. Provided alongside FEI for downstream consumers (narrative Section 4, advisor context). Not used by the confidence classifier itself; enrichment payload only.

---

## 3. Deterministic rule shape (normative; thresholds NOT set)

### 3.1 Rule structure

```
IF response_snapshot_is_incomplete                   → confidence = null
ELIF FEI  >= T_HIGH                                  → confidence = HIGH
ELIF FEI  >= T_MEDIUM                                → confidence = MEDIUM
ELSE                                                 → confidence = LOW
```

**Threshold slots (`T_HIGH`, `T_MEDIUM`) are NOT set here.** Per AC directive, thresholds enter as a distinct, subsequent deliverable after this spec locks the axis.

### 3.2 Response-completeness precondition (`response_snapshot_is_incomplete`)

The `null` branch is guarded by a completeness precondition — **not** a confidence discriminator, but a fail-closed gate.

**Definition (normative):**
```
response_snapshot_is_incomplete :=
    (valid_pillar_ratio < T_NULL_RATIO) OR
    (all_required_age_components_present == false)
```

Where `T_NULL_RATIO` is a separate threshold in the same forthcoming threshold table. `valid_pillar_ratio` and `all_required_age_components_present` are pre-existing Sprint-3 canonical outputs — no new emitter required.

**Semantic:** the `null` branch signals "not enough primary evidence to make any claim." It is disjoint from `LOW`, which signals "primary evidence present but enrichment low."

### 3.3 Vacuous max convention (§2.2)

When `eligible_available == 0`, FEI is `1.0` by convention. This handles the edge case where a respondent's primary snapshot triggers zero applicable follow-ups. The rule then evaluates on the T_HIGH / T_MEDIUM thresholds; whether such a respondent lands HIGH, MEDIUM, or LOW is entirely a function of the chosen thresholds (deferred). No downstream engine reads `eligible_available == 0` specially.

### 3.4 Ordering & tie-break

The rule cascade in §3.1 evaluates top-to-bottom, first-matching wins. No tie-break needed (thresholds are strict `>=` boundaries). Per G09, the confidence engine emits exactly one value; ordered cascade is the tie-break primary.

### 3.5 Determinism invariant

For any fixed `(response_snapshot, followup_snapshot, threshold_table)` triple, `confidence` is bit-identical on every host.

---

## 4. Required data fields (new + reused)

### 4.1 New certified fields — must be added to constitutional sources

| Field | Owner | Storage / Emitter | Purpose |
|---|---|---|---|
| `followup_catalogue.applicable_when` per follow-up question | `rules_engine.json` (new section `followup_rules` or extension of `question_engine` catalogue) | Static config | Boolean predicate over primary responses; determines whether the follow-up is `eligible_available` for this respondent. |
| `followup_catalogue.completion_predicate` per follow-up question | Same as above | Static config | Boolean predicate over the follow-up's `signal_value` / `signal_label`; determines whether the follow-up counts as `eligible_completed`. Provides normative interpretation of "skip", "prefer_not_to_say", "unanswered". |
| `followup_enrichment_index` | `financial_age_confidence_rule_v1` engine (per G03) | Emitted into `canonical_outputs.confidence_evidence.followup_enrichment_index` | Scalar FEI per §2.2. Hash-covered. |
| `followup_evidence_gaps` | Same | Emitted into `canonical_outputs.confidence_evidence.followup_evidence_gaps` | Auxiliary enrichment list per §2.3. Hash-covered. |
| `T_HIGH`, `T_MEDIUM`, `T_NULL_RATIO` | Forthcoming threshold-table deliverable (AC authorship) | `rules_engine.json` §`confidence_rules` (new certified section) | Threshold values. NOT SET IN THIS SPEC. |

### 4.2 Reused (unchanged) fields

| Field | Origin | Role in this spec |
|---|---|---|
| `valid_pillar_ratio` | Sprint 3 `compute_overall_ffq` | Consumed in §3.2 null-branch precondition. |
| `all_required_age_components_present` | Sprint 3 (derivable from `financial_age_rules.source_questions` + response snapshot) | Consumed in §3.2 null-branch precondition. |
| `v3_followup_responses` collection | Sprint 4 (`followup_store.FollowupResponse`) | Source of `signal_value` / `signal_label` for `eligible_completed` counting. **No storage schema change required.** |

### 4.3 Field-schema notes

- `applicable_when` predicate MUST be expressible under the certified atom grammar (existing atoms + `q_band_grammar_spec_v1`).
- `completion_predicate` MUST reference only fields of `FollowupResponse` (i.e., `signal_value`, `signal_label`) — no cross-follow-up references.
- No new database collection required. No schema migration required.

---

## 5. Wiring into the pipeline (normative, no implementation)

### 5.1 Emitter placement

`followup_enrichment_index` and `followup_evidence_gaps` are emitted by the confidence engine (`financial_age_confidence_rule_v1`) as part of its Phase 2 activation. Order in the pipeline is **after** Sprint 4 follow-up store finalisation and **before** narrative Section 4.

### 5.2 Hash & write-once semantics

- FEI is a scalar within `canonical_outputs`; its byte contribution to `canonical_outputs_hash` follows the existing sorted-key JSON canonical serialisation (`runtime_hash.py`).
- `followup_evidence_gaps` is a sorted list of `question_id` strings; sort order is lexicographic ASC. Deterministic across evaluators.
- Both fields participate in the write-once invariant. Once persisted for an assessment, they may not be recomputed.

### 5.3 Consumer contracts

- `fln_identity_mapping_v1` consumes `confidence` as a pass-through per G03 (single authoritative rule).
- Narrative Section 4 (Financial Age) may render FEI-derived prose (e.g., "your evidence is well-corroborated" for HIGH). Prose authorship is a G16 downstream deliverable.

### 5.4 Fail-closed cascade compatibility

- If `v3_followup_responses` collection is unavailable or partially loaded, the engine returns `dependency_unmet:followup_store` — same convention as existing pre-activation stubs. No `confidence` value emitted in that case.
- If `followup_catalogue.applicable_when` predicate references a `qid` not yet certified in `q_band_thresholds_v1.json`, boot invariant fails.

---

## 6. Validation & governance

### 6.1 Boot invariants

Loader MUST verify at boot:

1. Every follow-up question in `followup_catalogue` has both `applicable_when` and `completion_predicate` set.
2. `applicable_when` and `completion_predicate` each pass Q-band grammar validation (V1..V10 of `q_band_grammar_spec_v1`).
3. `T_HIGH >= T_MEDIUM > 0.0` and both `<= 1.0` (once thresholds are authored; not enforced by this spec).
4. FEI computation on a fixture snapshot reproduces byte-identical output on two evaluators.

### 6.2 R01' predictor stub (interface, no code)

Predictor signature (for the R01' replay harness — same skeleton as R01, only predictor changes):

```
predict_confidence(response_snapshot, followup_snapshot, thresholds) -> {HIGH|MEDIUM|LOW|null}
```

Inputs are all response-only; no timestamp, no environment. Predictor is a pure function.

### 6.3 GVD extension requirement (couples with R05)

Per the RCA finding, the current GVD contains **no follow-up snapshots**. R01' cannot execute against Model A on the current corpus. GVD extension is a hard precondition:

- Every CVC must be extended with a certified `followup_snapshot` field.
- The extended corpus must exhibit variance in FEI across CVCs — otherwise Model A degrades to the same "single-branch" pathology observed for `valid_pillar_ratio` in R01.
- Target distribution: FEI values across the extended 50-CVC corpus should reproduce the 30-HIGH / 20-MEDIUM split under the (forthcoming) threshold table.

**Consequence:** confidence engine cannot Phase-2 activate until GVD extension (R05) covers follow-up snapshots. This spec fixes the axis; R05 supplies the empirical corpus; the forthcoming threshold-table deliverable supplies the thresholds; R01' validates the trio.

---

## 7. What this spec does NOT do

- Does **not** propose values for `T_HIGH`, `T_MEDIUM`, `T_NULL_RATIO`.
- Does **not** author `applicable_when` or `completion_predicate` for any specific follow-up question.
- Does **not** amend `rules_engine.json` (still frozen).
- Does **not** modify any engine code.
- Does **not** activate `financial_age_confidence_rule_v1`.
- Does **not** re-scope G03 provisional decision (single authoritative rule owned by confidence engine, identity engine consumes).
- Does **not** modify the existing `followup_store.FollowupResponse` schema.

---

## 8. Preconditions for R01' (Confidence)

1. This spec locked (axis + FEI definition + rule shape).
2. Follow-up catalogue authored with `applicable_when` and `completion_predicate` per Q (AC-authored; separate deliverable).
3. GVD extended with follow-up snapshots (R05 couple).
4. Threshold table authored (`T_HIGH`, `T_MEDIUM`, `T_NULL_RATIO`) — separate AC deliverable.
5. R01' predictor stub implemented against reusable harness.

Once all five conditions land, R01' can execute. Pass → Phase 2 readiness for `financial_age_confidence_rule_v1`.

---

## 9. Files produced

- `/app/memory/recovery_drafts/confidence_engine_spec_v1.draft.md` (this file).

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. No manifest entry. Baseline **167 passed / 38 xfailed** unchanged.

---

## 10. Cross-references

- `_ac_decisions_ledger.md#g03`, `#r01`.
- `rca_confidence_v1.draft.md §§2-3` (root cause + Model A rationale).
- `q_band_grammar_spec_v1.draft.md §§3-7` (grammar surface for `applicable_when` / `completion_predicate`).
- `financial_age_confidence_rule_v1.spot_audit.md §§3-4` (confidence engine draft).
- `fln_identity_mapping_v1.spot_audit.md §2 (Signal 2, 3)` (identity engine's confidence consumer contract).
- `/app/backend/v3/services/followup_store.py` (`FollowupResponse` model — unchanged).
- `/app/backend/v3/config/rules_engine.json` (host for forthcoming `followup_rules` / `confidence_rules` sections).
- `/app/backend/v3/services/scoring_pipeline.py` (source of `valid_pillar_ratio`).
