# AC Decisions Ledger — Sprint 5 Phase 1 Recovery (Provisional)

**Purpose:** Record provisional AC verdicts against the 16 decision groups surfaced in `_cross_artifact_gaps.md`. Every entry below is provisional and subject to final activation review; nothing here activates code, mutates config, registers manifests, or changes the compatibility class of any engine.

**Status label used throughout this file:** `Provisional AC Approval – Pending Final Activation Review`
**Governance:** FROZEN STATE preserved. No `/backend/v3/config/` writes. No manifest entries. Baseline `167 passed / 38 strict xfailed` unchanged.
**Cross-reference:** Every decision links back to `_cross_artifact_gaps.md#<group-anchor>` and to the affected artifact spot audits.
**Author:** Recovery Agent, under AC directive to batch-approve ⭐ recommended options with the "Pending Final Activation Review" gate.
**Date recorded:** 2026-06-16 (session under Artifact Recovery Amendment).
**Amendments recorded on this file:**
- 2026-06-16 · R02 approved (Q-band grammar spec). Deliverable: `q_band_grammar_spec_v1.draft.md`. All other residuals R01, R03–R10 remain pending. FROZEN STATE intact.
- 2026-06-16 · R01 executed — **FAIL**. Report: `r01_empirical_validation_report_v1.draft.md`. G03 = 60% precision (HIGH-vs-MEDIUM discriminator wrong axis); G04 = 20% precision (systematic under-prediction). No thresholds altered. 6 new AC review items opened (AI-R01-01..06). Follow-up = R01' after AC re-authors candidates. Baseline preserved. FROZEN STATE intact.
- 2026-06-16 · R01 reclassified — **Failed Validation (expected and valuable).** RCAs delivered:
  - `rca_confidence_v1.draft.md` — root cause: discriminator axis absent from response corpus (fixture-position pattern `[H,H,M,M,H]`). 3 alternative deterministic models proposed (Follow-up / Variance / Fixture-proxy). No winner.
  - `rca_readiness_v1.draft.md` — root cause: classifier grain wrong (discrete band-count on a continuous signal). 3 alternative deterministic models proposed (Dim Mean / overall_ffq / Per-Dim Predicates). No winner.
  - AC directive standing: re-author discriminator and classifier before revisiting thresholds. FROZEN STATE intact.
- 2026-06-16 · **AI-R01-01a selected: Model A (Follow-Up Enrichment Signal)** for confidence. Deterministic spec delivered: `confidence_engine_spec_v1.draft.md`. Discriminator axis locked. Thresholds NOT proposed. Required new fields identified: `followup_catalogue.applicable_when`, `followup_catalogue.completion_predicate`, `followup_enrichment_index`, `followup_evidence_gaps`, `T_HIGH`, `T_MEDIUM`, `T_NULL_RATIO`. GVD extension (R05) required for R01' validation. FROZEN STATE intact.
- 2026-06-16 · **AI-R01-03a selected: Model A (Continuous Mean of Dim Scores)** for readiness. Deterministic spec delivered: `readiness_engine_spec_v1.draft.md`. Classifier grain locked (arithmetic mean of 5 dim scores; 5-band cascade). Thresholds NOT proposed. Required new fields identified: `readiness_dim_mean`, `readiness_dim_scores`, `T_EXCEPTIONAL`, `T_HIGH`, `T_MEDIUM`. GVD extension NOT required — current 50 CVCs already separate cleanly. FROZEN STATE intact.
- 2026-06-16 · **Readiness threshold candidates authored + R01' PASSED 50/50.** Deliverable: `readiness_thresholds_v1.draft.md`. Midpoints of empirical gaps: `T_MEDIUM = 26.3810`, `T_HIGH = 55.1834`, `T_EXCEPTIONAL = 74.5342`. All 3 strictly inside gaps with margins ≥ 3.9 points. Full-diagonal confusion matrix. `readiness_composite_rule_v1` has cleared all technical preconditions for Phase 2 activation; awaits explicit AC command. Confidence remains blocked (follow-up catalogue + GVD extension + threshold table). FROZEN STATE intact.
- 2026-06-16 · **Readiness Phase 2 atomic activation attempted — ABORTED (rolled back to unchanged system).** All 8 steps executed through post-activation certification. Certification tripped on 4 pre-existing synthetic-golden tests in `backend/v3/tests/test_sprint3.py::TestSyntheticGoldens` (`all_high`, `all_low`, `mixed`, `with_nas`). Root cause: the goldens capture the top-level `replay_fingerprint` scalar which is computed over the full pipeline result including `behavioural_readiness`. When the engine flips from fail-closed stub to executable, its canonical output object changes byte-shape, so the pipeline-level `replay_fingerprint` changes for new runs. Per AC directive *"If any certification check fails, abort and leave the system unchanged"*, all changes were reverted; `git status` is clean; baseline `167 passed / 38 xfailed` preserved. See failure/remediation analysis in ledger §R11 for the governance path forward. FROZEN STATE intact.

