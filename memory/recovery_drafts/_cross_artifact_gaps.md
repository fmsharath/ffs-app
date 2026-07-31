# Cross-Artifact Gap Ledger — Sprint 5 Phase 1 Recovery

**Purpose:** Group every gap surfaced across the 7 recovery spot audits by *shared AC decision* rather than by artifact, so a single ruling can unblock multiple engines.
**Scope:** All gaps from `narrative_spec_v1`, `readiness_composite_rule_v1`, `reflection_gap_fln_mapping_v1`, `fln_identity_mapping_v1`, `archetype_conditions_v1`, `financial_age_confidence_rule_v1`, `contradiction_conditions_v1`.
**Ordering:** Highest dependency impact first (how many engines / how much of the activation chain each decision unblocks).
**Governance:** FROZEN STATE preserved. This ledger informs AC decisions; it does not resolve them. No file has been placed under `/backend/v3/config/`. No manifest registered. Baseline 167 passed / 38 strict xfailed intact.

---

## Coverage matrix

| # | Group | Artifacts affected | Blocking | Priority |
|---|---|---|---|---|
| G01 | Q-Band Operator Grammar Extension | archetype, contradiction, (indirectly narrative §1/§5) | Yes | P0 |
| G02 | Contradiction score_impact scope | contradiction, (compatibility class of entire recovery) | Yes | P0 |
| G03 | Shared Confidence Model (High/Medium/Low + LOW handling) | financial_age (owner), identity, (downstream: narrative §4, §3) | Yes | P0 |
| G04 | Numeric Threshold Certification (state/band boundaries) | readiness, financial_age | Yes | P0 |
| G05 | Reflection-Gap ↔ Contradiction Taxonomy Bridge | FLN, contradiction, (narrative §5) | Yes | P1 |
| G06 | Constitutional Taxonomy / Set Conflicts (dim count, missing band) | readiness (4 vs 5 dims), financial_age (AGE_004 missing) | Yes | P1 |
| G07 | Structural Translation of Free-Text Prose → Atom Grammar | archetype (16 conditions), contradiction (92 Q-level rules) | Yes | P1 |
| G08 | GVD Coverage Extension | archetype (0 CVCs), contradiction (K unknown) | Yes | P1 |
| G09 | Uniform Tie-Break Policy | FLN, identity, archetype | Yes | P1 |
| G10 | Insufficient-Information / Default / No-Fire Handling | readiness, FLN (no-gaps fallback, FLN_010 default), financial_age | Yes | P2 |
| G11 | Multi-Rule Firing & Rollout Cadence | archetype, contradiction | No | P2 |
| G12 | Many-to-One Discriminator Policy (Identity) | identity | No | P2 |
| G13 | Match Semantics (Ordered vs Unordered) | FLN | Yes | P2 |
| G14 | ID Naming Convention | identity | No | P3 |
| G15 | narrative_spec_v1 Supersession Decisions | narrative | Yes | P3 |
| G16 | Narrative Prose Authorship (downstream slot) | narrative (10 artefacts) | Yes | P3 |

Contradiction with GVD (Signal) column intentionally omitted; see each group for empirical anchors.

---

## G01 — Q-Band Operator Grammar Extension  【P0】

**Affected artifacts**
- `archetype_conditions_v1` (GAP_ARCH_005)
- `contradiction_conditions_v1` (GAP_CON_005)
- Indirect: `narrative_spec_v1` (Section 1 Mirror Statement + Section 5 depend on downstream labels; Section 6 unaffected)

**Decision required**
The certified atom grammar supports `{qid, op, value}` (numeric). Many primary_conditions in the 8 archetype rules and 92 Q-Level contradictions reference *bands* on raw Q-scores (e.g., `High Q9/Q11/Q12`, `Low Q14/Q23`). Decide how the grammar accepts band-level references on Q-questions.

**Available options**
- **A — Extend grammar with `{qid, band, in:[H|M|L]}` atom.** New atom type. Requires certifying Qn→band thresholds.
- **B — Require Qn→ATTR mapping first.** Force all archetype/contradiction rules to translate to ATTR-band conditions using existing atom grammar. No grammar extension; adds a translation layer.
- **C — Hybrid.** Accept both ATTR-band atoms and a new `{qid, band}` atom; use ATTR where a canonical mapping exists, fall back to `{qid, band}` for Q-only signals.

