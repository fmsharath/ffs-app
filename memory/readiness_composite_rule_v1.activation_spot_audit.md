# Activation Spot Audit — readiness_composite_rule_v1

**Status:** ACTIVATION-TIME spot audit.
**Activation:** 2026-06-16, Sprint 5 first activation (re-attempt under R11 ruling A).
**Compatibility class:** BACKWARD COMPATIBLE.
**AC freeze approval:** Received 2026-06-16.
**R11 ruling:** A — Mechanics-only synthetic golden fixture refresh permitted under Backward Compatible.

## 1. Artifact identity

- **File:** `/app/backend/v3/config/readiness_composite_rule_v1.json`
- **Generator:** `/app/scripts/readiness_composite_rule_v1_generate.py`
- **File SHA-256:** `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9`

## 2. Content checks

- [x] Grain matches `readiness_engine_spec_v1.draft.md §2.2`.
- [x] Cascade order matches spec §3.1.
- [x] Thresholds match `readiness_thresholds_v1.draft.md §4` verbatim.
- [x] T_EXCEPTIONAL > T_HIGH > T_MEDIUM > 0.0 monotonicity holds.
- [x] `insufficient_information` fallback wired per G10.
- [x] `exactly_one_composite_state` invariant declared.
- [x] Backward compatible — no existing field renamed.
- [x] `governed_dependencies` = `[rules_engine@3.0.0]`.

## 3. Anomalies

None.

## 4. Freeze recommendation

**Approved for freeze** and Phase 2 activation.

## 5. Synthetic golden refresh (R11 A)

The 4 synthetic golden files in `backend/v3/tests/goldens/*.golden.json` pin `replay_fingerprint` over the entire pipeline result. Activating `behavioural_readiness` naturally shifts this fingerprint for fresh runs. Per R11 ruling A, refreshing the goldens is mechanics-only under Backward Compatible — persisted `canonical_outputs` rows, `canonical_outputs_hash`, `assessment_runtime_hash`, `runtime_hash_version` are not affected because nothing has been persisted under the new engine yet.

Golden files affected:
- `all_high.golden.json`
- `all_low.golden.json`
- `mixed.golden.json`
- `with_nas.golden.json`

Files are deleted; the `TestSyntheticGoldens` test rematerialises them on next run under the new engine set.

## 6. References

- `memory/recovery_drafts/readiness_engine_spec_v1.draft.md`
- `memory/recovery_drafts/readiness_thresholds_v1.draft.md`
- `memory/recovery_drafts/_ac_decisions_ledger.md`
- `memory/ffq_v3_engine_activation_workflow.md`
