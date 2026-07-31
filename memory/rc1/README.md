# RC-1 Documentation Index

**RC-1 is frozen.** These documents are the immutable operational baseline. Future work branches from `ffq-v3-rc1` and produces its own RC-N doc set.

> ## 🧊 Launch Freeze · Active
> RC-1 is **feature-complete** as of 2026-07-24. During the launch window and the 48h monitoring period that follows, no new features, engine activations, governance artifacts, or UX changes ship. See `RC1_48HR_MONITORING.md §5` for the emergency-patch triggers.

## Documents

| # | File | Purpose |
|---|---|---|
| 1 | [`RC1_RELEASE_TAG.md`](./RC1_RELEASE_TAG.md) | Frozen composition, versions, active/pending engines, immutability rule |
| 2 | [`RC1_DEPLOYMENT_GUIDE.md`](./RC1_DEPLOYMENT_GUIDE.md) | Prerequisites, build, boot-order invariants, post-deploy verification, smoke test, Resend SPF/DKIM/DMARC, admin auth, rate limits, Sentry |
| 3 | [`RC1_ENV_REFERENCE.md`](./RC1_ENV_REFERENCE.md) | Every backend + frontend env variable (required, production-required, optional) |
| 4 | [`RC1_DEPLOYMENT_CHECKLIST.md`](./RC1_DEPLOYMENT_CHECKLIST.md) | Top-to-bottom checklist run for every deploy |
| 5 | [`RC1_DEPLOYMENT_RUNBOOK.md`](./RC1_DEPLOYMENT_RUNBOOK.md) | **Chronological "day of launch" runbook** — T-24h → T+1h step-by-step |
| 6 | [`RC1_ROLLBACK_GUIDE.md`](./RC1_ROLLBACK_GUIDE.md) | Rollback triggers, how-to (platform + manual), verification |
| 7 | [`RC1_OPERATIONS_RUNBOOK.md`](./RC1_OPERATIONS_RUNBOOK.md) | Health checks, logs, monitoring, backups, common tasks, incident escalation |
| 8 | [`RC1_48HR_MONITORING.md`](./RC1_48HR_MONITORING.md) | **Post-launch 48h watch runbook** — thresholds, alarms, freeze-enforcement, exit conditions |
| 9 | [`RC1_FEEDBACK_LOG.md`](./RC1_FEEDBACK_LOG.md) | **Write-only production observation ledger** — daily digests + verbatim user feedback + deferred requests |
| 10 | [`RC1_FINAL_CHECKLIST.md`](./RC1_FINAL_CHECKLIST.md) | Terminal readiness across 10 dimensions |
| 11 | [`RC1.1_PRODUCTION_AUDIT.md`](./RC1.1_PRODUCTION_AUDIT.md) | a11y / mobile / performance / security / errors audit |
| 12 | [`RC1.1_LAUNCH_READINESS.md`](./RC1.1_LAUNCH_READINESS.md) | Env vars, backups, monitoring, error reporting, rate limiting, SSL, admin recovery, smoke tests |
| 13 | [`POST_RC1_ROADMAP.md`](./POST_RC1_ROADMAP.md) | RC-2+ backlog — **do not begin until freeze lifts** |
| — | [`RC1_DEPLOYMENT_LOG.md`](./RC1_DEPLOYMENT_LOG.md) | Append-only production deploy log |

## Order of use (day of launch)

1. Read `RC1_DEPLOYMENT_RUNBOOK.md` end-to-end.
2. Configure production per `RC1_ENV_REFERENCE.md`.
3. Verify Resend per `RC1_DEPLOYMENT_GUIDE.md §8`.
4. Execute the runbook.
5. Smoke-test per `RC1.1_LAUNCH_READINESS.md §12` and the runbook T+5m block.
6. Move to `RC1_48HR_MONITORING.md` for the next 48 hours.
7. Log every observation in `RC1_FEEDBACK_LOG.md`.
8. At T+48h, check exit conditions. If green → freeze lifts and post-freeze planning uses the feedback file as input.

## Related documents (outside this bundle)

- `../PRD.md` — Product Requirements Document (current state, top-banner records the freeze)
- `../PRODUCTION_READINESS_REPORT.md` — full pre-freeze readiness assessment
- `../ffq_v3_engine_activation_workflow.md` — sealed 8-step atomic activation contract
- `../readiness_composite_rule_v1.activation_spot_audit.md` — RC-1 activation audit
- `../test_credentials.md` — preview admin token + rate-limit bypass usage

## Frozen composition (quick reference)

| Layer | Version | Immutable |
|---|---|---|
| Tag | `ffq-v3-rc1` | ✅ |
| AINC engine | `0.1.0-scaffold` | ✅ |
| Runtime hash version | `1.0.0` | ✅ |
| Readiness artifact SHA | `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9` | ✅ |
| Follow-up catalogue | `SCAFFOLD` (empty, engine fail-closed) | ✅ |
| Test baseline | `271 passed / 45 strict xfailed / 0 failed` | ✅ |

## Immutability rule (repeated)

> RC-1 is the immutable production baseline. Every future change branches from `ffq-v3-rc1`. Hotfixes ship as `ffq-v3-rc1.1`, `rc1.2`, … — each with its own atomic activation loop, deployment checklist, and ops sign-off. RC-1 files are never edited in place.
