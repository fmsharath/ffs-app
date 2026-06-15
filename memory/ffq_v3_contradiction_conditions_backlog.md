# Backlog: Governed Artifact — `contradiction_conditions_v1.json`

**Owner pending:** to be assigned (likely ChatGPT Architecture Council + Emergent agent collaboration).
**Status:** OPEN — Sprint 4 ships without this artifact; runtime emits `contradiction_coverage: "partial"` until it lands.
**Created:** 2026-06-15
**Decision lineage:** User directive 2026-06-15 (Sprint 4 path B): *"Create a backlog item for a separate governed artifact: contradiction_conditions_v1.json, covering C001–C098. That artifact must go through the same workflow: mapping spec → review → generation → SHA lock → boot validation → freeze approval."*

---

## Problem

The certified `rules_engine.json` contains 98 contradiction rules. **6 are structured** (C093–C098, Cross-Question) and execute today. The other **92 are semantic prose**:

```
C001: "High score + Borrowing or credit as first fallback"
C002: "High score + I'm not sure as first fallback"
C003: "High confidence elsewhere + weak runway here"
...
```

These cannot be evaluated deterministically without an interpreter. Per Architecture Council ruling, **no free-text interpreter is permitted**.

## Solution shape (artifact contract)

A new governed JSON file: `/app/backend/v3/config/contradiction_conditions_v1.json`

For every `C001..C098`, define a structured condition the loader can evaluate without inference.

Proposed schema (open for review):

```json
{
  "schema_version": "1.0.0",
  "version": "1.0.0",
  "source_file": "<governed source — XLSX or hand-authored JSON>",
  "source_sha256": "<computed>",
  "generated_at": "<ISO8601>",
  "rules": {
    "C001": {
      "executable": true,
      "all_of": [
        { "qid": "Q1", "op": ">=", "value": 5 },
        { "qid": "Q1", "option_label_contains": "Borrowing or credit" }
      ]
    },
    "C002": {
      "executable": true,
      "all_of": [
        { "qid": "Q1", "op": ">=", "value": 5 },
        { "qid": "Q1", "option_label_contains": "I'm not sure" }
      ]
    },
    ...
  }
}
```

### Atom grammar (proposed)

| Atom | Meaning |
|---|---|
| `{ "qid": "Qn", "op": ">=\|<=\|>\|<\|==\|!=", "value": int }` | Score comparison against the user's normalized 1..7 score |
| `{ "qid": "Qn", "option_id": "opt_n" }` | Option-id match (exact) |
| `{ "qid": "Qn", "option_label_contains": "<substring>" }` | Option label substring match (deterministic, case-insensitive) |
| `{ "attr_id": "ATTR_X", "band": "High\|Medium\|Low" }` | ATTR Store band check (cross-engine; only available after ATTR aggregation) |
| `{ "all_of": [<atoms>] }` | Conjunction |
| `{ "any_of": [<atoms>] }` | Disjunction |
| `{ "not": <atom> }` | Negation |

No free-form prose. No regex against `condition` strings. Every atom is a typed structured predicate.

## Workflow (mirroring CAD / RE / GVD freeze)

1. **Mapping Spec** — `/app/memory/ffq_v3_contradiction_conditions_mapping_spec.md`
   - Authored by Emergent agent + reviewed by Architecture Council.
   - For each of the 92 prose conditions, propose a structured atom set.
   - Document any conditions that cannot be made structured without changing the rule semantically — those rules must be re-certified with new prose, not interpreted.
2. **Generation** — convert prose → JSON via approved spec. Compute SHA-256 of both source and output.
3. **Spot Audit** — write spot audit MD to `/app/memory/ffq_v3_contradiction_conditions_spot_audit.md` (parallels Sprint 3 spot audit). 5–10 representative rules per category.
4. **Freeze approval** — Architecture Council explicit FREEZE before code wires it.
5. **SHA-lock** — register `contradiction_conditions@1.0.0` in `config_manifest.json` with the same compatibility matrix as other configs.
6. **Boot validation** — extend `v3/config/loader.py`:
   - File present + SHA matches manifest
   - Every C001..C098 has an entry
   - Every atom in every rule passes schema validation
   - Every `qid` referenced exists in FFQ Master
   - Every `option_label_contains` / `option_id` resolves against the actual question's options (fail closed if no option matches)
   - Every `attr_id` exists in CAD
   - Fail closed on any violation.
7. **Evaluator update** — extend `v3/services/contradiction_evaluator.py` to honour the structured atoms. The legacy "Cross-Question parse" path stays for backward provenance; new path is data-driven from `contradiction_conditions.json`.
8. **Coverage stamp** — when ≥98 rules are executable, pipeline emits `contradiction_coverage: "full"`. As long as any rule remains non-executable, it stays `partial`.
9. **GVD reconciliation** — re-run `pytest backend/v3/tests/`; remove freshly-passing CVCs from `GVD_AWAITING_SPRINT_4_5` set in the same PR (strict-xfail enforces this).

## Boot invariants added by this artifact

- `contradiction_conditions.case_count == 98` (one structured rule per C001..C098)
- Every `option_label_contains` substring must yield at least one match in the referenced question's options (else fail closed — the rule could never fire and is buggy)
- Every `ATTR_*` referenced must exist in CAD
- All conditions executable OR explicitly marked `{"executable": false, "reason": "<governed text>"}`

## Risks / dependencies

- Some prose conditions reference rule semantics that don't map cleanly to a single Q-score + option-label combination (e.g. *"High confidence elsewhere + weak runway here"* refers to multiple ATTRs across multiple questions). These need decomposition into multiple atoms and may surface as Architecture Council escalations.
- Option-label matching is sensitive to FFQ Master option text. If FFQ Master is ever re-certified with edited option labels, this artifact must be re-certified too. Encode that dependency in the manifest version_compatibility matrix.

## Success criteria

When this artifact lands and freezes:
- `pytest backend/v3/tests/test_sprint4.py` reports `pending_structured_condition_count == 0`.
- Every assessment's `/finalize` response emits `contradiction_coverage: "full"`.
- The 6 currently-fired Cross-Question rules continue firing identically (regression safety).
- New rules fire only when their structured atoms hold against the snapshot.
- GVD CVCs depending on Question-Level contradictions begin flipping from xfail → pass.

## Out of scope for this artifact

- Reflection Gap ordering changes (Sprint 4 already implements max-3 severity-ranked).
- DI / BCON / Identity engines (Sprint 5).
- Modular Context Modules (Sprint 6+).
