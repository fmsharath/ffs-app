# Q-Band Grammar Spec v1 (Draft) — R02 Deliverable

**Status:** Draft. Provisional AC Approval (R02). **NOT ACTIVATED.**
**Location:** `/app/memory/recovery_drafts/q_band_grammar_spec_v1.draft.md`
**Authored under:** AC directive to close R02 with the constraint set: *normative, deterministic, backward compatible; operators/bands/precedence/validation rules only; no behavioural changes; no engine activation.*
**Scope:** Extends the existing atom grammar with a single new atom shape — `{qid, band}` — matching G01 provisional verdict (Hybrid). Adds no new behavioural rules, no new engine capability, and does not modify any existing atom or evaluator.
**Compatibility class:** **Backward Compatible.** Every atom shape previously accepted remains accepted with byte-identical semantics. The extension is additive.
**Governance:** FROZEN STATE preserved. No engine draft moved. No manifest changed. Baseline `167 passed / 38 strict xfailed` unchanged.

---

## 1. Purpose & non-goals

**Purpose.** Provide a normative, deterministic, machine-checkable specification for the `{qid, band}` atom so that G07 (structural translation of free-text prose) can proceed against a stable grammar target. Establish operators, bands, precedence, and validation rules that any downstream evaluator must implement identically.

**Non-goals.** This spec **does not**:
- Translate any prose condition into structured form (that is G07 work).
- Change the semantics of any existing atom (`{attr_id, band}`, `{qid, op, value}`, `{contradiction_rule_id, fired}`, `{pillar, op, value}`, `{dim, band}`, `{dim_count_at_band}`, `{reflection_gap_label}`, `all_of/any_of/not`).
- Introduce new logical composers.
- Alter any engine's canonical output shape.
- Register any manifest entry, hash, or activation gate.
- Assert any behavioural rule about *when* a Q-band atom is required — only *how* to express one deterministically.

---

## 2. Provenance & backward-compatibility floor

The floor is the union of atom vocabularies already recorded in Sprint 5 recovery drafts:

| Origin draft | Atom(s) contributed |
|---|---|
| `readiness_composite_rule_v1` | `{dim, band}`, `{dim_count_at_band}` |
| `fln_identity_mapping_v1` | `{attr_id, band}`, `{qid, op, value}`, `{contradiction_rule_id, fired}`, `{pillar, op, value}` |
| `reflection_gap_fln_mapping_v1` | `{reflection_gap_label}`, `{contradiction_rule_id, fired, rank_max}` |
| Shared (all drafts) | Logical composers: `all_of`, `any_of`, `not` |

**Backward-compatibility invariant.** For every existing atom `A`, the extended grammar accepts `A` with byte-identical semantics as before. No atom is renamed, retyped, or reordered. No composer is redefined. Existing rule catalogues (readiness, FLN, identity) remain valid under this spec without modification.

---

## 3. New atom — `{qid, band}`

### 3.1 Canonical form

```json
{ "qid": "Q<n>", "band": "<band_label>" }
```

- `qid` — string, matches pattern `^Q(1|[1-9][0-9]{0,1})$` (Q1..Q99). At validation time, `qid` MUST resolve to a certified question in `rules_engine.json` question catalogue.
- `band` — string, one of the certified band labels defined in §4.

### 3.2 `band` set-form

```json
{ "qid": "Q<n>", "band": { "any_of": ["<label>", "<label>", ...] } }
```

- Sugar for "band ∈ set". Semantically equivalent to `{"any_of": [{"qid":"Q<n>","band":"<a>"}, {"qid":"Q<n>","band":"<b>"}, ...]}`.
- Mirrors the existing readiness `{dim, band: {any_of:[...]}}` shape exactly for grammatical consistency.

### 3.3 Negation

Negation MUST be expressed via the existing `not` composer:

```json
{ "not": { "qid": "Q<n>", "band": "High" } }
```

No new negation operator introduced.

### 3.4 What the atom does not do

- Does not implicitly resolve to `{qid, op, value}` — the two atoms coexist; consumers pick the shape that matches their reference.
- Does not carry any evaluation-time side effect.
- Does not introduce fuzziness, tolerances, or partial matches. Band membership is a total function on the certified numeric ranges (§4.2).

---

## 4. Certified bands

### 4.1 Band label enum

Exactly three band labels are certified for Q-questions:

