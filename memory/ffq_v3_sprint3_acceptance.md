# Sprint 3 — Implementation Acceptance

**Status:** ✅ COMPLETE (including Sprint 3 Upgrade — 50-case GVD + Canonical Replay).
**Date:** 2026-06-15
**Constitutional posture:** Architecture Council approved (Option A — FREEZE + 50-case GVD upgrade).

---

## Sprint 3 Upgrade — 50-case GVD regression firewall + Canonical Replay

### GVD ingestion (byte-for-byte verified)
- `/app/scripts/v3_sprint3_gvd_convert.py` deterministically converts `FFQ_Golden_Validation_Dataset_v1_0.xlsx` and verifies the result against the certified `ffq_gvd_v1_0.json`. Both SHAs locked.
- New manifest entry `configs.gvd@1.0.0` (json sha `7a475c0228491abf32a707ae148f6a9f17a8802ffe28c969f40ff0c2e909182d`, source xlsx sha `d3d6923967fddae882b0689199961aa4233c2f78322f2205b96ca5b16e575519`).
- `version_compatibility["gvd@1.0.0"]` requires ffq_master@3.0.0 + rules_engine@3.0.0 + cad@1.0.0.
- Loader extended with new boot invariants: gvd.case_count == 50, every GVD ATTR reference resolves in CAD, every input Q-id resolves in FFQ Master. Fails closed on violation.
- `assessment_runtime_hash` now includes `gvd_json_sha` in the composite — historical assessments are bound to the exact GVD version they were certified against.

### Canonical Replay invariant (per AC directive)
- `scoring_pipeline.compute_replay_fingerprint(result)` produces SHA-256 of canonical-sorted-key JSON of the pipeline result. Same inputs → byte-identical fingerprint, guaranteed.
- Persisted on every `v3_pipeline_runs` record + surfaced in `/finalize` API response.
- Pytest invariants:
  - `test_replay_fingerprint_deterministic_mixed` (synthetic)
  - `test_replay_fingerprint_deterministic_gvd_case` (GVD CVC_001)
  - `test_different_inputs_different_fingerprint` (negative control)
- Production-verified: re-finalize on same snapshot returned the same `replay_fingerprint=f810e9e2…`; derivation_seq incremented (append-only ATTR Store).

### 50-case GVD baseline locked
The harness is the regression firewall. **Current baseline: 12 PASS, 38 strict-xfail** awaiting Sprint 4/5 engines.

| Status | Count | CVCs |
|---|---:|---|
| PASS (ATTR bands match certified) | 12 | CVC_011, 014, 021, 022, 031, 033, 034, 046, 047, 048, 049, 050 |
| `xfail(strict=True)` awaiting Sprint 4 (Contradictions, Reflection Gaps, BCON) or Sprint 5 (DI Sub-engines) | 38 | CVC_001–010, 012, 013, 015–020, 023–030, 032, 035–045 |

`strict=True` means any xfailed case that starts passing FAILS the suite — forcing the engineer to remove it from the baseline set in the same PR. Drift in either direction (PASS → FAIL, or XFAIL → XPASS) is a visible signal.

### Test suite final score
```
34 passed, 38 xfailed in 0.39s
```
- 5 normalization unit tests
- 6 loader boot-invariant tests
- 4 pipeline edge-case tests
- 3 canonical replay invariant tests
- 4 synthetic golden tests
- 12 GVD CVCs passing (baseline)
- 38 GVD CVCs strict-xfail (Sprint 4/5 targets)

### Confidence contract (Sprint 5 prerequisite — locked now)
Per Architecture Council:
- `Financial Age` = exactly one integer (e.g. `42`).
- `Confidence` = exactly one label (`"High" | "Medium" | "Low"`).
- **No age ranges, no probabilistic spreads.** Confidence describes certainty, not multiple possible ages.
- This contract is baked into the Version Ledger + ATTR Store now so Sprint 5 inherits it without scope drift.

---

## What landed in Sprint 3 (core)

### 1. Frozen configuration artefacts
| File | Version | SHA-256 |
|---|---|---|
| `/app/backend/v3/config/cad.json` | cad@1.0.0 | `bf75b1393d846561131038d17cc4c898f4d329bebf9858382dc48eda9a5395b5` |
| `/app/backend/v3/config/rules_engine.json` | rules_engine@3.0.0 | `0f448e448be50e1b779b9ce38c5bd1a7921198d526844c97e32d9d55ef6e20c3` |
| `/app/backend/v3/config/ffq_master.json` (unchanged) | ffq_master@3.0.0 | `53206f29a3097ea3dc1b5615ec367c8db5cbd66352e46a59ac8ffd5055eb25c7` |
| `/app/backend/v3/config/config_manifest.json` (updated) | schema@1.0.0 | manifest_sha=`ecbcb7736b46d266b39a8f6a682926ba01fcaf08411568502d7ddf76da59b20d` |

