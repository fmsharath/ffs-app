# Sprint 5+ Engine Activation Workflow (governed, immutable)

**Status:** ✅ APPROVED by user 2026-06-15.
**Scope:** Every Sprint 5 engine artifact AND `contradiction_conditions_v1.json` (Sprint 4 backlog).
**Last reviewed:** 2026-06-15

---

## The 7-step activation loop

For every certified governed artifact (1 of the 5 Sprint 5 specs OR `contradiction_conditions_v1.json`):

```
1. Generator (deterministic XLSX→JSON or JSON-from-spec; SHA computed)
        ↓
2. Spot Audit (markdown report; rows audited, checks performed, SHAs, anomalies, freeze recommendation)
        ↓
3. FREEZE (explicit user/AC approval — no code merges before this)
        ↓
4. Manifest registration (configs.<artifact_key> + version_compatibility matrix updates)
        ↓
5. Boot Invariants (loader extends with artifact-specific checks; fails closed on any violation)
        ↓
6. Engine Activation (corresponding evaluate_* stub swapped for data-driven impl;
                     EXPECTED_ENGINES_NOT_YET_EXECUTABLE entry removed in SAME PR)
        ↓
7. GVD xfail Paydown (any CVCs now passing removed from GVD_AWAITING_SPRINT_4_5 in SAME PR;
                     strict-xfail enforces this discipline)
```

## Hard rules

- **Engines may be activated independently.** No inter-dependency in scaffolding even when one engine logically depends on another (e.g. Identity ← FLN). The catalogue records dependency for governance but stubs are decoupled.
- **No PR may**:
  - Skip the spot audit step
  - Add a new engine to `EXPECTED_ENGINES_NOT_YET_EXECUTABLE` without a documented blocking artifact + spec path
  - Add a new CVC to `GVD_AWAITING_SPRINT_4_5` without a documented engine dependency
  - Activate an engine without removing its tripwire entry in the same PR
  - Activate an engine without paying down any newly-passing GVD xfails in the same PR
- **Failure on any boot invariant** at startup means the app refuses to serve. The activated engine's tests fall back to the previous build state until the violation is fixed.

## What the main agent commits to per activation

For each artifact handover, expect:
1. `/app/scripts/<artifact>_generate.py` — deterministic generator
2. `/app/memory/<artifact>_spot_audit.md` — full audit + freeze recommendation
3. `/app/backend/v3/config/<artifact>.json` — frozen JSON
4. `/app/backend/v3/config/config_manifest.json` — extended entry + compatibility
5. `/app/backend/v3/config/loader.py` — new boot invariants
6. `/app/backend/v3/services/<engine>.py` — activated evaluator
7. `/app/backend/v3/tests/test_sprint5.py` (or test_sprint4.py for contradictions) — tripwire entry removed + new positive tests
8. `/app/memory/PRD.md` + activation-specific acceptance doc

Each handover is a single PR / single commit reviewable in isolation.

## Suggested ordering (lowest-risk first)

1. `financial_age_confidence_rule_v1.json` — single table, 3 rules, smallest atom surface
2. `readiness_composite_rule_v1.json` — single table, 4 rules, ≤5 dims
3. `archetype_conditions_v1.json` — 8 rules, ATTR-band atoms
4. `reflection_gap_fln_mapping_v1.json` — 10 FLNs, contradiction-id atoms
5. `fln_identity_mapping_v1.json` — 7 identities, depends on (4)
6. `contradiction_conditions_v1.json` — 92 rules, biggest single artifact, but every certified rule pays down GVD CVCs