**Recommended option** ⭐
- **C — Hybrid.** Preserves the ATTR-first design philosophy for artifacts that already have canonical mappings (readiness dims, age components) while unblocking archetype/contradiction rules that reference Q-questions with no ATTR anchor. Explicit `{qid, band}` atoms are structurally traceable to `rules_engine.json` prose and permit deterministic evaluation without inventing an ATTR.

**Impact if deferred**
- **BLOCKS archetype activation** (all 16 conditions across 8 rules cannot be structurally translated).
- **BLOCKS contradiction Q-Level activation** (92 of 98 rules — the largest translation surface — cannot be expressed).
- Downstream: narrative_spec_v1 cannot lock Section 1 (Mirror Statement uses archetype label) or Section 5 (full reflection-gap coverage requires contradiction firings) → 2 of 10 narrative artefacts frozen at fail-closed variants indefinitely.

---

## G02 — Contradiction score_impact Scope  【P0】

**Affected artifacts**
- `contradiction_conditions_v1` (GAP_CON_003)
- **Global compatibility class of the entire Sprint 5 recovery** (if resolved wrong, contradiction activation becomes Breaking Change).

**Decision required**
Each contradiction rule carries a `score_impact` field extracted verbatim from `rules_engine.json`. Decide whether firings **modify pillar_scores** (retroactive mutation of Sprint 3 canonical output → violates write-once) or are **diagnostic-only** (surface signals for downstream engines; leave `overall_ffq` untouched).

**Available options**
- **A — Diagnostic only.** `score_impact` remains descriptive metadata; contradictions are additive canonical outputs; pillar_scores stay bit-identical. Compatibility class: **Forward Compatible.**
- **B — Modifies pillar_scores.** Requires re-designing write-once invariant with a compensating "adjusted_pillar_scores" side output; historical rows preserved but new consumers see two overlays. Compatibility class: **Breaking Change.**
- **C — Configurable per-rule.** Some rules diagnostic, some mutating. Adds significant governance surface.

**Recommended option** ⭐
- **A — Diagnostic only.** GVD's `expected_reflection_gaps_ordered` treats contradictions as *signals feeding FLN mapping*, not as score modifiers. Sprint 3 pillar_scores are already certified against GVD `expected_pillar_scores`; if contradictions mutated them the certification would not hold. Preserves write-once, keeps class Forward Compatible, matches empirical GVD behaviour.

**Impact if deferred**
- Cannot certify contradiction activation compatibility class.
- If eventually resolved as B, all downstream artifacts must be re-audited (readiness, FLN, identity, archetype all read pillar_scores or their aggregates).
- Blocks the entire Phase 2 activation planning discussion — cannot commit to an atomic activation sequence without knowing the compatibility contract.

---

## G03 — Shared Confidence Model (High/Medium/Low + LOW handling)  【P0】

**Affected artifacts**
- `financial_age_confidence_rule_v1` (GAP_AGE_002, 003, 004, 007) — **AC-designated owner** (per AC 2026-06-16)
- `fln_identity_mapping_v1` (GAP_IDENTITY_001, 002, 006)

**Decision required**
GVD shows an identical `3-HIGH / 2-MEDIUM per 5 CVCs` distribution in both Financial Age and Identity confidences, with **0 LOW cases** observed across 50 CVCs. Decide (a) the deterministic rule that splits HIGH vs MEDIUM (based on evidence quality — `valid_pillar_ratio`, `valid_age_component_count`, contradictions, or a composite metric), (b) how LOW is triggered given no empirical case, (c) whether the same rule applies uniformly to Identity or requires per-engine tuning.

**Available options**
- **A — One authoritative confidence rule owned by financial_age; identity consumes it.** Single implementation in `financial_age_confidence_rule_v1`; identity engine's confidence field is a pass-through or a light wrapper. Uniform semantics across all engines that emit confidence.
- **B — Per-engine confidence rules with a shared vocabulary.** Both engines carry their own rules; only the label enum {High, Medium, Low} is shared. Higher governance surface, permits per-engine calibration.
- **C — Threshold candidate from spec doc (`valid_pillar_ratio ≥ 1.0` for HIGH, `≥ 0.83` for MEDIUM, else LOW) with `insufficient_information → null`.** Concrete candidate that reproduces the GVD 30-HIGH/20-MEDIUM pattern if empirically validated.

