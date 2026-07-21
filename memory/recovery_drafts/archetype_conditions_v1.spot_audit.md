# archetype_conditions_v1 — Recovery Draft Spot-Audit Memo

**Status:** Recovery draft complete. Phase 1 output. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/archetype_conditions_v1.draft.json`
**Recovered by:** emergent_e1_agent under AC directive 2026-06-16
**Governance:** Artifact Recovery Amendment 2026-06-16 (Forward Compatible)
**Compatibility class at activation:** Forward Compatible

---

## 1. Major finding — Weakest empirical surface of any recovery so far

Unlike readiness/FLN/Identity, this artifact has **zero GVD coverage** for its canonical output. The archetype label is not present in any of the 50 CVCs' `expected_crp`.

### What that means

- Structural provenance is strong: 8 rule IDs + labels + canonical_attribute_ids extracted **verbatim** from `rules_engine.json`.
- Empirical validation is **absent**: no CVC will exercise the archetype engine post-activation.
- Regression protection against silent drift is **limited**: unlike FLN (5 CVCs per FLN validated 3H/2M), archetype activation must rely on structural correctness alone until GVD is extended.

**Recommended AC action for GAP_ARCH_003:** extend GVD with archetype coverage OR defer archetype activation until GVD is extended.

---

## 2. Structural extraction (verbatim from rules_engine.json)

| ID | Archetype | canonical_attribute_ids | primary_conditions (prose) |
|---|---|---|---|
| ARCH_RULE_001 | Intentional Builder | Purpose_Orientation + Financial_Agency + Execution_Discipline | High Purpose + High Agency + Medium/High Execution |
| ARCH_RULE_002 | Structured Wealth Builder | Resource_Allocation + Investment_Discipline + Portfolio_Structure | High Q9/Q11/Q12 + Medium/High Q10 |
| ARCH_RULE_003 | Prepared Guardian | Fin_Resilience + Financial_Continuity + Legacy_Awareness | High Resilience + High Continuity + High Stewardship |
| ARCH_RULE_004 | Thoughtful Delegator | Delegation_Quality + Decision_Governance + Trust_Filter | Advisor involved + High engagement/decision governance |
| ARCH_RULE_005 | Overwhelmed Optimist | Financial_Confidence + Execution_Discipline + Financial_Agency | Medium confidence + Low execution or agency |
| ARCH_RULE_006 | Reactive Navigator | Spending_Control + Decision_Filter + Self_Regulation | Low control + Low decision filter + Low execution |
| ARCH_RULE_007 | Direction Seeker | Purpose_Orientation + Willingness | Low Q14/Q23 + Medium willingness |
| ARCH_RULE_008 | Financial Isolate | Stakeholder_Engagement + Financial_Continuity + Legacy_Awareness | Low Q21/Q22/Q16 |

**All 8 rules verbatim.** No archetype was invented.

---

## 3. Free-text conditions — structural translation required (GAP_ARCH_001/002/005)

All 8 rules have `primary_conditions` and `secondary_conditions` as **free-text prose**. Per AC 2026-06-15: no free-text interpreter permitted. These must be translated to atom grammar by AC.

The prose is **preserved verbatim** in the draft for AC reference during translation. **No structural translation was attempted by the recovery agent** — that would constitute synthesis.

**Complication (GAP_ARCH_005):** Some prose conditions reference raw Q-scores with band labels (e.g. `"High Q9/Q11/Q12"`, `"Low Q14/Q23"`). The atom grammar supports `qid/op/value` (numeric) but not `qid/band`. AC must extend the grammar, require Qn→ATTR mapping, or hybrid.

---

## 4. What was verbatim-extracted

| Element | Source | Verbatim / Interpreted / Gap |
|---|---|---|
| 8 archetype IDs + labels | `rules_engine.archetype_rules[*].archetype_rule_id + archetype` | Verbatim |
| 8 canonical_attribute_ids arrays | `rules_engine.archetype_rules[*].canonical_attribute_ids` | Verbatim |
| primary_conditions prose (8) | Same source | Verbatim (preserved as prose; structured form = gap) |
| secondary_conditions prose (8) | Same source | Verbatim (preserved as prose; structured form = gap) |
| Constitutional invariants (exactly 1, Identity wins, may coexist, tie-break mandatory) | Spec doc L23-28 + AC ruling 2026-06-15 | Verbatim |
| Atom grammar reference | Spec doc L61 | Verbatim (reuses contradiction_conditions vocabulary) |
| Boot invariants | Spec doc L63-70 | Verbatim (translated to machine-checkable form) |
| Output shape | Spec doc L79 | Verbatim |

---

## 5. Recovered derivations

**None.** All extraction was verbatim from `rules_engine.json` and the spec doc. Every gap is explicitly surfaced.

---

## 6. Cross-engine relationships

- **Archetype and Identity coexist.** Both may emit outputs. They are NOT hierarchically dependent — the engines run independently.
- **On conflict, Identity wins.** AC 2026-06-15 canonical resolution rule. This is a *display-layer* rule, not a compute-layer rule — both engines still emit their canonical outputs; the narrative/render layer resolves the conflict.
- **Archetype consumes ATTR bands and possibly Q-scores + contradictions.** No engine dependency on FLN or Identity for compute.
- **Downstream:** narrative_spec_v1 Section 1 (Mirror Statement) consumes archetype label.

---

## 7. Compatibility analysis

**Class: Forward Compatible.**

- Introduces new canonical output `archetype`. No historical row mutated.
- Older runtimes see fail-closed stub — no consumer contract broken.
- Public-contract addition only.

Transitivity: no engine upstream. Effective class = Forward Compatible.

---

## 8. Gaps surfaced (6)

| Gap | Detail | Blocking |
|---|---|---|
| **GAP_ARCH_001** | Structural translation of 8 primary_conditions | **Yes** |
| **GAP_ARCH_002** | Structural translation of 8 secondary_conditions | **Yes** |
| **GAP_ARCH_003** | 0 GVD coverage for archetype output | **Yes** |
| GAP_ARCH_004 | Tie-break policy specification | Yes |
| **GAP_ARCH_005** | Q-question band semantics (grammar extension question) | **Yes** |
| GAP_ARCH_006 | Multi-rule firing semantics | No |

---

## 9. Certification checklist Phase 2 (executable only after gap resolution + AC approval)

- [ ] Boot invariants: 8 rules, provenance matches rules_engine.archetype_rules row-for-row, atom references resolve
- [ ] Determinism: same ATTR bands + Q-scores → same archetype, always
- [ ] canonical_outputs_hash: archetype included
- [ ] Historical fixtures byte-identical
- [ ] GVD paydown: **N/A pending GAP_ARCH_003 resolution** — no CVCs currently unblock
- [ ] Rollback rehearsal: sandbox-deactivate archetype → returns to fail-closed stub
- [ ] No regressions outside archetype surface
- [ ] Structural translation completeness: all 8 primary + 8 secondary condition prose → atom grammar

---

## 10. Recommended AC review sequence

1. Resolve **GAP_ARCH_003** first (GVD coverage) — determines whether activation can proceed at all with empirical safety
2. Resolve **GAP_ARCH_005** (Q-band grammar) — foundational for translation
3. Resolve **GAP_ARCH_001+002** (structural translation of 16 conditions)
4. Resolve **GAP_ARCH_004** (tie-break)
5. Address **GAP_ARCH_006** (multi-rule firing) — non-blocking
6. Confirm compatibility class = Forward Compatible
7. Approve/reject the draft for Phase 2 activation

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. No manifest registered. Live system byte-identical.

---

## 11. Files produced

- `/app/memory/recovery_drafts/archetype_conditions_v1.draft.json`
- `/app/memory/recovery_drafts/archetype_conditions_v1.spot_audit.md` (this file)