| Label | Canonical form | Case | Aliases permitted at authoring time |
|---|---|---|---|
| High | `"High"` | Title case | None (strict) |
| Medium | `"Medium"` | Title case | None (strict) |
| Low | `"Low"` | Title case | None (strict) |

**Invariants:**
- Case-sensitive at runtime. Authoring tools MAY normalise; runtime MUST NOT.
- No fourth label (no "Very High", "Neutral", "Unknown"). Insufficient/missing evidence is a *response snapshot* concern, not a band concern; it flows through `null` and is handled per-engine per G10.

### 4.2 Numeric ranges per Q-question

Per-Q-question numeric-to-band mapping is authored as a **certified table** derived from `rules_engine.json` question definitions. Every Q-question that appears in any archetype/contradiction rule MUST have an entry.

**Table schema (normative):**

```json
{
  "qid": "Q<n>",
  "response_scale": "<1..5|1..7|numeric_open|categorical_ordinal>",
  "band_thresholds": {
    "High":   { "op": ">=", "value": <numeric or ordinal position> },
    "Medium": { "op": "range", "min_inclusive": <n>, "max_exclusive": <m> },
    "Low":    { "op": "<",  "value": <numeric or ordinal position> }
  },
  "null_policy": "band_undefined_on_null"
}
```

**Invariants:**
- The three bands MUST partition the entire response domain — no overlap, no gap. Boot-invariant check: for every certified `qid`, the union of {High, Medium, Low} ranges equals the response domain and pairwise intersection is empty.
- Thresholds are inclusive/exclusive per the operators shown. Reserved operators for thresholds: `>=`, `>`, `<=`, `<`, `range` (with `min_inclusive` + `max_exclusive`), `in` (for categorical_ordinal scales).
- `null_policy` is fixed to `band_undefined_on_null`: if a response is `null`, the atom evaluates to **undefined**; the containing composer treats undefined per §6.

**Authoring responsibility.** The full `Q<n> → band_thresholds` certified table is a separate deliverable (`q_band_thresholds_v1.json`, to be authored under R05/R08 gates as part of translation Batch 2 preparation). This spec fixes the schema and invariants only. Absence of a certified `qid` entry MUST cause boot-invariant failure at any activation gate that references that `qid`.

---

## 5. Operators (grammar-level)

The spec introduces **no new operators**. All operators below are the existing set, restated normatively for the `{qid, band}` atom's authoring surface.

### 5.1 Atom-level operators (used only inside `band_thresholds` at threshold-table authoring time; not at rule-condition time)

| Operator | Applies to | Semantics |
|---|---|---|
| `>=` | numeric / ordinal | ≥ |
| `>` | numeric / ordinal | > |
| `<=` | numeric / ordinal | ≤ |
| `<` | numeric / ordinal | < |
| `range` | numeric / ordinal | `min_inclusive ≤ x < max_exclusive` |
| `in` | categorical_ordinal | x ∈ enumerated set |

Rule authors DO NOT use these operators inside a rule condition. They appear once, in the certified `q_band_thresholds_v1.json` table.

### 5.2 Composers (rule-condition surface)

Existing, unchanged:

| Composer | Arity | Semantics |
|---|---|---|
| `all_of` | list ≥ 1 | Every child TRUE |
| `any_of` | list ≥ 1 | At least one child TRUE |
| `not` | single | Child evaluates to FALSE |

The `{qid, band}` atom composes with these exactly like every existing atom.

### 5.3 Forbidden operators

- No `xor`, `nor`, `iff`, `implies`, `count_of`, `sum_of` at the rule-condition surface.
- No inline arithmetic (`+`, `-`, `*`, `/`).
- No inline comparisons across atoms (e.g., "Q9 band > Q10 band" — MUST be expressed as two atoms in `all_of`).
- Any composer/operator not enumerated in §5.1 or §5.2 MUST cause boot-invariant failure.

---

## 6. Evaluation semantics & precedence

### 6.1 Determinism invariant

For any fixed response snapshot and fixed rule condition, evaluation MUST produce identical output on every execution and every host. No time-dependent, random, or environment-dependent behaviour permitted.

### 6.2 Truth-value domain

Every atom and every composer evaluates to a value in `{TRUE, FALSE, UNDEFINED}`.

- **TRUE / FALSE:** standard.
- **UNDEFINED:** result when the atom's referent is `null` in the response snapshot (`null_policy` for `{qid, band}`; existing null policies for other atoms remain in force). No coercion to FALSE at atom level.

### 6.3 Composer semantics under UNDEFINED