**Recommended option** ⭐
- **A + C combined.** Single authoritative rule (option A) with the spec-doc candidate thresholds (option C) *pending empirical validation against GVD*. The recovery agent already flagged that this candidate is the strongest empirical validation path in the sprint — one 50-CVC replay confirms or refutes it. LOW is triggered when `valid_pillar_ratio < 0.83` OR `all_age_components_present == false` (never observed in GVD, but this is the only structurally certified fallback per spec doc L52-58); `confidence:null` reserved for very-partial evidence (`valid_pillar_ratio < 0.5`).

**Impact if deferred**
- **BLOCKS financial_age_confidence_rule_v1** — the FIRST engine in the activation order. All subsequent activations frozen.
- **BLOCKS fln_identity_mapping_v1** confidence field (Identity would activate with a missing canonical field).
- Downstream: narrative Section 3 (Identity) and Section 4 (Financial Age) stuck on partial variants forever.

---

## G04 — Numeric Threshold Certification  【P0】

**Affected artifacts**
- `readiness_composite_rule_v1` (GAP_002, GAP_003, GAP_004)
- `financial_age_confidence_rule_v1` (GAP_AGE_003)

**Decision required**
State/band boundaries are currently *candidates* — not certified. Readiness: Exceptional / High / Medium / Low thresholds on per-dim `dim_count_at_band`. Financial Age confidence: the 0.83 / 1.0 thresholds. Decide numeric values.

**Available options**
- **A — Adopt candidate thresholds and validate empirically against GVD.** Readiness candidates from spec doc (e.g., "Exceptional = all 5/all 4 dims at High"); Age candidates from spec doc (0.83, 1.0). Requires 50-CVC replay to confirm reproduction of GVD distributions.
- **B — Fit thresholds directly from GVD distributions.** Compute the boundaries that reproduce the observed 5/35/5/5 readiness split and 30-HIGH/20-MEDIUM age-confidence split. Fully data-driven.
- **C — Author fresh thresholds by first principles.** Ignore both GVD and spec-doc candidates; AC defines from scratch. Highest governance load, weakest empirical anchor.

**Recommended option** ⭐
- **A — Adopt candidates + empirically validate.** Spec-doc candidates were authored under governance, not inferred. GVD provides the validation harness (50 CVCs). If validation fails, fall back to B for the specific failing threshold. This preserves the constitutional hierarchy (spec-doc > empirical fit > fresh authorship).

**Impact if deferred**
- **BLOCKS readiness_composite_rule_v1** and **financial_age_confidence_rule_v1** — the first two engines in the activation order.
- Activation chain (Age → Readiness → FLN → Identity → Archetype → Contradiction) cannot commence.

---

## G05 — Reflection-Gap ↔ Contradiction Taxonomy Bridge  【P1】

**Affected artifacts**
- `reflection_gap_fln_mapping_v1` (GAP_FLN_001 — flagged CRITICAL)
- `contradiction_conditions_v1` (GAP_CON_002)
- Downstream: `narrative_spec_v1` Section 5

**Decision required**
Two constitutional vocabularies coexist and don't speak the same language:
- GVD uses reflection-gap labels of the form `"X ≠ Y"` (14 unique labels, e.g., "Success ≠ Clarity").
- `rules_engine.contradiction_rules` uses conceptual labels (e.g., "Perception-Behaviour Gap"), 98 rules.

FLN mapping engine reads reflection-gap labels; pipeline emits contradiction rule IDs. Bridge required.

**Available options**
- **A — Crosswalk table `contradiction_rule_id → reflection_gap_label`.** Additive, both taxonomies coexist. New artifact (`taxonomy_crosswalk_v1`).
- **B — Reflection-gap labels supersede.** Regenerate reflection_gaps output using GVD's 14-label vocabulary; contradiction firings translate to reflection-gap labels internally. Simpler runtime, larger migration.
- **C — Confirm equivalence + supply alignment.** Assert the two are semantically identical; document alignment; use either at rendering time.

