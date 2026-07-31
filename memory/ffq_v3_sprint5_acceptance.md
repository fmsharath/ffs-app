# Sprint 5 — Scaffolding Acceptance (Drafts-first + Fail-Closed Stubs)

**Status:** ✅ SCAFFOLDING COMPLETE — engines non-executable pending governed artifacts.
**Date:** 2026-06-15
**Constitutional posture:** Architecture Council approved path (c) then (b) — *"Do not invent derivation logic or heuristic mappings."*

---

## Forensic finding (basis for scaffolding-only Sprint 5)

After inspecting DIMM v1.0 Draft · CTT v1.0 Draft · DFMRS v2.0 · AINC v2.0 · `rules_engine.json` (all frozen artifacts available), no certified mapping content exists for:

| Engine | DIMM names this matrix | Content located? |
|---|---|---|
| Financial Identity | "FLN → Financial Identity Matrix" | ❌ Absent — DIMM names it, no artifact carries it |
| Primary FLN | "Reflection Gap → FLN Matrix" | ❌ Absent |
| Financial Age confidence | (implied by AINC schema) | ❌ Absent |
| Behavioural Readiness composite | "FLN → Readiness Matrix" | ❌ Absent |
| Archetype | `archetype_rules.primary_conditions` | 🟡 Prose only (same wall as C001–C092) |

Sprint 5 SCAFFOLDING-ONLY ships per AC ruling.

---

## What landed

### 1. Five governed mapping spec drafts (`/app/memory/`)
- `ffq_v3_fln_identity_mapping_spec.md`
- `ffq_v3_reflection_gap_fln_mapping_spec.md`
- `ffq_v3_archetype_conditions_spec.md`
- `ffq_v3_readiness_composite_rule_spec.md`
- `ffq_v3_financial_age_confidence_rule_spec.md`

Each spec follows the same governance workflow as `gvd@1.0.0` / `contradiction_conditions_v1.json` backlog:
> mapping spec → review → generation → SHA lock → boot validation → freeze approval

Each documents constitutional invariants (exactly-1 Identity / FLN / Archetype / Readiness state / Confidence label, tie-break policy mandatory, no Secondary FLNs, Identity wins over Archetype on conflict), proposed atom grammar, boot invariants, open architectural questions for AC review, and success criteria.

### 2. Sprint 5 engine stubs (`v3/services/sprint5_engines.py`)
A single catalogue (`SPRINT5_ENGINE_CATALOGUE`) maps each engine key to its `missing_artifact` + `spec_path` + `canonical_invariant`. Five evaluate_* stubs return a uniform fail-closed record:
```json
{
  "executable": false,
  "reason": "pending_artifact:<artifact_file>",
  "missing_artifact": "<artifact_file>",
  "specification": "<memory spec path>",
  "depends_on": "<upstream engine>",
  "canonical_invariant": "<constitutional rule>",
  "output": null
}
```

### 3. Pipeline integration
`scoring_pipeline.run_pipeline` now chains all 5 Sprint 5 stubs after Sprint 4 outputs. The result dict gains 5 new top-level keys (`primary_fln`, `financial_identity`, `archetype`, `behavioural_readiness`, `financial_age_confidence`) plus `sprint5_engine_status` block — all currently `executable: false`.

`replay_fingerprint` is computed AFTER Sprint 5 stubs are added, so the canonical replay invariant covers the full Sprint 5 surface. Stubs being byte-stable means determinism holds today and continues to hold when stubs flip to real outputs.

### 4. `/finalize` API contract
Forward-compatible: every response carries the 5 new top-level Sprint 5 fields + a `sprint5_engine_status` dict. When an engine is wired, its top-level field gets new keys (per its spec) and the status entry flips `executable: true`. **No schema migration required.**

### 5. Persistence schema
`v3_pipeline_runs` now records all 5 Sprint 5 outputs + the engine status block. When an artifact is wired, only the per-engine sub-document grows — collection schema is unchanged.

### 6. Tests (`backend/v3/tests/test_sprint5.py`)
**15 new tests covering:**
- Catalogue completeness (5 engines, exact artifact names, on-disk spec presence)
- Stub fail-closed posture (every engine returns `executable: false`)
- No-invention guarantee (forbidden keys like `identity_id`, `fln_id`, `archetype`, `age`, `confidence` MUST NOT appear in stub output)
- Pipeline emits all 5 stubs deterministically
- Replay invariant holds with stubs in place
- **Forward-compatibility tripwire** — `TestForwardCompatibilityTripwire.test_no_engine_silently_became_executable` will fail loudly when ANY engine flips to executable, forcing engineer acknowledgement in the same PR (Sprint 5 equivalent of GVD strict-xfail discipline)

### 7. Suite totals: **68 passed, 38 xfailed.**
- Sprint 3 boot + ATTR Store + GVD baseline: unchanged
- Sprint 4 contradictions/reflection gaps/opportunities/leads/follow-ups: unchanged
- Sprint 5 scaffolding: 15 new tests all green

### 8. Live verification through `/api/v3/assessments/{id}/finalize`
```
=== Sprint 5 engine status block ===
  financial_identity       executable=False missing=fln_identity_mapping_v1.json
  primary_fln              executable=False missing=reflection_gap_fln_mapping_v1.json
  archetype                executable=False missing=archetype_conditions_v1.json
  behavioural_readiness    executable=False missing=readiness_composite_rule_v1.json
  financial_age_confidence executable=False missing=financial_age_confidence_rule_v1.json
```
Each field surfaces the exact memory path to its mapping spec. Front-end / CRM / Admin Portal can render "Awaiting certification" states today without any guesswork.

---

## Architecture Council items honoured

| AC directive | How it landed |
|---|---|
| No invention of derivation logic | All 5 engines return fail-closed records. Pytest `test_no_invention` enforces no forbidden output keys. |
| Mark Sprint 5 blocked + surface exact missing artifact | `missing_artifact` + `specification` fields in every stub response + status block. |
| Forward-compatible hooks (no schema rewrites) | Single catalogue drives both pipeline + status block. When artifact lands, only the per-engine evaluate_* changes. |
| Fail-closed posture | If any required mapping is absent, engine remains non-executable. No heuristics. |
| 5 mapping spec drafts published | All 5 in `/app/memory/`, ready for Architecture Council review. |

---

## What unblocks each engine

Drop the certified JSON at `/app/backend/v3/config/<artifact>.json`, add the manifest entry, replace the corresponding `evaluate_*` stub with the artifact-driven implementation. The status block + tripwire test surface the progress automatically.

Each artifact can be wired INDEPENDENTLY — no inter-dependency in the scaffolding even though `financial_identity` depends on `primary_fln` (the catalogue records the dependency for the Architecture Council, but stubs are independent).

---

## What's NOT in Sprint 5 (out of scope, deferred)

- The certified mapping content itself (Architecture Council deliverable).
- AI narrative generation around Identity / FLN (Sprint 6 AINC).
- Modular Context Modules (Advisor / Family / Goal) — Sprint 6+ per AC.
- CRM integration of `lead_signals_internal` (Sprint 7).