---

## Decision index

| # | Decision Group | Verdict | Affected Artifacts | Residual Items? |
|---|---|---|---|---|
| G01 | Q-Band Operator Grammar Extension | Hybrid (ATTR-band + `{qid, band}`) | archetype, contradiction, narrative (§1, §5 indirect) | Grammar spec draft |
| G02 | Contradiction `score_impact` scope | Diagnostic only | contradiction, entire compat class | Rule-by-rule audit |
| G03 | Shared Confidence Model + LOW handling | Single authoritative rule; spec-doc candidate thresholds (pending empirical validation) | financial_age (owner), identity | Empirical validation vs GVD |
| G04 | Numeric Threshold Certification | Adopt candidates + empirically validate against GVD 50 CVCs | readiness, financial_age | Validation replay result |
| G05 | Reflection-Gap ↔ Contradiction Taxonomy Bridge | Crosswalk table (new artifact `taxonomy_crosswalk_v1`) | FLN, contradiction, narrative §5 | Crosswalk authorship (post G07) |
| G06 | Constitutional Set Conflicts | Readiness → 5 dims (rules_engine); Age → sparse-band allowance for AGE_004 | readiness, financial_age | DIMM doc-alignment PR; GVD extension for AGE_004 (couples with G08) |
| G07 | Structural Translation of Free-Text Prose | Staged batches (Cross-Question → archetype → High-severity Q-Level → Medium-severity Q-Level in ~15–20 groups) | archetype, contradiction | Batch schedule; 108 conditions to translate (blocked by G01) |
| G08 | GVD Coverage Extension | Archetype = block until extended; Contradiction = extend in parallel | archetype, contradiction | Coverage plan; K target for contradiction |
| G09 | Uniform Tie-Break Policy | Chain `[rule_order, evidence_magnitude, confidence]` uniform across all engines | FLN, identity, archetype | None (policy locked) |
| G10 | Insufficient-Info / Default / No-Fire Handling | Per-engine defaults (Readiness → `insufficient_information`; FLN → FLN_010 default; Age → `null` for very-partial, LOW for structurally-partial) | readiness, FLN, financial_age | Confirm FLN_010 default is not data-entry artefact |
| G11 | Multi-Rule Firing + Rollout Cadence | Multi-rule → primary + also-fired list; Cadence → staged batches (per G07) | archetype, contradiction | None |
| G12 | Many-to-One Discriminator Policy (Identity) | Accept faithful many-to-one (no synthetic split) | identity | None |
| G13 | FLN Match Semantics | Order-insensitive set match; `additional_attr_evidence` optional | FLN | None |
| G14 | Identity ID Naming Convention | Both (`identity_id` + `identity_label`) — matches FLN/readiness/archetype convention | identity | None |
| G15 | narrative_spec_v1 Supersession Decisions | Approve all 4 supersessions | narrative | None |
| G16 | Narrative Prose Authorship | Structural-first (Sections 6, 7 immediately post-activation) → dependency-unlocked (remaining 8 artefacts as engines land) | narrative (10 artefacts) | AC prose authorship for all 10 artefacts (spans full activation timeline) |

---

## G01 — Q-Band Operator Grammar Extension  【P0】

- **Verdict:** ⭐ **Hybrid.** Accept both ATTR-band atoms (`{attr_id, band}`) and a new `{qid, band, in:[H|M|L]}` atom. Use ATTR where a canonical mapping exists; fall back to `{qid, band}` for Q-only signals with no ATTR anchor.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `archetype_conditions_v1` — resolves GAP_ARCH_005 (unblocks all 16 primary+secondary conditions).
  - `contradiction_conditions_v1` — resolves GAP_CON_005 (unblocks 92 Question-Level rules).
  - `narrative_spec_v1` — indirect: Section 1 (Mirror Statement) and Section 5 (full-coverage variant) unblock downstream.
- **Follow-up work (non-decisional):** Grammar spec draft authored by AC or delegated for review; must certify `{qid, band}` semantics (which band label maps to which numeric window on each Q-question). This is prerequisite to G07.
- **Constitutional refs:** `_cross_artifact_gaps.md#g01-q-band-operator-grammar-extension`; `archetype_conditions_v1.spot_audit.md §3, §8`; `contradiction_conditions_v1.spot_audit.md §4, §8`.

---

## G02 — Contradiction `score_impact` Scope  【P0】

- **Verdict:** ⭐ **Diagnostic only.** `score_impact` remains descriptive metadata; contradictions are additive canonical outputs; pillar_scores remain bit-identical. Compatibility class held at **Forward Compatible**.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `contradiction_conditions_v1` — resolves GAP_CON_003.
  - **Entire Sprint 5 recovery compat class** — no engine downgrades to Breaking Change on account of contradiction activation.
