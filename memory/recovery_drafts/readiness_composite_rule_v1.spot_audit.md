# readiness_composite_rule_v1 — Recovery Draft Spot-Audit Memo

**Status:** Recovery draft complete. Phase 1 output. **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/readiness_composite_rule_v1.draft.json`
**Recovered by:** emergent_e1_agent under AC directive 2026-06-16
**Governance:** Artifact Recovery Amendment 2026-06-16 (Forward Compatible)
**Compatibility class at activation:** Forward Compatible

---

## 1. Extraction summary

| Recovered element | Source | Verbatim / Interpreted / Gap |
|---|---|---|
| 4-state target (READY_001..004) | `ffq_v3_readiness_composite_rule_spec.md` L13-17 | **Verbatim** |
| Atom grammar (`dim`/`band`/`dim_count_at_band`/`all_of`/`any_of`/`not`) | Spec doc L67-74 | **Verbatim** |
| Boot invariants (5) | Spec doc L76-82 | **Verbatim** (translated into machine-checkable form) |
| Evaluation order (`READY_004` → `READY_003` → `READY_002` → `READY_001`) | Spec doc L63 | **Verbatim** |
| 5 dimensions + ATTR IDs + thresholds | `rules_engine.json` § readiness_rules | **Verbatim** (all 5: Awareness, Willingness, Openness, Accountability, Capacity for Change) |
| High/Low thresholds per dim (`≥75` / `<50`) | Same | **Verbatim** |
| Medium threshold (50 ≤ v < 75) | — | **Recovered derivation** (mechanical complement of High/Low) |
| `canonical_invariant = exactly_one_composite_state` | `sprint5_engines.py` catalogue | **Verbatim** |
| Output shape (`state_id` + `state_label`) | Spec doc L91-92 | **Verbatim** |
| Internal per-dim availability (debug only) | Spec doc L91-92 | **Verbatim** |
| State-condition thresholds | — | **GAP — pending_ac_authorship** |

---

## 2. Recovered derivations (per AC guidance: mark as such, not constitutional rules)

| Derivation | Value | Rationale | Replaceable? |
|---|---|---|---|
| Medium band threshold per dimension | `50 ≤ v < 75` | Mechanical complement of certified High (`≥75`) + Low (`<50`) — no third certified band exists in the interval | Yes, if certified source later defines it differently |
| `evaluation_order` sort direction | strictest-first (Exceptional → Low) | Spec doc L63 lists this order verbatim; "first matching rule wins" (spec L79) requires strictest-first for deterministic dispatch | Yes, if certified source specifies otherwise |

Both flagged as `recovered_derivation` and replaceable in `readiness_composite_rule_v1.draft.json`.

---

## 3. GVD constitutional signal

50 CVCs analysed. Readiness state distribution:

| State | CVC count | % |
|---|---|---|
| READY_001 Low | 5 | 10% |
| READY_002 Medium | 35 | 70% |
| READY_003 High | 5 | 10% |
| READY_004 Exceptional | 5 | 10% |

**Interpretation:** All 4 states are certified and reachable. Medium is the modal outcome, consistent with a wide central threshold band. This distribution **constrains** the AC's choice of thresholds (GAP_002/003/004) but does not resolve them.

---

## 4. Gaps surfaced (5)

| Gap ID | Title | Blocking? | AC input required |
|---|---|---|---|
| READINESS_GAP_001 | Dimension set — 4 (DIMM) vs 5 (rules_engine) | Yes | Reconcile constitutional conflict |
| READINESS_GAP_002 | Exceptional threshold | Yes | Select from candidates A-D |
| READINESS_GAP_003 | High threshold | Yes | Select |
| READINESS_GAP_004 | Medium threshold | Yes | Select |
| READINESS_GAP_005 | `insufficient_information` handling | Yes | Choose treatment |

**No gap was invented or auto-resolved.** Every gap has explicit AC-input requirements.

---

## 5. Constitutional conflict flagged (GAP_001)

The most consequential gap. DIMM Section 9 (per spec doc reference) explicitly names 4 dimensions:
- Willingness, Capacity, Openness, Accountability

`rules_engine.json` certifies 5 dimensions:
- Awareness, Willingness, Openness, Accountability, Capacity for Change

**Two constitutional documents disagree.** This is not a gap in one source but a conflict between two. Per §6 of `ffq_v3_decisions.md` hierarchy, ambiguity requires STOP + report — never invent. This draft reports without resolving.

**Options for AC:**
1. Prefer DIMM (4 dims; Awareness excluded from composite).
2. Prefer rules_engine (5 dims; Awareness included).
3. Amend DIMM to align with rules_engine.
4. Amend rules_engine to align with DIMM.
5. Split: `behavioural_readiness` composite uses 4 dims; Awareness remains an internal signal fed elsewhere.

---

## 6. Compatibility analysis

**Class: Forward Compatible.**

- No historical canonical_outputs row is mutated (write-once inherited).
- Existing pipeline emits per-dimension bands internally today. Activation surfaces the composite as a new canonical output field `behavioural_readiness`.
- Older runtimes (pre-activation) return fail-closed stub — no consumer contract broken.
- Newer runtimes serving historical rows read `behavioural_readiness` if present; absent field is treated as pre-activation.
- Public-contract additions only.

Transitivity: no engine upstream in the recovery chain (hard_runtime_deps=[]). Effective class = Forward Compatible.

---

## 7. Certification checklist Phase 2 (executable only after gap resolution + AC approval)

- [ ] Boot invariants: loader validates 4 states, permutation evaluation order, default terminator, dim references
- [ ] Determinism: same 5 dim bands → same composite state, always
- [ ] canonical_outputs_hash: composite state included in canonical_outputs → hash reflects it
- [ ] Historical fixtures byte-identical: pre-activation rows continue to serve unchanged
- [ ] GVD paydown: readiness-specific CVCs flip from xfail→pass; expected paydown count = ≥4 (one per state) up to full 50 depending on cross-cutting coverage
- [ ] Rollback rehearsal: sandbox-deactivating readiness returns engine to fail-closed stub
- [ ] No regressions outside behavioural_readiness surface

---

## 8. Recommended AC review sequence

1. Resolve **GAP_001** (dim set 4-vs-5) — this determines every downstream threshold's shape
2. Resolve **GAP_002/003/004** (state thresholds) — select from candidates
3. Resolve **GAP_005** (insufficient_information treatment)
4. Confirm **§2 recovered derivations** are not new constitutional rules
5. Confirm **§6 compatibility class** = Forward Compatible
6. Approve/reject the draft for Phase 2 activation

FROZEN STATE preserved. No files placed under `/backend/v3/config/`. No manifest registered. Live system byte-identical.

---

## 9. Files produced

- `/app/memory/recovery_drafts/readiness_composite_rule_v1.draft.json`
- `/app/memory/recovery_drafts/readiness_composite_rule_v1.spot_audit.md` (this file)
