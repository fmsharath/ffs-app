# RC-1 Operations Runbook

Day-to-day operational reference for RC-1 in production.

## 1. Health checks

### Liveness
```bash
curl -sf "$REACT_APP_BACKEND_URL/api/v3/health/config"
```
Expected: 200 with `{"status": "ok", ...}` shape.

### Boot invariants (deeper)
```bash
curl -sf "$REACT_APP_BACKEND_URL/api/v3/health/config" | jq '.configs | keys'
```
Expected keys include `ffq_master`, `cad`, `rules_engine`, `gvd`, `readiness_composite_rule`.

### Integrity audit
```bash
curl -sf "$REACT_APP_BACKEND_URL/api/v3/admin/integrity-audit" | jq '.counts'
```
Expected on a fresh deploy: `canonical_outputs_integrity_violation: 0`. `verified` will grow as traffic flows; `pre_hash_infrastructure` may appear only for legacy pre-RC-1 rows.

## 2. Logs

### Where they live
| Log | Path | Purpose |
|---|---|---|
| Backend stdout | `/var/log/supervisor/backend.out.log` | uvicorn access + info |
| Backend stderr | `/var/log/supervisor/backend.err.log` | tracebacks, boot invariant messages |
| Frontend stdout | `/var/log/supervisor/frontend.out.log` | React dev server |
| Frontend stderr | `/var/log/supervisor/frontend.err.log` | build/runtime errors |
| MongoDB | Managed by platform | connection pool + query logs |

### What to watch for
- `INVARIANT_FAILED:*` — fail-closed boot. Do NOT restart; investigate root cause first.
- `verify_pipeline_run_or_fail: TAMPER_DETECTED` — hash mismatch on replay. Escalate immediately.
- `FailClosedError` — a route or engine tripped fail-closed at runtime. Usually a data or config issue, not a code bug.
- Repeated 5xx on `/api/v3/assessments/*/finalize` — pipeline crash; capture the traceback and check MongoDB connectivity.

### Log tail patterns
```bash
# Watch backend for errors
tail -f /var/log/supervisor/backend.err.log

# Search for tamper events over the last 24 h
grep -i 'tamper\|INVARIANT_FAILED\|FailClosedError' /var/log/supervisor/backend.err.log
```

## 3. Monitoring

### Built-in observability
```bash
curl -sf "$REACT_APP_BACKEND_URL/api/v3/admin/observability"
```
Returns counters — key ones to alert on:
- `v3.finalize.success` (should grow with traffic)
- `v3.finalize.failed` (should stay flat or near-zero)
- `v3.replay.tamper_detected` (MUST stay at 0)
- `v3.narrative.served` (should grow with traffic)

### Suggested alert thresholds
| Metric | Alert |
|---|---|
| `tamper_count` > 0 | Page immediately |
| `v3.finalize.failed / v3.finalize.success` > 1% over 5 min | Warn |
| Backend supervisor process not RUNNING | Page |
| Any log line matching `INVARIANT_FAILED:` after boot completed | Page |
| Any 502/503 on `/api/v3/*` | Warn |

### Synthetic monitoring
Run the RC-1 smoke test hourly (or per-deploy). See `RC1_DEPLOYMENT_CHECKLIST.md` → Functional smoke.

## 4. Backups

### MongoDB
- Emergent platform-managed backups apply to the whole cluster.
- V3 relies on `v3_pipeline_runs` for replay & integrity audit — this is the critical collection for RC-1.
- Recommended: nightly logical backup (`mongodump --collection v3_pipeline_runs`) retained for 30 days.

### Filesystem
- Everything under `/app` is redeployable from git tag `ffq-v3-rc1`. No filesystem backup required as long as the git tag is preserved.

### Restore rehearsal
- Quarterly: restore `v3_pipeline_runs` snapshot to a staging namespace, re-run `GET /api/v3/replay/:id` for a sample of assessments, confirm 0 tamper events.

## 5. Common operational tasks

### Restart backend after config change
```bash
sudo supervisorctl restart backend
```
(Not needed for code changes — hot reload handles them. Required only for `.env` changes or artifact bundle refresh.)

### Confirm supervisor status
```bash
sudo supervisorctl status
```
Expect `backend` and `frontend` both `RUNNING`.

### Check test baseline (pre-hotfix gate)
```bash
python -m pytest backend/v3/tests/ -q | tail -3
# Expected: `204 passed, 38 xfailed`
```

### Refresh a stuck browser cache
Serve a hard-refresh header via CDN or bump the frontend build. RC-1 SPA does not require manual cache busting for backend fixes.

## 6. Incident escalation

1. Capture: log excerpt + `integrity-audit` output + `observability` counters at the time of incident.
2. Roll back per `RC1_ROLLBACK_GUIDE.md` if user-visible.
3. Open governance ticket for AC review — RC-1 immutability means fixes ship as RC-1.x hotfixes only after AC sign-off.
4. Post-mortem: add a strict-xfail regression test if a code path was involved; update this runbook.

## 7. Do NOT

- Do NOT edit files under `backend/v3/config/` in production.
- Do NOT flip `rolled_back: true` on the readiness manifest entry to "quick-fix" a UI bug. The right response is rollback, not a config lie.
- Do NOT stop the supervisor to "clear something up" — always investigate why it's misbehaving.
- Do NOT bypass the deployment checklist for hotfixes. RC-1.x still runs the full checklist.