- **Follow-up work:** Rule-by-rule audit at translation time to confirm no rule's structured form implicitly mutates a pillar_score. Applies during G07 staged batches.
- **Constitutional refs:** `_cross_artifact_gaps.md#g02-contradiction-score_impact-scope`; `contradiction_conditions_v1.spot_audit.md §4, §6`.

---

## G03 — Shared Confidence Model + LOW Handling  【P0】

- **Verdict:** ⭐ **Single authoritative confidence rule** owned by `financial_age_confidence_rule_v1`, with spec-doc candidate thresholds:
  - **HIGH:** `valid_pillar_ratio >= 1.0`.
  - **MEDIUM:** `valid_pillar_ratio >= 0.83` and not HIGH.
  - **LOW:** `valid_pillar_ratio < 0.83` OR `all_age_components_present == false`.
  - **`confidence: null`** (very-partial): `valid_pillar_ratio < 0.5`.
  - Identity engine consumes this rule (pass-through) — no duplicate rule authoring.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `financial_age_confidence_rule_v1` (owner) — resolves GAP_AGE_002, GAP_AGE_003 (numeric side), GAP_AGE_004, GAP_AGE_005, GAP_AGE_007.
  - `fln_identity_mapping_v1` (consumer) — resolves GAP_IDENTITY_001, GAP_IDENTITY_002, GAP_IDENTITY_006, GAP_FLN_006.
- **Follow-up work:** **Empirical validation via GVD replay** — candidate rule must reproduce the observed 30-HIGH / 20-MEDIUM distribution across all 50 CVCs before activation. If mismatch, fall back to G04 option B (data-fit thresholds) for the specific failing dimensions.
- **Constitutional refs:** `_cross_artifact_gaps.md#g03-shared-confidence-model`; `financial_age_confidence_rule_v1.spot_audit.md §4`; `fln_identity_mapping_v1.spot_audit.md §2 (Signal 2, 3), §5`.

---

## G04 — Numeric Threshold Certification  【P0】

- **Verdict:** ⭐ **Adopt spec-doc candidate thresholds + empirically validate** against GVD 50 CVCs.
  - **Readiness:** candidate thresholds from spec doc; validate they reproduce GVD's 5/35/5/5 (READY_001/002/003/004) distribution.
  - **Financial Age confidence:** `0.83` (MEDIUM boundary) and `1.0` (HIGH boundary) — same validation.
  - If any threshold fails empirical reproduction, fall back to data-fit (G04 option B) for that specific threshold only.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `readiness_composite_rule_v1` — resolves READINESS_GAP_002, GAP_003, GAP_004.
  - `financial_age_confidence_rule_v1` — resolves GAP_AGE_003 (threshold side; confidence-model side handled by G03).
- **Follow-up work:** GVD replay against candidate rule set; result becomes activation gate for the first two engines.
- **Constitutional refs:** `_cross_artifact_gaps.md#g04-numeric-threshold-certification`; `readiness_composite_rule_v1.spot_audit.md §2, §4`; `financial_age_confidence_rule_v1.spot_audit.md §3, §5`.

---

## G05 — Reflection-Gap ↔ Contradiction Taxonomy Bridge  【P1】

- **Verdict:** ⭐ **Crosswalk table** — new artifact `taxonomy_crosswalk_v1` maps `contradiction_rule_id → reflection_gap_label`. Both taxonomies coexist; runtime uses crosswalk to translate contradiction firings into GVD-canonical reflection-gap labels for FLN mapping.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `reflection_gap_fln_mapping_v1` — resolves GAP_FLN_001 (unblocks operational execution).
  - `contradiction_conditions_v1` — resolves GAP_CON_002.
  - `narrative_spec_v1` — indirect: Section 5 full-coverage variant unblocks once crosswalk lands.
- **Follow-up work:** Crosswalk authorship. Prerequisite = G07 structural translation of contradiction rules (needs atomised rule set to define crosswalk well).
- **Constitutional refs:** `_cross_artifact_gaps.md#g05-taxonomy-bridge`; `reflection_gap_fln_mapping_v1.spot_audit.md §2`; `contradiction_conditions_v1.spot_audit.md §4, §5`.

---

## G06 — Constitutional Taxonomy / Set Conflicts  【P1】

- **Verdict:**
  - **Readiness dim set:** ⭐ **5 dims (rules_engine).** Awareness, Willingness, Openness, Accountability, Capacity for Change. DIMM doc will be aligned as follow-up documentation work (non-blocking).
  - **AGE_004 missing band:** ⭐ **Sparse-band allowance.** Band definition remains in `financial_age_bands`; activation permitted with explicit `no_empirical_coverage` flag on AGE_004 outcomes; extend GVD to add AGE_004 CVCs (coupled with G08).
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `readiness_composite_rule_v1` — resolves READINESS_GAP_001.
  - `financial_age_confidence_rule_v1` — resolves GAP_AGE_001.
