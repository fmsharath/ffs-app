# narrative_spec_v1 — Recovery Draft Spot-Audit Memo

**Status:** Recovery draft complete. Phase 1 output. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/narrative_spec_v1.draft.json`
**Recovered by:** emergent_e1_agent under AC directive 2026-06-16
**Governance:** Artifact Recovery Amendment 2026-06-16 (Forward Compatible)
**Compatibility class at activation:** Forward Compatible

---

## 1. Recovery approach

Extraction path: constitutional sources → normalisation → structural skeleton → explicit gap surfacing. **No synthesis.** Every non-gap element cites its constitutional ancestor.

### Sources consulted (in extraction order)
| Priority | Source | Content extracted |
|---|---|---|
| P1 (verbatim) | `ffq_v3_decisions.md` § K2 | 9-section canonical order — used AS-IS |
| P1 (verbatim) | `ffq_v3_decisions.md` § K3 | Score visibility guardrails — codified into global + per-section guardrails |
| P1 (verbatim) | `ffq_v3_decisions.md` § K1 | CTA positioning (post-value) — codified into Section 9 guardrails |
| P1 (verbatim) | `ffq_v3_decisions.md` § J3 | AI-boundary invariants — codified into global guardrails |
| P2 (contextual) | `ffq_v3_master_review.md` § 5-layer arch | AINC receives CRP only; never modifies truth — codified into ai_boundary_invariant |
| P2 (contextual) | `ffq_v3_master_review.md` § Sprint 6 pillar row | "10 narrative artefacts from CRP" — confirms 9 sections + 1 share card = 10 |
| P3 (structural) | `backend/v3/routes/ainc.py` § _NARRATIVE_BLOCKS | Existing block→canonical_output_keys wiring — retained where consistent with K2, **superseded** where K2 differs |
| P3 (structural) | `backend/v3/services/canonical_hash.py` § CANONICAL_OUTPUT_KEYS | Authoritative field list — every artefact's `canonical_output_keys` is a strict subset |

---

## 2. What was verbatim-extracted (no interpretation)

| Element | Verbatim from | Present in draft as |
|---|---|---|
| 9-section order (Mirror Statement → Call To Action) | K2 | `artefacts[].section_position` (1..9) |
| Tier labels for Opportunity Stack ("Immediate / Next / Later") | K2 § 7 | `section_7_opportunity_stack.mechanically_derivable_constraints.tier_labels` |
| "Reflection Gaps (max 3)" | K2 § 5 | `section_5_reflection_gaps.mechanically_derivable_constraints.max_gaps_shown = 3` |
| Score visibility forbidden zones (Sect 1 / hero / share / takeaway / lead / primary CTA) | K3 | `canonical_render_payload_input.score_visibility_guardrail_K3` |
| "This understands me" before "This classified me." principle | K2 verbatim | `section_1_mirror_statement.purpose_from_K2` |
| "AINC receives CRP only" + "Never modifies deterministic truth" | Master Review §2 | `canonical_render_payload_input.ai_boundary_invariant` |
| "10 narrative artefacts from CRP" | Master Review Sprint 6 row | `artefacts` array = 10 items (9 sections + share_card) |

---

## 3. What was mechanically derived (interpolation from governed patterns)

Per the AC amendment: gaps NOT mechanically derivable must be surfaced, not invented. This section enumerates what was mechanically derived and cites the pattern.

| Element | Derived value | Derivation pattern |
|---|---|---|
| `section_6_strengths.top_n_pillars = 2` | 2 | K2 has "Strengths" (singular) but scoring_pipeline emits 6 pillar_scores. Balance-vs-Reflection-Gaps (max 3) principle → surfacing 2 top pillars produces a symmetric positive/growth-edge frame. Marked as `mechanically_derived` explicitly in draft. |
| `share_card` position = 10th artefact | 10th | Master Review § Sprint 6 says "10 narrative artefacts"; K2 lists 9 sections; residual = 1 non-section artefact → share card, which is the only other narrative surface mandated by Sprint 6. |
| Fail-closed cascade wording (`dependency_unmet:<upstream>`) | Copied | Existing Hard Rules of workflow doc + existing sprint5_engines dependency cascade taxonomy. |
| `verify_before_read` guardrail wording | Copied | Existing services/integrity_verifier + workflow doc contract. |

---

## 4. Gaps explicitly surfaced (pending AC authorship)

**All prose templates are gaps.** No constitutional source contains verbatim narrative prose. The draft therefore surfaces every prose slot as `pending_ac_authorship` with a precise gap description. **No prose was invented.**

| Artefact | Templates needed | Blocked by |
|---|---|---|
| section_1_mirror_statement | Identity × Primary FLN × Archetype cartesian | Requires fln_identity_mapping_v1 + archetype_conditions_v1 label sets |
| section_2_financial_life_narrative | (score_band × primary_fln × top_pillar × bottom_pillar) | Requires reflection_gap_fln_mapping_v1 |
| section_3_financial_identity | 1 per certified Identity label | Requires fln_identity_mapping_v1 label set |
| section_4_financial_age | 3 skeletons (H/M/L) | Requires financial_age_confidence_rule_v1 |
| section_5_reflection_gaps | 1 per gap_type + severity variants | Requires contradiction_conditions_v1 for full coverage |
| section_6_strengths | 1 per top-pillar label (6 total) | Standalone — unblocked once AC authors |
| section_7_opportunity_stack | 1 per (opportunity_id × tier) | Standalone — unblocked once AC authors |
| section_8_behavioural_readiness | 1 per readiness composite state | Requires readiness_composite_rule_v1 label set |
| section_9_call_to_action | 1 per (primary_fln × lead_signal_severity) | Requires reflection_gap_fln_mapping_v1 label set |
| share_card | 1 per (identity × primary_fln) | Requires fln_identity_mapping_v1 label set |

### Cross-dependency observation
**5 of 10 artefacts** depend on label sets defined by yet-unrecovered engine artifacts. This means narrative_spec_v1 can be activated Phase 2 with **structural contract locked** (block taxonomy, canonical_output_keys wiring, guardrails, cascade rules) but **prose completion is incremental** — each engine activation unlocks its prose author path.

**This is the correct order.** Structure must be locked before prose so AINC has a stable frame. Activating narrative_spec_v1 first (per the AC priority order) freezes the structural surface.

---

## 5. Supersession decisions requiring AC confirmation

| # | Existing scaffold state | Recovery draft state | Rationale |
|---|---|---|---|
| 1 | `backend/v3/routes/ainc.py` declares 7 blocks (opening / age_and_readiness / strengths / growth_edges / primary_fln / opportunities / closing) | Draft declares 10 artefacts (9 K2 sections + share_card) | K2 supersedes scaffold. Scaffold was placeholder-only; K2 is user-canonical (decisions.md). |
| 2 | Scaffold `block_key`s use snake_case Sprint-6-agnostic names | Draft `block_key`s match K2 section names verbatim | K2 canonical wording preserves the "This understands me" principle. |
| 3 | Scaffold has no fail-closed cascade wiring by upstream engine | Draft declares `engine_dependencies_for_full_prose` per section + explicit `dependency_unmet:<upstream>` fail-closed variants | Cascade required for correct rendering during phased engine activation. |
| 4 | Scaffold declares AINC as executable=false, reason=pending_artifact:narrative_spec | Draft preserves this until Phase 2 activation certification passes | Correct per governance. |

**AC action requested for §5:** Confirm these supersessions or reject and re-scope.

---

## 6. Compatibility analysis

**Class: Forward Compatible.**

Rationale:
- Historical `canonical_outputs` rows are not mutated (write-once invariant preserved).
- Older runtimes without narrative_spec_v1 activation continue to return `executable=false` from `/narrative` — no consumer contract broken.
- Newer runtimes with narrative_spec_v1 activation will emit richer responses; older-runtime consumers seeing new response fields will treat them as unknown and either ignore or error safely (`ainc_engine_version` flip from `0.0.0-stub` to `1.0.0` signals the transition).
- Public contract additions only; no removals, no renames, no field-type changes.
- No historical fixture is invalidated.

Transitivity: narrative_spec_v1 depends on canonical_outputs contract (Backward Compatible) — no upstream is Breaking → effective class remains Forward Compatible.

---

## 7. Certification checklist Phase 2 (executable only after AC approval of this draft)

- [ ] Boot invariants: loader accepts new manifest entry for narrative_spec_v1 SHA
- [ ] Determinism: two identical CRPs → identical narrative output shape
- [ ] canonical_outputs_hash verify: every render verifies hash first, fail-closed on mismatch
- [ ] Historical fixtures byte-identical: pre-narrative-spec-v1 rows continue to serve replay/share-card unchanged
- [ ] canonical_outputs write-once: no path mutates existing rows
- [ ] GVD paydown: narrative-related CVCs flip from xfail→pass (expected count TBD when AC authors prose templates)
- [ ] Rollback rehearsal: sandbox-deactivating narrative_spec_v1 returns AINC to fail-closed stub without affecting stored canonical_outputs
- [ ] No regressions outside AINC surface (162 pre-existing V3 tests + observability tests remain at 167 passing)

---

## 8. Recommended AC review sequence

1. **§5 supersession decisions** — approve/reject scaffold→K2 supersessions
2. **§4 gap surfacing** — confirm every listed gap is a legitimate `pending_ac_authorship` (not a hidden synthesis)
3. **§3 mechanical derivations** — validate top_n_pillars=2 and share_card=10th derivations
4. **§6 compatibility class** — confirm Forward Compatible OR override to Backward/Breaking
5. **Overall approve/reject the draft for Phase 2 activation**

On approval: I execute the 8-step staged atomic activation + side-effect-free certification. On rejection: draft is amended per feedback or discarded; FROZEN STATE re-enters.

---

## 9. Files produced in this recovery

- `/app/memory/recovery_drafts/narrative_spec_v1.draft.json` — the recovered spec
- `/app/memory/recovery_drafts/narrative_spec_v1.spot_audit.md` — this memo

No files were written to `/app/backend/v3/config/`. No manifest entry added. No runtime code activated. Live system byte-identical to pre-recovery state.