**Recommended option** ⭐
- **A — Crosswalk table.** Per AC 2026-06-16 (already ruled: "preserve both, build crosswalk later"). This ledger simply confirms and formalises that decision. Crosswalk becomes an 8th recovery artifact (`taxonomy_crosswalk_v1`) to be authored after contradiction G07 structural translation completes — the crosswalk needs the full atomised rule set to be well-defined.

**Impact if deferred**
- **BLOCKS reflection_gap_fln_mapping_v1 operational execution** (structural extraction complete, cannot run).
- **BLOCKS narrative Section 5** full-coverage variant.
- Cascade: identity engine reads primary_fln → identity activation deferred until FLN unblocks.

---

## G06 — Constitutional Taxonomy / Set Conflicts  【P1】

**Affected artifacts**
- `readiness_composite_rule_v1` (GAP_001 — 4-dim DIMM vs 5-dim rules_engine)
- `financial_age_confidence_rule_v1` (GAP_AGE_001 — AGE_004 band missing from GVD, sequence jumps AGE_003 → AGE_005)

**Decision required**
Two independent conflicts between constitutional sources. Both must be resolved by AC ruling because per §6 of `ffq_v3_decisions.md` hierarchy, constitutional ambiguity requires STOP + report — never invent.

**Available options (readiness dim set)**
- A — Prefer DIMM (4 dims, Awareness excluded from composite).
- B — Prefer rules_engine (5 dims, Awareness included).
- C — Amend DIMM to align with rules_engine (5).
- D — Amend rules_engine to align with DIMM (4).
- E — Split: composite uses 4 dims; Awareness remains internal signal fed elsewhere.