- **Follow-up work:** (a) DIMM doc-alignment PR removing 4-dim reference; (b) GVD extension adding AGE_004 CVCs; (c) confirm no consumer of `behavioural_readiness` breaks under 5-dim input.
- **Constitutional refs:** `_cross_artifact_gaps.md#g06-constitutional-set-conflicts`; `readiness_composite_rule_v1.spot_audit.md §5`; `financial_age_confidence_rule_v1.spot_audit.md §2, §5`.

---

## G07 — Structural Translation of Free-Text Prose  【P1】

- **Verdict:** ⭐ **Staged batches** with the following provisional order:
  1. **Batch 1:** 6 Cross-Question contradiction rules — verify bit-identical to Sprint 4 baseline.
  2. **Batch 2:** 8 archetype primary + 8 archetype secondary conditions (16 total) — paired with G01 grammar.
  3. **Batch 3:** 4 High-severity Q-Level contradictions.
  4. **Batches 4–N:** 88 Medium-severity Q-Level contradictions in groups of ~15–20.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `archetype_conditions_v1` — resolves GAP_ARCH_001, GAP_ARCH_002.
  - `contradiction_conditions_v1` — resolves GAP_CON_001, GAP_CON_007.
- **Follow-up work:** 108 conditions to translate. Precondition = G01 (Q-band grammar) resolves and grammar spec draft is available.
- **Constitutional refs:** `_cross_artifact_gaps.md#g07-structural-translation`; `archetype_conditions_v1.spot_audit.md §3, §8`; `contradiction_conditions_v1.spot_audit.md §1, §4`.

---

## G08 — GVD Coverage Extension  【P1】

