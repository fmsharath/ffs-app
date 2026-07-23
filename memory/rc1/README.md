# RC-1 Documentation Index

**RC-1 is frozen.** These documents are the immutable operational baseline. Future work branches from `ffq-v3-rc1` and produces its own RC-N doc set.

## Documents

| # | File | Purpose |
|---|---|---|
| 1 | [`RC1_RELEASE_TAG.md`](./RC1_RELEASE_TAG.md) | Frozen composition, versions, active/pending engines, immutability rule |
| 2 | [`RC1_DEPLOYMENT_GUIDE.md`](./RC1_DEPLOYMENT_GUIDE.md) | Prerequisites, build, boot-order invariants, post-deploy verification, smoke test |
| 3 | [`RC1_ENV_REFERENCE.md`](./RC1_ENV_REFERENCE.md) | Backend + frontend environment variables, protected variables, ports, collections |
| 4 | [`RC1_DEPLOYMENT_CHECKLIST.md`](./RC1_DEPLOYMENT_CHECKLIST.md) | Top-to-bottom checklist run for every deploy |
| 5 | [`RC1_ROLLBACK_GUIDE.md`](./RC1_ROLLBACK_GUIDE.md) | Rollback triggers, how-to (platform + manual), verification |
| 6 | [`RC1_OPERATIONS_RUNBOOK.md`](./RC1_OPERATIONS_RUNBOOK.md) | Health checks, logs, monitoring, backups, common tasks, incident escalation |
| 7 | [`POST_RC1_ROADMAP.md`](./POST_RC1_ROADMAP.md) | RC-2 (next engine activation) and RC-3 (full Sprint 5 + narrative closure) |
| — | [`RC1_DEPLOYMENT_LOG.md`](./RC1_DEPLOYMENT_LOG.md) | Append-only production deploy log |

## Related documents (outside this bundle)

- `../PRD.md` — Product Requirements Document (current state as of RC-1)
- `../PRODUCTION_READINESS_REPORT.md` — full pre-freeze readiness assessment
- `../ffq_v3_engine_activation_workflow.md` — sealed 8-step atomic activation contract
- `../readiness_composite_rule_v1.activation_spot_audit.md` — RC-1 activation audit
- `../recovery_drafts/_ac_decisions_ledger.md` — provisional AC verdicts
- `../recovery_drafts/_cross_artifact_gaps.md` — cross-engine gap ledger
- `../recovery_drafts/readiness_engine_spec_v1.draft.md` — active engine spec
- `../recovery_drafts/readiness_thresholds_v1.draft.md` — active engine thresholds

## Frozen composition (quick reference)

| Layer | Version | Immutable |
|---|---|---|
| Tag | `ffq-v3-rc1` | ✅ |
| AINC engine | `0.1.0-scaffold` | ✅ |
| Runtime hash version | `1.0.0` | ✅ |
| Readiness artifact SHA | `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9` | ✅ |
| Test baseline | `204 passed / 38 strict xfailed` | ✅ |

## Immutability rule (repeated)

> RC-1 is the immutable production baseline. Every future change branches from `ffq-v3-rc1`. Hotfixes ship as `ffq-v3-rc1.1`, `rc1.2`, … — each with its own atomic activation loop, deployment checklist, and ops sign-off. RC-1 files are never edited in place.