**Available options (AGE_004 missing band)**
- A — Amend GVD to add AGE_004 CVCs (band exists, just untested).
- B — Amend `financial_age_bands` to remove AGE_004 (band doesn't exist).
- C — Add "sparse-band" allowance: band exists in enum, no GVD coverage, activation permitted with explicit `no_empirical_coverage` flag.

**Recommended option** ⭐
- Readiness: **B — Prefer rules_engine (5 dims).** rules_engine.json is the operative source at runtime and has broader canonical anchor (all 5 dims are ATTR-mapped). Awareness inclusion strengthens the composite. Amend DIMM as follow-up doc-alignment work.
- AGE band: **C — Sparse-band allowance.** Band definition already exists in `financial_age_bands`; removing it (B) would break Sprint 3 which is already active. Adding GVD CVCs (A) is preferable but doesn't need to gate activation; couple with G08 GVD extension.

**Impact if deferred**
- **BLOCKS readiness activation** (cannot certify which dim set to compose).
- **BLOCKS financial_age_confidence activation** (band enum incomplete).
- Cascade: the two first engines in the activation order.

---

## G07 — Structural Translation of Free-Text Prose → Atom Grammar  【P1】

**Affected artifacts**
- `archetype_conditions_v1` (GAP_ARCH_001, GAP_ARCH_002 — 8 primary + 8 secondary conditions)
- `contradiction_conditions_v1` (GAP_CON_001 — 92 Q-Level rules; largest single deliverable in Sprint 5)

**Decision required**
Translate free-text prose conditions (verbatim in drafts, unchanged) into structured atom grammar. Per AC 2026-06-15: no free-text interpreter permitted at runtime. Cannot be done by recovery agent — would constitute synthesis.

**Available options**
- **A — Monolithic PR: all 108 conditions translated in one batch.** One large review, one activation candidate.
- **B — Staged batches by rule_type / severity.** e.g., Cross-Question 6 first (already fire today), then Question-Level 92 in severity buckets (4 High before 88 Medium). Multiple smaller reviews.
- **C — Author-driven translation with AC review after each rule.** Highest fidelity, slowest cadence.

**Recommended option** ⭐
- **B — Staged batches.** Contradiction engine already has 6 Cross-Question rules firing; extending in staged batches preserves Forward Compatible class incrementally and permits validation against GVD paydown after each batch. Suggested cadence: Batch 1 = 6 Cross-Question (verify bit-identical to today) → Batch 2 = 8 archetype primary + 8 secondary (paired with G01 grammar decision) → Batch 3 = 4 High-severity Q-Level → Batches 4-N = 88 Medium-severity Q-Level in groups of ~15-20.

**Impact if deferred**
- **BLOCKS archetype activation** (all conditions are prose).
- **BLOCKS contradiction Q-Level expansion** — engine remains at Sprint 4's 6-rule coverage.
- Cascade: narrative Section 1 and Section 5 full-coverage frozen.

**Precondition:** G01 (Q-band grammar) must resolve before this work begins.

---

## G08 — GVD Coverage Extension  【P1】

**Affected artifacts**
- `archetype_conditions_v1` (GAP_ARCH_003 — **0 CVCs cover archetype output**)
- `contradiction_conditions_v1` (GAP_CON_004 — 6 of 98 rules covered today; K unknown)

**Decision required**
GVD is the empirical validation corpus. Two engines have insufficient or zero coverage. Decide whether to (a) extend GVD before activating these engines, (b) permit "sparse-coverage" activation with an explicit governance flag, or (c) block activation until coverage is added.

**Available options**
- **A — Block activation until GVD is extended.** Highest safety; longest timeline.
- **B — Permit sparse-coverage activation with `no_empirical_coverage` flag on canonical output.** Consumers see the flag and can degrade gracefully; regression protection weaker.
- **C — Extend GVD in parallel with structural translation.** Timelines can overlap; activation permitted only when both structural and empirical criteria pass.

**Recommended option** ⭐
- Archetype: **A — Block activation until GVD is extended.** Per current AC ruling (activation deferred until GVD extended). Confirmed here.
- Contradiction: **C — Extend GVD in parallel.** GVD already carries the reflection-gap labels; the extension is about certifying *which of 98 rules must fire in which CVC*. Suggested target: cover the top-K rules that participate in GVD's `expected_reflection_gaps_ordered`; K derives mechanically once G05 crosswalk exists.

**Impact if deferred**
- **BLOCKS archetype activation** empirically.
- **BLOCKS contradiction paydown certification** — 92 new firings would activate without regression protection.
- Sprint 5 completeness deferred.

---

## G09 — Uniform Tie-Break Policy  【P1】

**Affected artifacts**
- `reflection_gap_fln_mapping_v1` (GAP_FLN_005)
- `fln_identity_mapping_v1` (GAP_IDENTITY_004)
- `archetype_conditions_v1` (GAP_ARCH_004)

**Decision required**
Every engine emits *exactly one* canonical output (Single Primary FLN, exactly-one Identity, exactly-one Archetype). Tie-break policy is mandatory even if no current tie is observed in GVD.

**Available options**
- **A — Uniform policy across all three engines.** Same tie-break atom vocabulary; e.g., rule-order (deterministic list position) as primary, then evidence-magnitude, then confidence.
- **B — Per-engine policy tuned to signal shape.** FLN uses gap-magnitude, Identity uses confidence, Archetype uses rule-order.
- **C — Rule-order only (simplest deterministic).** Lists in rules_engine.json become authoritative order; ties never observed in production if list ordering is designed correctly.

**Recommended option** ⭐
- **A with rule-order primary.** Uniform policy: `[rule_order, evidence_magnitude, confidence]` chain. Rule-order is deterministic and matches "first matching rule wins" pattern already in readiness. Evidence-magnitude is a fallback (helps FLN specifically). Confidence is a final tie-breaker for Identity. Same 3-atom chain applies to all three engines; each engine may skip inapplicable atoms.

**Impact if deferred**
- **BLOCKS FLN, Identity, Archetype activation certification** — canonical_invariant `exactly_1_*` cannot be proven without a deterministic tie-break.
- Runtime risk: two rules of equal rank produce nondeterministic output → fails determinism boot invariant.

---

## G10 — Insufficient-Information / Default / No-Fire Handling  【P2】

**Affected artifacts**
- `readiness_composite_rule_v1` (GAP_005 — `insufficient_information` treatment)
- `reflection_gap_fln_mapping_v1` (GAP_FLN_003 — FLN_010 "Continuous improvement" default; GAP_FLN_004 — no-gaps-fired fallback)
- `financial_age_confidence_rule_v1` (GAP_AGE_006 — `confidence:null` vs LOW for very partial evidence)

**Decision required**
What does each engine emit when it has insufficient data or when no rule fires?

**Available options**
- **A — Uniform "insufficient_information" sentinel.** Engines emit `{state: "insufficient_information"}` (or equivalent) when evidence below threshold. Simple; requires consumers to handle sentinel.
- **B — Fail-closed to `dependency_unmet:*`.** Engine returns pre-activation stub state at runtime for insufficient data. Preserves existing fail-closed cascade taxonomy.
- **C — Per-engine defaults.**
  - Readiness → `insufficient_information` state.
  - FLN → FLN_010 as "happy path" default when no gaps fire (validates GAP_FLN_003 hypothesis a).
  - Age confidence → `confidence:null` for `valid_pillar_ratio < 0.5`, LOW otherwise.

**Recommended option** ⭐
- **C — Per-engine defaults.** Rationale: (1) FLN_010's signature "Continuous improvement" in GVD strongly suggests it is the aligned-individual default, not an irregularity. (2) Age confidence `null` when data too sparse to make any claim matches spec doc's stated invariant. (3) Readiness `insufficient_information` matches existing convention for composite states. Uniform sentinel (A) collapses distinct semantics; fail-closed (B) is for engine-not-activated cases, not for engine-activated-but-data-insufficient.

**Impact if deferred**
- **BLOCKS FLN activation** (no-gaps fallback undefined → engine cannot handle GVD-untested paths).
- **BLOCKS readiness activation** (insufficient_information treatment undefined).
- **Non-blocking for Age confidence** if GAP_AGE_002/003 (G03/G04) resolve — `null` treatment is a follow-up policy.

---

## G11 — Multi-Rule Firing & Rollout Cadence  【P2】

**Affected artifacts**
- `archetype_conditions_v1` (GAP_ARCH_006 — multi-rule firing semantics)
- `contradiction_conditions_v1` (GAP_CON_007 — batch translation cadence)

**Decision required**
When multiple rules fire simultaneously, what is the output shape? And what is the deployment cadence for the 92-rule contradiction expansion?

**Available options (multi-rule)**
- A — Emit all fired rules; tie-break selects the "primary".
- B — Emit only tie-broken winner; hide others.
- C — Emit primary + list of also-fired.

**Available options (cadence)**
- A — Monolithic (all 92 in one activation).
- B — Staged batches (see G07 recommendation).

**Recommended option** ⭐
- Multi-rule: **C — Primary + also-fired list.** Enables narrative to reference primary while diagnostic surfaces retain full firing set. Uniform for both archetype and contradiction.
- Cadence: **B — Staged batches** (already recommended in G07; folded here for policy completeness).

**Impact if deferred**
- Non-blocking. Engines can activate with A or B; changing later is a canonical-output shape change (Breaking) — better decided now.

---

## G12 — Many-to-One Discriminator Policy (Identity)  【P2】

**Affected artifacts**
- `fln_identity_mapping_v1` (GAP_IDENTITY_003)

**Decision required**
Three identities each receive 2 FLNs (Fragmented Accumulator ← FLN_001/003; Emerging Organizer ← FLN_004/006; Reactive Operator ← FLN_007/009). GVD certifies these as faithful many-to-one. Decide: accept as-is, or add discriminators to separate paired FLNs into distinct identities.

**Available options**
- **A — Accept faithful many-to-one.** Identity engine emits the shared identity; narrative distinguishes at prose-layer using FLN.
- **B — Add discriminators.** Split each pair into two identities using ATTR bands (would need 3 new identities).

**Recommended option** ⭐
- **A — Accept faithful many-to-one.** GVD is unanimous. Splitting fabricates identity labels not certified anywhere in constitutional sources.

**Impact if deferred**
- Non-blocking. Identity engine can activate with A; adding discriminators later is additive (Forward Compatible).

---

## G13 — Match Semantics (Ordered vs Unordered)  【P2】

**Affected artifacts**
- `reflection_gap_fln_mapping_v1` (GAP_FLN_002)

**Decision required**
GVD certifies FLN signatures as ordered lists of reflection-gap labels. Decide: match rule against firing set order-sensitively, order-insensitively, or with rank constraints. Also decide whether additional_attr_evidence is required or optional.

**Available options**
- A — Order-sensitive match (signature and firing set compared as ordered sequences).
- B — Order-insensitive set match (multiset equality).
- C — Ordered-prefix match (signature is a prefix of firing set).
- D — Order-insensitive + optional additional_attr_evidence check.

**Recommended option** ⭐
- **B — Order-insensitive set match, additional_attr_evidence optional.** GVD's `expected_reflection_gaps_ordered` is presented ordered but the mapping is unambiguous under set equality across all 10 FLNs (verified: no two FLN signatures are set-equal). Simpler runtime, no ordering artifact assumptions.

**Impact if deferred**
- **BLOCKS FLN operational execution** even after G05 taxonomy bridge — cannot match signatures without semantics.

---

## G14 — ID Naming Convention  【P3】

**Affected artifacts**
- `fln_identity_mapping_v1` (GAP_IDENTITY_005)

**Decision required**
GVD uses identity labels as keys; recovery draft uses synthetic IDENTITY_001..007 for cross-referencing. Decide canonical form.

**Available options**
- A — Keep labels as canonical (no synthetic IDs).
- B — Use IDENTITY_00N synthetic IDs.
- C — Both (id + label pair everywhere).

**Recommended option** ⭐
- **C — Both (id + label pair).** Matches convention used by FLN (FLN_001 + label), readiness (READY_001 + label), archetype (ARCH_RULE_001 + label). Consistency across engines outweighs GVD's label-only convention (GVD is a fixture format, not the canonical output schema).

**Impact if deferred**
- Cosmetic. Identity can activate under any of the three options; changing later is a shape change (mildly Breaking for consumers reading `identity_id`).

---

## G15 — narrative_spec_v1 Supersession Decisions  【P3】

**Affected artifacts**
- `narrative_spec_v1` (§5 of its spot audit — 4 supersession items)

**Decision required**
Confirm 4 supersession decisions where the recovery draft supersedes the existing `backend/v3/routes/ainc.py` scaffold:
1. 10 K2-canonical artefacts supersede 7 scaffold `_NARRATIVE_BLOCKS`.
2. Section names in K2 verbatim (block_key) supersede scaffold snake_case names.
3. Fail-closed cascade wiring per engine dependency (new; no scaffold equivalent).
4. AINC `executable=false` state preserved until Phase 2 certification.

**Available options**
- **A — Approve all 4 supersessions.**
- **B — Reject and re-scope specific items.**

**Recommended option** ⭐
- **A — Approve all 4.** K2 is user-canonical (`ffq_v3_decisions.md`). Scaffold was placeholder-only. Cascade wiring is required by the workflow doc's fail-closed contract.

**Impact if deferred**
- **BLOCKS narrative_spec_v1 activation** — cannot lock the artefact catalogue.
- Once approved, narrative_spec_v1 can activate structurally (with `pending_ac_authorship` prose slots) while engines are still recovering.

---

## G16 — Narrative Prose Authorship  【P3】

**Affected artifacts**
- `narrative_spec_v1` (§4 of its spot audit — 10 artefacts with `pending_ac_authorship` slots)

**Decision required**
All 10 narrative artefacts have prose slots that no constitutional source contains verbatim. Prose must be authored by AC. Decide authoring cadence and per-artefact ownership.

**Available options**
- A — Author all 10 in one large drop (monolithic).
- B — Author per-artefact as its upstream engine activates (dependency-ordered).
- C — Author structural sections first (Sections 6, 7 are standalone), then dependency-blocked sections (1, 2, 3, 4, 5, 8, 9, share_card) as engines unlock.

**Recommended option** ⭐
- **C — Structural-first then dependency-unlocked.** Sections 6 (Strengths) and 7 (Opportunity Stack) are engine-independent per §4 of the spot audit — they can be authored immediately post-narrative_spec_v1 activation. The remaining 8 artefacts unlock as their upstream engines activate. This matches the AC's own recommended order (structural lock first, prose incremental).

**Impact if deferred**
- Non-blocking for structural narrative activation (Section 6, 7 aside).
- 8 of 10 artefacts render as engine-dependent stubs (`dependency_unmet:<upstream>`) until prose lands. Live UX shows fail-closed variants — acceptable per governance but sub-optimal for viral acquisition.

---

## Cross-Reference Table (Gap → Group)

| Artifact Gap ID | Group |
|---|---|
| GAP_FLN_001 (taxonomy mismatch) | G05 |
| GAP_FLN_002 (match semantics) | G13 |
| GAP_FLN_003 (FLN_010 default) | G10 |
| GAP_FLN_004 (no-gaps fallback) | G10 |
| GAP_FLN_005 (tie-break) | G09 |
| GAP_FLN_006 (candidate confidence surfacing) | G03 |
| GAP_IDENTITY_001 (HIGH/MEDIUM split rule) | G03 |
| GAP_IDENTITY_002 (LOW handling) | G03 |
| GAP_IDENTITY_003 (many-to-one) | G12 |
| GAP_IDENTITY_004 (tie-break) | G09 |
| GAP_IDENTITY_005 (id naming) | G14 |
| GAP_IDENTITY_006 (confidence model consistency) | G03 |
| GAP_ARCH_001 (primary condition translation) | G07 |
| GAP_ARCH_002 (secondary condition translation) | G07 |
| GAP_ARCH_003 (0 GVD coverage) | G08 |
| GAP_ARCH_004 (tie-break) | G09 |
| GAP_ARCH_005 (Q-band grammar) | G01 |
| GAP_ARCH_006 (multi-rule firing) | G11 |
| GAP_AGE_001 (AGE_004 missing) | G06 |
| GAP_AGE_002 (LOW never certified) | G03 |
| GAP_AGE_003 (threshold values) | G03, G04 |
| GAP_AGE_004 (follow-up enrichment) | G03 |
| GAP_AGE_005 (AGE_005 auto-High) | G03 |
| GAP_AGE_006 (null vs LOW) | G10 |
| GAP_AGE_007 (confidence authority scope) | G03 |
| GAP_CON_001 (structural translation) | G07 |
| GAP_CON_002 (taxonomy bridge) | G05 |
| GAP_CON_003 (score_impact) | G02 |
| GAP_CON_004 (GVD coverage) | G08 |
| GAP_CON_005 (Q-band grammar) | G01 |
| GAP_CON_006 (Cross-Question provenance) | G11 |
| GAP_CON_007 (batch cadence) | G07, G11 |
| READINESS_GAP_001 (4 vs 5 dims) | G06 |
| READINESS_GAP_002 (Exceptional threshold) | G04 |
| READINESS_GAP_003 (High threshold) | G04 |
| READINESS_GAP_004 (Medium threshold) | G04 |
| READINESS_GAP_005 (insufficient_info) | G10 |
| narrative §4 (prose authorship) | G16 |
| narrative §5 (supersessions) | G15 |

Total gaps rolled up: **38** across 7 artifacts → **16** shared decisions.

---

## Suggested AC Review Order

1. **G02** (contradiction score_impact) — determines Phase 2 compatibility class posture.
2. **G01** (Q-band grammar) — foundational for archetype + contradiction translation.
3. **G03** (shared confidence model) — unblocks the first engine in activation order.
4. **G04** (threshold certification) — unblocks first two engines.
5. **G06** (constitutional set conflicts) — resolves readiness dim count and AGE band enum.
6. **G05** (taxonomy bridge) — unblocks FLN operational execution.
7. **G09** (tie-break policy) — unblocks FLN, Identity, Archetype.
8. **G13** (FLN match semantics) — unblocks FLN.
9. **G10** (insufficient-info handling) — unblocks readiness + FLN.
10. **G07** (structural translation) — largest deliverable; can start after G01.
11. **G08** (GVD coverage extension) — parallel with G07.
12. **G11** (multi-rule firing + cadence) — before archetype/contradiction activation.
13. **G12** (many-to-one Identity discriminators).
14. **G14** (Identity ID naming).
15. **G15** (narrative supersessions).
16. **G16** (narrative prose authorship) — spans the full activation timeline.

Resolving G01–G04 unblocks the first activation candidate (`financial_age_confidence_rule_v1`).

---

## Governance footer

- FROZEN STATE preserved.
- No engine draft has been moved to `/backend/v3/config/`.
- No manifest registered.
- Test baseline: **167 passed / 38 strict xfailed** — unchanged.
- This ledger is a review aid, not a decision. All resolutions require explicit AC ruling recorded per artifact.