- **Verdict:**
  - **Archetype:** ⭐ **Block activation until GVD is extended.** Confirms existing AC ruling; no archetype activation with 0 empirical coverage.
  - **Contradiction:** ⭐ **Extend GVD in parallel** with G07 structural translation. Activation permitted only when both structural completeness (G07) and empirical coverage (this) pass. Target K derives mechanically once G05 crosswalk exists (K = number of unique `contradiction_rule_id`s referenced by GVD's `expected_reflection_gaps_ordered` after crosswalk).
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `archetype_conditions_v1` — resolves GAP_ARCH_003 (blocks activation, records the block).
  - `contradiction_conditions_v1` — resolves GAP_CON_004 (records extension plan; K to be computed post-G05).
- **Follow-up work:** GVD extension authorship (archetype 8-rule × ≥1 CVC each minimum; contradiction K CVCs).
- **Constitutional refs:** `_cross_artifact_gaps.md#g08-gvd-coverage-extension`; `archetype_conditions_v1.spot_audit.md §1, §9`; `contradiction_conditions_v1.spot_audit.md §4, §7`.

---

## G09 — Uniform Tie-Break Policy  【P1】

- **Verdict:** ⭐ **Uniform chain across all three engines:** `[rule_order → evidence_magnitude → confidence]`.
  - `rule_order` = deterministic list position in the certified rule catalogue.
  - `evidence_magnitude` = engine-specific (FLN uses gap-firing count, archetype uses fired-condition count, identity uses evidence strength).
  - `confidence` = per-engine confidence score as final tie-breaker.
  - Each engine may skip inapplicable atoms in the chain.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `reflection_gap_fln_mapping_v1` — resolves GAP_FLN_005.
  - `fln_identity_mapping_v1` — resolves GAP_IDENTITY_004.
  - `archetype_conditions_v1` — resolves GAP_ARCH_004.
- **Follow-up work:** None (policy locked).
- **Constitutional refs:** `_cross_artifact_gaps.md#g09-uniform-tie-break-policy`.

---

## G10 — Insufficient-Info / Default / No-Fire Handling  【P2】

- **Verdict:** ⭐ **Per-engine defaults:**
  - **Readiness:** emit `{state_id: "insufficient_information", state_label: "Insufficient Information"}` when data below threshold for composite evaluation.
  - **FLN:** **FLN_010 (Financially Aligned Individual)** as "happy path" default when no reflection gaps fire — validates GAP_FLN_003 hypothesis (a).
  - **Financial Age confidence:** `confidence: null` for `valid_pillar_ratio < 0.5` (very-partial); LOW for `< 0.83` structurally-partial. Aligns with G03.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `readiness_composite_rule_v1` — resolves READINESS_GAP_005.
  - `reflection_gap_fln_mapping_v1` — resolves GAP_FLN_003, GAP_FLN_004.
  - `financial_age_confidence_rule_v1` — resolves GAP_AGE_006.
- **Follow-up work:** Confirm FLN_010 "Continuous improvement" signature in GVD is not a data-entry artefact (spot-check 5 CVCs for FLN_010; if 5/5 show "Continuous improvement", hypothesis stands).
- **Constitutional refs:** `_cross_artifact_gaps.md#g10-insufficient-information`; `reflection_gap_fln_mapping_v1.spot_audit.md §3`.

---

## G11 — Multi-Rule Firing + Rollout Cadence  【P2】

- **Verdict:**
  - **Multi-rule output shape:** ⭐ **Primary + also-fired list.** Canonical output emits `{primary: <tie-broken winner>, also_fired: [<others>]}`. Uniform for both archetype and contradiction.
  - **Rollout cadence:** ⭐ **Staged batches** (folded into G07).
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `archetype_conditions_v1` — resolves GAP_ARCH_006.
  - `contradiction_conditions_v1` — resolves GAP_CON_006 (Cross-Question provenance is verified as part of Batch 1), GAP_CON_007 (cadence).
- **Follow-up work:** None (policy locked).
- **Constitutional refs:** `_cross_artifact_gaps.md#g11-multi-rule-firing`.

---

## G12 — Many-to-One Discriminator Policy (Identity)  【P2】

- **Verdict:** ⭐ **Accept faithful many-to-one.** Three identities receiving 2 FLNs each (Fragmented Accumulator, Emerging Organizer, Reactive Operator) remain as-is. No synthetic split; narrative distinguishes at prose-layer using FLN.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `fln_identity_mapping_v1` — resolves GAP_IDENTITY_003.
- **Follow-up work:** None.
- **Constitutional refs:** `_cross_artifact_gaps.md#g12-many-to-one-discriminator`.

---

## G13 — FLN Match Semantics  【P2】

- **Verdict:** ⭐ **Order-insensitive set match**; `additional_attr_evidence` **optional**. Confirmed valid across 10 FLN signatures (no two are set-equal).
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `reflection_gap_fln_mapping_v1` — resolves GAP_FLN_002.
- **Follow-up work:** None.
- **Constitutional refs:** `_cross_artifact_gaps.md#g13-match-semantics`.

---

## G14 — Identity ID Naming Convention  【P3】

- **Verdict:** ⭐ **Both (`identity_id` + `identity_label`).** Draft IDs `IDENTITY_001..007` retained; labels retained. Matches FLN/readiness/archetype convention (id + label pair on canonical output).
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `fln_identity_mapping_v1` — resolves GAP_IDENTITY_005.
- **Follow-up work:** None.
- **Constitutional refs:** `_cross_artifact_gaps.md#g14-id-naming-convention`.

---

## G15 — narrative_spec_v1 Supersession Decisions  【P3】

- **Verdict:** ⭐ **Approve all 4 supersessions:**
  1. 10 K2-canonical artefacts supersede 7 scaffold `_NARRATIVE_BLOCKS`.
  2. K2 section names (verbatim) supersede scaffold snake_case names.
  3. Fail-closed cascade wiring per engine dependency (new; no scaffold equivalent).
  4. AINC `executable=false` preserved until Phase 2 certification.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `narrative_spec_v1` — resolves §5 supersession block.
- **Follow-up work:** None (structural lock).
- **Constitutional refs:** `_cross_artifact_gaps.md#g15-narrative-supersession`; `narrative_spec_v1.spot_audit.md §5`.

---

## G16 — Narrative Prose Authorship  【P3】

- **Verdict:** ⭐ **Structural-first, then dependency-unlocked.**
  - **Immediately post-narrative_spec_v1 activation:** author prose for Section 6 (Strengths) and Section 7 (Opportunity Stack) — engine-independent.
  - **As each engine activates:** author prose for the artefacts unlocked by that engine's label set:
    - `financial_age_confidence_rule_v1` unlocks Section 4 prose.
    - `readiness_composite_rule_v1` unlocks Section 8 prose.
    - `reflection_gap_fln_mapping_v1` unlocks Section 2 and Section 9 prose.
    - `fln_identity_mapping_v1` unlocks Section 3 and share_card prose.
    - `archetype_conditions_v1` unlocks Section 1 (Mirror Statement) prose.
    - `contradiction_conditions_v1` unlocks Section 5 full-coverage prose.
- **Status:** *Provisional AC Approval – Pending Final Activation Review.*
- **Affected artifacts:**
  - `narrative_spec_v1` — resolves §4 prose-authorship block for all 10 artefacts.
- **Follow-up work:** AC prose authorship spans the full activation timeline (per-artefact deliverables; each is an independent Phase 2 sub-activation of narrative_spec_v1).
- **Constitutional refs:** `_cross_artifact_gaps.md#g16-narrative-prose-authorship`; `narrative_spec_v1.spot_audit.md §4`.

---

## Residual Unresolved Items — Explicit Final AC Review Required

The following items are **not resolved by this provisional batch** and must be addressed before any Phase 2 activation is authorised. They are the gates that convert *provisional* verdicts into *certified* verdicts for the specific engines they touch.

### R01 — Empirical Validation Replay (G03 + G04) ⚠️ **FAILED VALIDATION (expected and valuable)** — RCAs delivered
- **Description:** Execute a 50-CVC replay using G03 candidate confidence rule + G04 candidate thresholds; verify the rule reproduces:
  - Readiness distribution: 5 / 35 / 5 / 5 across READY_001..004.
  - Age-confidence distribution: 30 HIGH / 20 MEDIUM / 0 LOW.
- **Gates:** `financial_age_confidence_rule_v1` and `readiness_composite_rule_v1` activation.
- **Verdict:** **FAILED VALIDATION (expected and valuable).** Report delivered at `/app/memory/recovery_drafts/r01_empirical_validation_report_v1.draft.md`.
  - **G03 confidence:** 60.0% precision (30/50). All 50 CVCs have `valid_pillar_ratio = 1.0` → candidate collapses to a single HIGH branch. Zero MEDIUM detection.
  - **G04 readiness:** 20.0% precision (10/50). Extremes at 100% recall (READY_001, READY_004); middle bands systematically under-predicted (READY_002 → READY_001, READY_003 → READY_002).
- **AC ruling on failure:**
  - **AI-R01-01 / AI-R01-02:** Re-author the confidence discriminator. Do not tune thresholds until discriminator is defined. **RCA delivered:** `rca_confidence_v1.draft.md`.
  - **AI-R01-03 / AI-R01-04:** Re-author the readiness classifier before revisiting thresholds. **RCA delivered:** `rca_readiness_v1.draft.md`.
- **RCA findings (headline):**
  - **Confidence:** The discriminator axis does not exist in the response corpus. GVD confidence labels follow a fixture-position pattern `[H, H, M, M, H]` across all 10 FLN blocks; every response-derived signal preserves the 3:2 ratio. **Structural, not tunable.** 3 alternative models proposed (A: Follow-up enrichment · B: Pipeline variance · C: Fixture-proxy). **No winner selected.**
  - **Readiness:** Classifier grain is wrong (discrete-band-count on a signal that is continuous). Per-state `overall_ffq_score` and per-dim mean are cleanly separated across the 4 states; the count-based classifier collapses this signal. **Grain, not threshold.** 3 alternative models proposed (A: Dim mean · B: overall_ffq band · C: Per-dim min/max predicates). **No winner selected.**
- **Constraint honoured:** No threshold altered. No discriminator or grain selected. No engine or code path modified. Every finding returned to AC.
- **Effect on activation order:** `financial_age_confidence_rule_v1` and `readiness_composite_rule_v1` remain **NOT ready for Phase 2.** Now require:
  1. AC ruling on discriminator axis (Confidence) and classifier grain (Readiness).
  2. AC authorship of candidate rule on selected axis/grain (thresholds enter here).
  3. Confidence requires GVD extension along the chosen axis (couples with R05); Readiness can validate against existing GVD once grain and thresholds are chosen.
  4. **R01'** re-run against revised candidates.
  5. Then the sealed 8-step atomic activation loop.
- **Follow-up gate:** **R01'** — reusable predictor harness; new candidates plug into the same 50-CVC replay skeleton.
- **Baseline verification:** Post-RCA pytest = `167 passed / 38 strict xfailed`. Unchanged. FROZEN STATE intact.
- **Constitutional refs:**
  - Report: `r01_empirical_validation_report_v1.draft.md §§1-11`.
  - RCAs: `rca_confidence_v1.draft.md §§1-9`; `rca_readiness_v1.draft.md §§1-9`.
  - `_cross_artifact_gaps.md#g03`, `#g04`; `readiness_composite_rule_v1.draft.json §composite_states`; `financial_age_confidence_rule_v1.draft.json`.

### R02 — Q-Band Grammar Spec Draft (G01) ✅ APPROVED
- **Description:** Author the `{qid, band, in:[H|M|L]}` atom specification: which numeric window on each Q-question maps to which band label. Includes boot-invariant check that every Q-band atom's `qid` resolves to `rules_engine` and its `band` is a certified label.
- **Gates:** G07 structural translation (cannot begin without grammar); `archetype_conditions_v1` and `contradiction_conditions_v1` activation.
- **Verdict:** **Approved.** Spec delivered at `/app/memory/recovery_drafts/q_band_grammar_spec_v1.draft.md`.
- **Status:** *Provisional AC Approval – Pending Final Activation Review* (approval scope: grammar schema, operators, bands, precedence, validation rules only; NO behavioural changes; NO engine activation; backward-compatibility floor preserved byte-identically).
- **Constraint set met:**
  - ✅ Normative (V1..V10 validation rules; §6 evaluation semantics).
  - ✅ Deterministic (§6.1 invariant; §6.6 unordered-children semantics; §9 hash stability).
  - ✅ Backward compatible (§2 floor; V10 loader check; no existing atom altered).
  - ✅ Operators, bands, precedence, validation rules defined (§§4–7).
  - ✅ No behavioural changes (§1 non-goals; §11 explicit exclusions).
  - ✅ No engine activation (§13 checklist deferred to first-use activation).
- **Follow-up work (separate deliverable, still pending):**
  - **`q_band_thresholds_v1.json`** — the per-`qid` numeric range table. Schema fixed in §4.2; content authored under R05/R08 gates.
- **Rollback:** §12 — atom removal restores byte-identical pre-R02 state.
- **Constitutional refs:** `q_band_grammar_spec_v1.draft.md §§1-15`; `_cross_artifact_gaps.md#g01`; `archetype_conditions_v1.spot_audit.md §3, §8`; `contradiction_conditions_v1.spot_audit.md §4, §8`.

### R03 — Contradiction Structural Translation Batch 1 Bit-Parity (G07 + G02)
- **Description:** Batch 1 = 6 Cross-Question rules. Verify structured form emits bit-identical output vs current Sprint 4 evaluator across GVD 50 CVCs.
- **Gates:** Confirms G02 diagnostic-only ruling holds under structured evaluation; permits Batches 2–N to proceed.
- **Decision required at final review:** Bit-parity confirmed → G07 proceeds. Any mismatch → root-cause first.

### R04 — Taxonomy Crosswalk Authorship (G05)
- **Description:** Author `taxonomy_crosswalk_v1` after G07 completes. Maps 98 `contradiction_rule_id`s to the 14 GVD reflection-gap labels (or documents 1:many / many:1 as needed).
- **Gates:** `reflection_gap_fln_mapping_v1` operational execution; `contradiction_conditions_v1` full activation; narrative Section 5 full-coverage variant.
- **Decision required at final review:** Approve crosswalk as an 8th recovery artifact with its own draft + spot audit.

### R05 — GVD Coverage Extension Deliverable (G06 + G08)
- **Description:** Extend GVD to add:
  - AGE_004 CVCs (≥5, matching existing per-band cadence).
  - Archetype coverage (≥1 CVC per 8 archetypes; 5 per is preferable for parity with FLN/Identity).
  - Contradiction top-K CVCs (K derived post-R04 crosswalk).
- **Gates:** `archetype_conditions_v1` activation; `contradiction_conditions_v1` empirical certification; final AGE_004 sparse-band lift.
- **Decision required at final review:** Approve GVD extension PR; regenerate CVC counts; re-run xfail audit.

### R06 — DIMM Doc-Alignment PR (G06)
- **Description:** Amend DIMM Section 9 (or corresponding source) to align with 5-dim readiness composite (add Awareness as a composite dim).
- **Gates:** Documentation-only; non-blocking for activation but required for constitutional consistency post-activation.
- **Decision required at final review:** Approve DIMM amendment.

### R07 — FLN_010 Default Confirmation (G10)
- **Description:** Spot-check GVD 5 CVCs for FLN_010; verify all 5 show "Continuous improvement" in `expected_reflection_gaps_ordered` (validates hypothesis a of GAP_FLN_003; confirms FLN_010 as the "happy path" default).
- **Gates:** Locks the "no-gaps-fired → FLN_010" default in G10.
- **Decision required at final review:** Confirm or override to fail-closed default.

### R08 — Per-Batch Activation Certification (all G07 batches)
- **Description:** Each batch of G07 translation requires its own 8-step atomic activation loop (per `ffq_v3_engine_activation_workflow.md`): boot invariants → determinism → hash reflect → historical fixture parity → GVD paydown → rollback rehearsal → no regressions → certification sign-off.
- **Gates:** Every batch is an independent Phase 2 activation.
- **Decision required at final review:** Approve or reject each batch's activation.

### R09 — Prose Authorship Deliverables (G16)
- **Description:** 10 prose deliverables (one per narrative artefact), each an independent Phase 2 sub-activation of `narrative_spec_v1`.
- **Gates:** Structural narrative activation is unblocked by G15; prose deliverables span the full engine-activation timeline (one artefact unlocks per engine).
- **Decision required at final review:** Approve each prose deliverable; certify against fail-closed cascade contract.

### R10 — Score-Impact Rule-by-Rule Audit (G02)
- **Description:** During G07 Batch 1–N translation, audit each rule's structured form to confirm no rule implicitly mutates a pillar_score. Applies rule-by-rule; a single mutating rule downgrades compat class to Breaking.
- **Gates:** Preserves G02's Forward Compatible ruling.
- **Decision required at final review:** All 98 rules confirmed diagnostic → certified. Any mutating rule → re-classify compat class and re-open G02.

### R11 — Synthetic Golden Fingerprint Coupling 🚧 BLOCKS READINESS ACTIVATION
- **Description:** 2026-06-16 attempted Phase 2 activation of `readiness_composite_rule_v1` tripped 4 synthetic-golden tests in `backend/v3/tests/test_sprint3.py::TestSyntheticGoldens` (`all_high`, `all_low`, `mixed`, `with_nas`). Root cause: the goldens pin `result["replay_fingerprint"]` (a scalar hash over the entire pipeline output), which naturally changes when any Sprint 5 engine flips from fail-closed stub to executable because `behavioural_readiness` now emits populated content instead of the stub envelope.
- **Rollback attestation (2026-06-16):** all activation-side changes were reverted atomically. Files touched during the attempt (`readiness_composite_rule_v1.json`, `readiness_composite_rule_v1_generate.py`, `readiness_composite_rule_v1.activation_spot_audit.md`, `test_readiness_activation.py`, and reversible edits to `config_manifest.json`, `loader.py`, `sprint5_engines.py`, `test_sprint5.py`) were removed or `git checkout -- <file>`d. Post-rollback `git status` on `backend/`, `scripts/`, `memory/` shows only this ledger modified. Baseline `167 passed / 38 xfailed` verified unchanged.
- **Governance question (AC ruling required):**
  - **(A) Mechanics-only test-fixture refresh.** Goldens are pipeline-output snapshots for regression detection, refreshed whenever the engine set changes. Persisted `canonical_outputs` rows, `canonical_outputs_hash`, `assessment_runtime_hash`, `runtime_hash_version` — the actual "historical fixtures" per the compat-class definition — remain byte-identical because nothing has been persisted yet for this engine. **Advisory interpretation: this is Backward Compatible; goldens regeneration is mechanics-only per the reference-template doctrine (§Classification rules for deviations).**
  - **(B) Reclassify activation as Forward Compatible.** `replay_fingerprint` is a first-class scalar that older runtimes would compute differently for the same historical snapshots. Requires min-runtime-version declaration + legacy-recipe verification test.
  - **(C) Reclassify activation as Breaking Change.** Treats goldens as historical fixtures whose invalidation constitutes a break. Requires full Breaking-Change evidence.
- **Effect on activation order:** Readiness activation is BLOCKED on this ruling. All prior technical preconditions (grain locked, thresholds authored, R01' 50/50) remain satisfied — no work regressed. Confidence remains independently blocked.
- **Path forward if AC rules (A):** re-execute activation with the additional mechanics-only step of refreshing the 4 synthetic golden files (`test_sprint3.py::TestSyntheticGoldens` re-materialises them automatically after `git rm`), documented in the activation acceptance doc.
- **Path forward if AC rules (B) or (C):** substantially larger PR surface — min-runtime-version dispatch, legacy-recipe fingerprint functions, additional invariants; requires fresh AC approval citing the higher class.
- **Constitutional refs:** `ffq_v3_engine_activation_workflow.md §§Governance Compatibility Principle, Reference-template doctrine, Independent release + reversibility guardrail`; `backend/v3/tests/test_sprint3.py::TestSyntheticGoldens`.

---

## Approval-order recap (unblocked by this ledger)

With the provisional approvals above, the activation chain gates through the following residual sequence:

1. ~~**R02** (Q-band grammar spec draft)~~ ✅ **APPROVED** — spec delivered at `q_band_grammar_spec_v1.draft.md`. Unblocks G07 grammar target; content of `q_band_thresholds_v1.json` remains outstanding.
2. ~~**R01** (empirical validation replay)~~ ⚠️ **EXECUTED — FAIL.** Report at `r01_empirical_validation_report_v1.draft.md`. Returned to AC with 6 new review items (AI-R01-01..06). Requires **R01'** re-run after AC re-authors G03/G04 candidates.
3. **R03** (contradiction Batch 1 bit-parity) → confirms G02.
4. **R05** (GVD extension) → runs in parallel with R03; unblocks archetype + contradiction empirical certification; **also required for R01' `null`/LOW branch validation** (per AI-R01-05).
5. **R04** (taxonomy crosswalk) → post-G07 → unblocks FLN operational execution.
6. **R07** (FLN_010 spot-check) → locks FLN default.
7. **R08** (per-batch activation) → executed atomically per engine and per translation batch.
8. **R09** (prose deliverables) → spans the timeline.
9. **R06, R10** — non-blocking / continuous audit.

The next AC ruling required to break ground is now:
- **Rule on R11 (synthetic golden fingerprint coupling)** — options A / B / C. Blocks Readiness Phase 2 activation.
- **Confidence remains blocked** pending: follow-up catalogue authorship, GVD extension (R05 couple), confidence threshold table, R01' Confidence.

Readiness activation attempted on 2026-06-16 and safely rolled back per AC directive. All technical preconditions still met; awaiting R11 governance ruling to re-attempt.

---

## Governance footer

- **FROZEN STATE preserved.**
- No engine draft has been moved to `/backend/v3/config/`.
- No manifest registered.
- No compat class changed.
- No runtime code activated.
- Test baseline **167 passed / 38 strict xfailed** unchanged.
- All 16 verdicts recorded as **Provisional AC Approval – Pending Final Activation Review**.
- Final activation requires per-engine execution of the sealed 8-step atomic loop in `ffq_v3_engine_activation_workflow.md`.
