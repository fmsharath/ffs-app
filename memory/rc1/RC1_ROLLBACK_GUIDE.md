# RC-1 Rollback Guide

## When to roll back

Roll back immediately if ANY of the following occurs after an RC-1 deploy:

1. Backend fails to boot (`INVARIANT_FAILED:*` in `/var/log/supervisor/backend.err.log`).
2. `pytest baseline` deviates from `204 passed / 38 xfailed`.
3. `/api/v3/admin/integrity-audit` reports `tamper_count > 0`.
4. `/v3/results/:assessmentId` renders no narrative blocks for known-good pre-seeded IDs.
5. Any AC governance invariant is violated (e.g. an engine flipped to executable without a manifest entry).
6. A user-visible regression is reproduced in the smoke test.

## How to roll back

### Preferred path — Emergent platform rollback

Use the **Rollback** feature in the Emergent workspace to select the previous known-good checkpoint. This is fast, complete, and does not require touching git.

### Manual git path (only if Emergent rollback is unavailable)

```bash
# 1. Identify the previous production tag
git tag -l 'ffq-v3-*' --sort=-creatordate | head

# 2. Check it out (do NOT delete the RC-1 tag; it stays immutable)
git checkout <previous-tag>

# 3. Redeploy from that ref via the platform's deploy flow.
```

RC-1 is IMMUTABLE. Rollback re-deploys a previous artifact set — it never rewrites RC-1.

## What rolls back automatically

- Backend + frontend code (revert to previous deploy).
- Artifact bundle (previous manifest becomes active).
- `readiness_composite_rule@1.0.0` returns to the state defined by the previous manifest — if that state is "not registered", the readiness engine automatically returns to its fail-closed stub without any code change.

## What does NOT roll back

- **Data in MongoDB.** Rows already persisted (assessments, responses, pipeline runs, canonical_outputs) remain. This is intentional — historical assessments verify byte-identically under the previous manifest because RC-1 was Backward Compatible.
- **Public URLs.** The domain and TLS cert do not change.

## Rollback verification (post-rollback)

Run the **Boot verification** and **Functional smoke** sections of `RC1_DEPLOYMENT_CHECKLIST.md` against the rolled-back state. If any item fails, escalate to the AC — do not attempt further code changes without an approved plan.

## Rollback rehearsal test (built-in)

`backend/v3/tests/test_readiness_activation.py::TestReadinessRollbackRehearsal` proves that hiding the readiness artifact from the loader returns the engine to fail-closed WITHOUT mutating historical rows. This test is part of the 204-baseline; if a rollback ever fails this rehearsal, the platform-level rollback is safe.

## RC-1 governance

Do NOT push commits directly to the `ffq-v3-rc1` tag. Every fix ships as `ffq-v3-rc1.1`, `rc1.2`, … with its own atomic activation loop and its own checklist run.