Three-valued logic (deterministic Kleene-style):

| Composer | Table |
|---|---|
| `all_of([c1, c2, ...])` | TRUE if all children TRUE; FALSE if any child FALSE; else UNDEFINED |
| `any_of([c1, c2, ...])` | FALSE if all children FALSE; TRUE if any child TRUE; else UNDEFINED |
| `not(c)` | TRUE if c FALSE; FALSE if c TRUE; UNDEFINED if c UNDEFINED |

**Rule-level lift.** If a rule's top-level condition evaluates to UNDEFINED, the rule DOES NOT fire. This preserves the fail-closed contract without inventing a new semantic.

### 6.4 Precedence

No implicit precedence. Evaluation order is determined by JSON tree structure. Authoring MUST use explicit `all_of` / `any_of` nesting rather than implicit precedence. Any evaluator MUST perform a strict recursive descent; no operator-precedence rearrangement.

### 6.5 Short-circuit permitted, not required

Evaluators MAY short-circuit `all_of` on first FALSE / `any_of` on first TRUE for performance, PROVIDED short-circuit does not observably change output. UNDEFINED handling MUST match §6.3 regardless of short-circuit — an `all_of` with one FALSE and one UNDEFINED still evaluates to FALSE (not UNDEFINED), and short-circuit on the FALSE is safe.

### 6.6 Ordering of children

Children of `all_of` / `any_of` are **unordered sets** for semantic purposes. Two rules with the same child multiset MUST produce identical results. Determinism does not depend on child order; authoring tools MAY sort children canonically for hash stability.

---

## 7. Validation rules (normative)

Every rule condition using `{qid, band}` MUST pass all validation rules below at rule-load time (boot invariant). Any failure MUST cause the containing engine to refuse activation.

### V1 — qid resolves

`qid` MUST match `^Q(1|[1-9][0-9]{0,1})$` and MUST have a certified entry in `q_band_thresholds_v1.json`.

### V2 — band is certified

`band` MUST be one of `"High"`, `"Medium"`, `"Low"` (strict case). In set-form, every element MUST be one of these three; duplicates in the set-form list MUST NOT change semantics (set-equality collapses duplicates) but SHOULD be flagged at authoring time.

### V3 — threshold table completeness

Every `qid` referenced by any active rule MUST have a `band_thresholds` entry that partitions the response domain (see §4.2 invariants).

### V4 — no runtime type coercion

The evaluator MUST reject responses that are typed inconsistently with the `response_scale` declared in the threshold table. String `"3"` and integer `3` are NOT interchangeable at runtime.

### V5 — no free-text

Neither the atom body nor the threshold table may reference prose. Any string field except `qid` value, `band` label, and enumerated operator names causes validation failure.

### V6 — no dynamic construction

`qid` and `band` MUST be literal strings in the rule JSON. No template expansion, no variable substitution, no computed atom keys at runtime.

### V7 — composer arity

`all_of` and `any_of` MUST have ≥ 1 child. `not` MUST have exactly 1 child. Zero-arity composers are ill-formed.

### V8 — no self-reference

A rule condition tree MUST be acyclic. Cycles (including via referenced sub-conditions if any future syntax adds them — none currently) cause validation failure.

### V9 — declared-not-used and used-not-declared

- Every `qid` in `q_band_thresholds_v1.json` referenced by at least one rule at activation time SHOULD be flagged if unused (advisory).
- Every `qid` referenced by a rule MUST be declared in `q_band_thresholds_v1.json` (mandatory; V1 subsumes).

### V10 — backward-compatibility check

Loader MUST accept every existing rule catalogue (readiness, FLN, identity draft) that uses only pre-R02 atoms without modification. Any regression in loader acceptance is a boot-invariant failure.

---

## 8. Interaction with existing atoms

| Existing atom | Interaction with `{qid, band}` |
|---|---|
| `{attr_id, band}` | Independent. Both may appear in the same rule. Coexist under composers. |
| `{qid, op, value}` | Independent. Both may reference the same `qid`. Rule authoring MAY prefer `{qid, band}` for consistency with prose but is NOT required to migrate existing atoms. |
| `{contradiction_rule_id, fired}` | Independent. |
| `{pillar, op, value}` | Independent. |
| `{dim, band}` | Independent. `dim` and `qid` inhabit disjoint namespaces (dim = readiness dimension; qid = question). Any confusion is caught by V1. |
| `{dim_count_at_band}` | Independent. Does not extend to `{qid_count_at_band}`; that would require a separate spec revision. |
| `{reflection_gap_label}` | Independent. |
| `all_of` / `any_of` / `not` | The new atom composes exactly like existing atoms. §6.3 truth tables apply. |

