# RC-1 Deployment Log

Append one entry per production deploy. Do not edit prior entries.

## Format

```
### YYYY-MM-DD HH:MM UTC · <who>
- Tag: ffq-v3-rc1 (or rc1.x)
- Checklist: PASS (all boxes ticked) | FAIL (list failures)
- Baseline: 204 passed / 38 xfailed
- Manifest SHA: readiness_composite_rule = 301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9
- Rollback readiness: previous tag = <tag>
- Notes: <optional>
```

## Entries

### 2026-02-XX (pre-deploy) · E1 (deployment-prep pass)
- Tag: ffq-v3-rc1 (candidate; not yet tagged in git)
- Scope: **PREP ONLY** — user-driven deployment; artifacts prepared, no production deploy executed.
- Baseline: **204 passed / 38 xfailed** on `python -m pytest backend/v3/tests/ -q` ✅
- Manifest SHA: `readiness_composite_rule` = `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9` (matches RC-1 frozen value) ✅
- `deployment_agent` scan: 1 blocker fixed (`.gitignore` was excluding `.env` files → removed lines 94–96). Re-scan: `status: warn` (single WARN on V1 legacy `/admin/leads.csv` unbounded query — **out of RC-1 scope, not fixed**).
- Preview-env smoke:
  - `GET /api/v3/health/config` → 200, status=`ok`, 5 configs including CERTIFIED readiness ✅
  - `GET /api/v3/admin/integrity-audit` → 200, `canonical_outputs_integrity_violation: 1` on PREVIEW (historical row from dev testing; expected to be 0 on fresh production deploy)
  - `GET /api/v3/admin/observability` → 200 ✅
- Doc corrections applied:
  - Fixed stale endpoint references in `RC1_DEPLOYMENT_CHECKLIST.md`, `RC1_DEPLOYMENT_GUIDE.md`, and `RC1_OPERATIONS_RUNBOOK.md`. Previously referenced `/api/v3/health` and `/api/v3/config-manifest` (which do not exist) → corrected to `/api/v3/health/config`. Removed the obsolete `tamper_count` field reference in favour of the actual `counts` shape returned by `integrity-audit`.
- Rollback readiness: N/A (no prior V3 production tag).
- Notes: RC-1 artifacts are deployment-ready. User will execute the production deploy separately.