Conversion script: `/app/scripts/v3_sprint3_convert.py` (deterministic, governed, regression-safe).

### 2. Shared deterministic normalization layer
`/app/backend/v3/config/normalization.py` — `NORMALIZATION_VERSION = "1.0.0"`. Single source of truth for:
- `extract_attr_tokens(value)` — regex `ATTR_[A-Z0-9_]+` extraction from any string/list
- `extract_q_tokens(value)` — regex `Q\d+` extraction (handles compound `Q12 + Q14`)
- `validate_references_or_die(...)` — boot-time orphan check (fail closed)
- `assert_pillar_consistency(...)` / `assert_scoring_engine_invariants(...)`
- `assert_version_compatibility(...)` — cross-version matrix from manifest

Used by: loader, scoring pipeline, GVD harness. No duplicated parsing logic anywhere.

### 3. Extended fail-closed loader
`/app/backend/v3/config/loader.py` now enforces at boot:
- SHA-256 match for `cad.json` + `rules_engine.json` against manifest
- Version compatibility matrix (ffq_master@3.0.0 ↔ rules_engine@3.0.0 ↔ cad@1.0.0)
- CAD has 45 unique attributes
- Rules Engine has 24 scoring rows + 6 pillar rules
- Every ATTR_* reference in Rules Engine resolves in CAD (0 orphans)
- Every Q-id reference resolves in FFQ Master (handles compound `Q<n>+Q<m>` triggers)
- Every Scoring pillar has matching pillar_score_rules row
- weight_multiplier > 0 for every Scoring row
- question_count ≥ minimum_valid_responses for every pillar rule
- Soft warning when CAD attribute is unreferenced (logged, doesn't fail)

New exceptions: `VersionCompatibilityError`, `ReferenceOrphanError`.

### 4. Version Ledger enhanced (per AC directive)
`/app/backend/v3/models/version_ledger.py` writes per assessment:
- All semantic versions (ffq_master, rules_engine, cad, constitution)
- `manifest_sha`
- `ffq_master_source_sha`, `cad_source_sha`, `rules_engine_source_sha`
- `ffq_master_json_sha`, `cad_json_sha`, `rules_engine_json_sha`
- **`assessment_runtime_hash`** — composite SHA-256 fingerprint of all canonical SHAs

Same input configs → same runtime_hash. Any config change → new fingerprint. Historical assessments stay reproducibly tied to their build.

### 5. Append-only Canonical ATTR Store
`/app/backend/v3/services/attr_store.py` + collection `v3_attr_aggregations`.

Per AC directive: NEVER mutate previously derived canonical attributes. Re-derivation appends a new record with incremented `derivation_seq`. Each record carries: contributing question IDs, normalized inputs, weighted-average aggregated value, band (High/Medium/Low), runtime_hash, rules_engine_version, cad_version.

### 6. Deterministic snapshot scoring pipeline
`/app/backend/v3/services/scoring_pipeline.py` — pure, snapshot-only.

Pipeline order (per AC directive — never incremental):
```
Responses (frozen)
   ↓ normalize: Q_Normalized = ((Q_Score - 1) / 6) × 100
   ↓ weight:    Q_Weighted = Q_Normalized × weight_multiplier
   ↓ pillar:    Σ weighted / Σ multipliers (INSUFFICIENT_INFORMATION when valid < min_valid)
   ↓ overall:   mean(valid pillar scores)
   ↓ ATTR Store: weighted aggregation per Behaviour_Attribute_Rules row
   ↓ score band lookup
   ↓ behaviour labels (snapshot-fired)
   ↓ readiness dimensions (H/M/L)
   ↓ financial age (component scores + band)
```

### 7. `/api/v3/assessments/{id}/finalize` endpoint
- Snapshot-only (refuses when in_progress unless `force=true`)
- Runs the pure pipeline
- Persists ATTR aggregations (append-only)
- Writes a `v3_pipeline_runs` record with the full canonical snapshot
- Emits `pipeline_evaluated` trace event
- Stamps assessment_runtime_hash on the response

### 8. GVD regression firewall (CI hook)
`/app/backend/v3/tests/test_sprint3.py` + `gvd_harness.py` + `goldens/`.

- 4 synthetic snapshots: `all_high`, `all_low`, `mixed`, `with_nas`
- Pipeline output reduced to a deterministic signature (pillar scores, score band, age band, readiness summary, ATTR + label counts)
- Goldens committed to `/app/backend/v3/tests/goldens/`
- Any pipeline drift FAILS the build
- `pytest /app/backend/v3/tests/test_sprint3.py -v` runs the full suite locally and in CI

### 9. New trace events
Sprint 3 piggy-backs on the existing `metadata_warning` event type with `event: "pipeline_evaluated"` payload so existing trace consumers keep working unchanged. Sprint 4 will add dedicated event types (`pipeline_evaluated`, `attr_aggregated`, `behaviour_label_fired`, etc.).

---

## Test results

```
pytest backend/v3/tests/test_sprint3.py -v
============================== test session starts ==============================
TestNormalization::test_attr_extraction_string                            PASSED
TestNormalization::test_attr_extraction_list                              PASSED
TestNormalization::test_attr_extraction_none_and_empty                    PASSED
TestNormalization::test_q_extraction_compound                             PASSED
TestNormalization::test_invalid_types_raise                               PASSED
TestLoader::test_cad_loaded                                               PASSED
TestLoader::test_rules_engine_loaded                                      PASSED
TestLoader::test_sha_bundle_and_runtime_hash                              PASSED
TestLoader::test_runtime_hash_is_deterministic                            PASSED
TestLoader::test_version_compatibility_matrix_present                     PASSED
TestScoringPipeline::test_all_high_snapshot                               PASSED
TestScoringPipeline::test_all_low_snapshot                                PASSED
TestScoringPipeline::test_na_snapshot_insufficient_information            PASSED
TestScoringPipeline::test_mixed_snapshot_deterministic                    PASSED
TestScoringPipeline::test_pillar_insufficient_information_when_below...   PASSED
TestGVDRegression::test_golden_regression[all_high]                       PASSED
TestGVDRegression::test_golden_regression[all_low]                        PASSED
TestGVDRegression::test_golden_regression[mixed]                          PASSED
TestGVDRegression::test_golden_regression[with_nas]                       PASSED
========================== 19 passed in 0.11s ==========================
```

End-to-end API smoke test (24 responses, all `opt_5`):
```json
{
  "assessment_runtime_hash": "9afbd0f752b223f5eccff36fad39bd67563058360e1c51e7bece4683f1d3961c",
  "overall_ffq": { "overall_ffq_score": 66.6667, "status": "VALID", "valid_pillar_count": 6 },
  "score_band": { "score_band_id": "SCORE_BAND_004", "financial_fitness_level": "Drifting Potential" },
  "financial_age": { "financial_age_score": 66.6667, "band": { "age_band_id": "AGE_BAND_003", "financial_age_label": "Strategic Builder" } },
  "attr_aggregations_count": 277,
  "derivation_seq": 1
}
```
277 ATTR records persisted in `v3_attr_aggregations`, ledger row carries all SHAs + runtime_hash, pipeline_run row stamped.

---

## Architecture Council items honoured

| AC directive | How it landed |
|---|---|
| Regex resolution must be deterministic, tested, versioned | `normalization.py` has `NORMALIZATION_VERSION` + 5 unit tests |
| Regex is implementation detail, not business logic | Boot loader delegates to normalization layer; pipeline imports same module |
| Regex must fail closed if it ever fails | `validate_references_or_die` raises on any orphan — no silent skips |
| Compound contradiction rules (`Q12 + Q14`) preserved verbatim | JSON keeps original strings; normalization parses tokens only for validation/evaluation |
| Snapshot-only evaluation | `/finalize` 409s on in_progress unless `force=true`; pipeline pure function |
| Append-only ATTR Store | `v3_attr_aggregations` indexed by (assessment_id, attribute_id, derivation_seq); never UPDATE |
| `assessment_runtime_hash` per assessment | Computed at create_assessment + stored in `v3_config_versions` |
| Single normalization layer shared by loader + GVD + migrations | `/app/backend/v3/config/normalization.py` is the only parser |
| GVD as regression firewall, not one-time validation | pytest test_sprint3.py runs 4 goldens; pipeline drift fails the build |

---

## What's NOT in Sprint 3 (deferred to Sprint 4 by approved scope)

- Follow-up response capture (OR-path enrichment for opportunities + lead signals)
- Derived Intelligence (DI) sub-engines: BCON, RG, FLN, Identity, Age, Confidence bands
- Contradiction firing (free-text condition parser)
- Opportunity stack ranking
- Lead Qualification (still server-side data; not yet evaluated)
- Archetype resolution
- Modular Context Modules (Advisor / Family / Goal)

These are Sprint 4–5 work and were explicitly deferred per the mapping spec §C.1.

---

## Files of reference (Sprint 3)

- `/app/memory/ffq_v3_sprint3_mapping_spec.md` — frozen mapping spec
- `/app/memory/ffq_v3_sprint3_spot_audit.md` — pre-freeze audit
- `/app/memory/ffq_v3_sprint3_acceptance.md` — this file
- `/app/backend/v3/config/normalization.py` — shared parser
- `/app/backend/v3/config/loader.py` — fail-closed loader
- `/app/backend/v3/services/scoring_pipeline.py` — snapshot pipeline
- `/app/backend/v3/services/attr_store.py` — append-only ATTR Store
- `/app/backend/v3/routes/assessments.py` — `/finalize` endpoint
- `/app/backend/v3/tests/test_sprint3.py` — regression firewall
- `/app/backend/v3/tests/goldens/*.golden.json` — 4 locked goldens
- `/app/scripts/v3_sprint3_convert.py` — XLSX → JSON conversion (deterministic)