**No atom is deprecated. No atom is superseded.**

---

## 9. Hash & determinism implications

The `{qid, band}` atom's canonical JSON serialisation participates in `canonical_outputs_hash` and any rule-source hash exactly like existing atoms. Requirements:

- **Key ordering.** JSON serialisation for hashing MUST use sorted keys (already the runtime hash policy in `runtime_hash.py`).
- **Whitespace.** Canonical serialisation MUST use no insignificant whitespace when hashing.
- **String encoding.** UTF-8, NFC-normalised. Band labels are ASCII-only per §4.1 so NFC is a no-op for them.
- **No implicit fields.** The atom MUST NOT carry any implicit fields (no `_id`, no timestamps, no evaluator hints). Extra keys cause validation failure.

These are re-statements of existing hash-infrastructure invariants; they are called out here to make the new atom's participation explicit.

---

## 10. Boot invariants (extension summary)

Loader MUST verify at boot:

1. Every certified `qid` in `q_band_thresholds_v1.json` has non-overlapping, gap-free partition into {High, Medium, Low} across its declared response domain.
2. Every `{qid, band}` atom in every active rule catalogue passes V1..V10 above.
3. No atom shape outside the enumerated set is present.
4. No composer outside `all_of` / `any_of` / `not` is present.
5. Backward-compatibility floor (§2) unchanged: every pre-R02 atom in every pre-R02 rule catalogue loads without diff.

Any failure MUST return `activation_refused` with a machine-readable reason code.

---

## 11. What R02 does NOT authorise

The following remain **pending explicit final AC review** — this spec must not be misread as unlocking them:

- **G07 structural translation batches** — pending R08 per-batch atomic activation.
- **Q-band threshold table (`q_band_thresholds_v1.json`)** — the numeric ranges per `qid` are a separate deliverable; this spec fixes only the schema.
- **Engine activation** — no engine draft moves; no manifest entry created.
- **Behavioural changes** — no rule fires differently, no canonical output changes shape, no compat class shifts.
- **R01 empirical replay** — independent, still pending.

---

## 12. Rollback semantics

If the spec is later revised and R02 rescinded, rollback is trivial: no rule catalogue depends on `{qid, band}` at present. Removing the atom from the accepted set restores exact pre-R02 loader behaviour. Rollback is byte-identical to state prior to this spec.

---

## 13. Certification checklist (executed at first engine activation that uses `{qid, band}`)

- [ ] Loader accepts a canonical `{qid, band}` atom in a test-only rule fixture.
- [ ] Loader rejects malformed `{qid, band}` atoms per V1..V10 with correct reason codes.
- [ ] Truth-table for §6.3 verified across `TRUE × FALSE × UNDEFINED` inputs for `all_of`, `any_of`, `not`.
- [ ] Backward-compatibility: every pre-R02 rule catalogue loads byte-identically.
- [ ] Hash stability: two evaluators produce identical canonical serialisation for identical rule.
- [ ] No regression outside grammar-loader surface; test baseline 167/38 preserved.

The checklist is executed *when the first engine using `{qid, band}` proceeds to Phase 2 activation*, not as part of R02 itself.

---

## 14. Files produced

- `/app/memory/recovery_drafts/q_band_grammar_spec_v1.draft.md` (this spec)

No files placed under `/backend/v3/config/`. No manifest registered. Live system byte-identical.

---

## 15. Cross-references

- `_cross_artifact_gaps.md#g01-q-band-operator-grammar-extension` — group definition.
- `_ac_decisions_ledger.md#g01` — provisional verdict (Hybrid).
- `_ac_decisions_ledger.md#r02` — this spec's approval gate.
- `archetype_conditions_v1.spot_audit.md §3, §8` — motivating usage (16 conditions).
- `contradiction_conditions_v1.spot_audit.md §4, §8` — motivating usage (92 Q-Level rules).
- `readiness_composite_rule_v1.draft.json §atom_grammar` — sibling atom vocabulary (backward-compat floor).
- `fln_identity_mapping_v1.draft.json §atom_grammar` — sibling atom vocabulary (backward-compat floor).
- `ffq_v3_engine_activation_workflow.md` — 8-step atomic activation loop referenced by §13.
