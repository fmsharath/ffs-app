# reflection_gap_fln_mapping_v1 — Recovery Draft Spot-Audit Memo

**Status:** Recovery draft complete. Phase 1 output. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/reflection_gap_fln_mapping_v1.draft.json`
**Recovered by:** emergent_e1_agent under AC directive 2026-06-16
**Governance:** Artifact Recovery Amendment 2026-06-16 (Forward Compatible)
**Compatibility class at activation:** Forward Compatible

---

## 1. Major finding — GVD contains verbatim-certified FLN mappings

Unlike readiness_composite_rule_v1 (thresholds all pending), the GVD certifies **complete 1:1 mappings** from reflection-gap signatures to Primary FLN for **all 10 FLNs**, with **uniform 5-CVC coverage** per FLN. Each FLN's signature was extracted verbatim from GVD — no invention.

### Full extraction

| FLN | Signature (from GVD) |
|---|---|
| FLN_001 Successful but Scattered Achiever | Success ≠ Clarity, Planning ≠ Execution |
| FLN_002 Knowledge Collector | Knowledge ≠ Action, Planning ≠ Execution |
| FLN_003 Accidental Wealth Builder | Wealth ≠ Architecture, Activity ≠ Progress |
| FLN_004 Family Anchor | Responsibility ≠ Stewardship, Protection ≠ Coverage |
| FLN_005 Outsourced Decision Maker | Delegation ≠ Ownership, Confidence ≠ Evidence |
| FLN_006 Busy Professional | Busyness ≠ Progress, Planning ≠ Execution, Activity ≠ Progress |
| FLN_007 Reactive Money Manager | Activity ≠ Intentionality, Activity ≠ Progress, Planning ≠ Execution |
| FLN_008 Disciplined Executor Without Direction | Discipline ≠ Direction, Planning ≠ Execution |
| FLN_009 Financially Overconfident | Confidence ≠ Evidence, Activity ≠ Progress |
| FLN_010 Financially Aligned Individual | Alignment ≠ Perfection, **Continuous improvement** ⚠ |

**Every extraction is verbatim from `gvd.json`.** No signature was inferred.

---

## 2. Constitutional taxonomy conflict — GAP_FLN_001 (MAJOR)

The GVD certifies FLN mapping using reflection-gap labels like `"Success ≠ Clarity"`. **These labels do NOT exist in `rules_engine.contradiction_rules`**, which uses labels like `"Perception-Behaviour Gap"`.

Two constitutional taxonomies coexist:

1. **rules_engine.contradiction_rules** — 98 rules with labels (Perception-Behaviour Gap, etc.). This is what Sprint 4's contradiction engine actually fires.
2. **GVD reflection-gap labels** — 14 unique labels of the form "X ≠ Y". This is what GVD certifies FLN mapping against.

**The mapping engine will emit FLN based on reflection-gap labels, but the reflection_gaps output produced by the current pipeline uses contradiction-rule IDs.** The two sides don't speak the same language.

### Candidate resolutions (AC decision required)
- (A) Provide a taxonomy mapping table (`contradiction_rule_id → reflection_gap_label`)
- (B) Declare reflection-gap labels as a superseding taxonomy; re-generate reflection_gaps output using new taxonomy
- (C) Confirm the two taxonomies represent the same concepts under different names; provide alignment

**This is a blocking gap.** Structural extraction complete; operational execution impossible without resolution.

---

## 3. Irregularity — FLN_010 signature contains a non-gap label

9 of 10 FLNs have signatures of the form "X ≠ Y" (contradiction/gap labels).

**FLN_010 (Financially Aligned Individual)** signature ends with `"Continuous improvement"` — a state label, not a gap label. This may indicate:

- (a) FLN_010 is the "happy path" default (fires when the respondent's reflection gaps are minimal or fully-resolved)
- (b) The atom vocabulary needs a new `state_marker` type
- (c) Data-entry irregularity in GVD (worth verifying)

Surfaced as GAP_FLN_003. Not invented.

---

## 4. Other gaps surfaced

| Gap | Detail | Blocking |
|---|---|---|
| GAP_FLN_001 | Taxonomy mismatch (§2 above) | **Yes — critical** |
| GAP_FLN_002 | Ordered vs unordered match; rank constraints; additional_attr_evidence required/optional | Yes |
| GAP_FLN_003 | FLN_010 "Continuous improvement" (§3 above) | Yes |
| GAP_FLN_004 | No-gaps-fired fallback (default FLN vs fail-closed) | Yes |
| GAP_FLN_005 | Tie-break policy — 3 candidates (rule-order / gap-magnitude / confidence) | Yes |
| GAP_FLN_006 | Internal candidate confidence surfacing (impacts Identity engine input shape) | No |

**No gap was invented or auto-resolved.**

---

## 5. What was verbatim-extracted (§1 already covers signatures)

| Recovered element | Source | Verbatim / Interpreted / Gap |
|---|---|---|
| 10 FLN catalog entries + labels | GVD `expected_crp.primary_fln` (aggregated) | Verbatim |
| 10 reflection-gap signatures | GVD `expected_reflection_gaps_ordered` (aggregated per FLN) | Verbatim (uniform across 5 CVCs each) |
| Constitutional invariants (Single Primary FLN, no secondary) | Project Constitution v2.0 + AC ruling 2026-06-15 (via spec doc) | Verbatim |
| Atom grammar (spec doc) | spec doc L79-84 | Verbatim (+ 1 new atom introduced for reflection_gap_label) |
| Boot invariants | Spec doc L87-93 | Verbatim (translated to machine-checkable form) |
| Canonical invariant `exactly_1_primary_fln_per_assessment` | sprint5_engines catalogue | Verbatim |
| Output shape (`fln_id` + `fln_label`) | Spec doc L103 | Verbatim |
| Forbidden output fields (secondary_flns) | AC ruling + Constitution | Verbatim |

---

## 6. Recovered derivations (mark as such, not constitutional rules)

**None.** Unlike readiness recovery, this artifact required no mechanical derivations. Everything is either verbatim from GVD/spec/Constitution or explicitly surfaced as a gap.

---

## 7. GVD coverage strength

- **Uniform coverage**: All 10 FLNs have exactly 5 CVCs each (compared to readiness where READY_002 = 35 CVCs, others = 5)
- **Signature stability**: For each FLN, all 5 CVCs show identical reflection-gap patterns
- **Coverage-driven confidence**: The mapping is certified by 50 aligned observations. If GAP_FLN_001 (taxonomy mismatch) is resolved, this artifact is one of the highest-confidence recoveries in the sprint.

---

## 8. Compatibility analysis

**Class: Forward Compatible.**

- No historical row mutated.
- Adds new canonical output `primary_fln`.
- Older runtimes see fail-closed stub — no consumer contract broken.
- Downstream: `fln_identity_mapping_v1` reads primary_fln — its recovery draft can be prepared in parallel (each engine independently releasable per governance guardrail 2026-06-16).

Transitivity: no engine upstream. Effective class = Forward Compatible.

---

## 9. Certification checklist Phase 2 (executable only after gap resolution + AC approval)

- [ ] Boot invariants: catalog has 10 entries; every rule's primary_fln_id resolves; tie_break_policy present
- [ ] Determinism: same reflection-gap set → same Primary FLN, always
- [ ] canonical_outputs_hash: primary_fln in canonical_outputs
- [ ] Historical fixtures byte-identical
- [ ] GVD paydown: FLN-only-blocked CVCs flip xfail→pass (expected count = up to 50 if all FLN-related tests unblock)
- [ ] Rollback rehearsal: sandbox-deactivate FLN engine → returns to fail-closed stub; downstream Identity engine reverts to `dependency_unmet:reflection_gap_fln_mapping_v1`
- [ ] No regressions outside primary_fln surface

---

## 10. Recommended AC review sequence

1. **Resolve GAP_FLN_001 (taxonomy mismatch)** — highest priority; foundational for the entire engine
2. Resolve GAP_FLN_002 (match semantics)
3. Resolve GAP_FLN_003 (FLN_010 irregularity)
4. Resolve GAP_FLN_004 (no-gaps fallback) — likely coupled with GAP_FLN_003
5. Resolve GAP_FLN_005 (tie-break policy)
6. Address GAP_FLN_006 (candidate confidence surfacing) — non-blocking but affects Identity engine
7. Confirm §8 compatibility class = Forward Compatible
8. Approve/reject the draft for Phase 2 activation

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. No manifest registered. Live system byte-identical.

---

## 11. Files produced

- `/app/memory/recovery_drafts/reflection_gap_fln_mapping_v1.draft.json`
- `/app/memory/recovery_drafts/reflection_gap_fln_mapping_v1.spot_audit.md` (this file)
