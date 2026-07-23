# RC-1 Deployment Guide

**Target:** production deployment of `ffq-v3-rc1`.
**Runtime:** Emergent-managed Kubernetes pod. Preview and production share the same shape.

## 1. Prerequisites

- Emergent workspace with `ffq-v3-rc1` tag applied.
- MongoDB URL + DB name provisioned in the environment.
- Frontend `REACT_APP_BACKEND_URL` provisioned in the environment.
- V1 traffic (`/`, `/quiz`, `/results/*`, admin, couples, leaderboard) remains untouched; V3 lives under `/v3/*`.

## 2. Build

Both frontend and backend hot-reload; a normal deploy is enough. No custom build step needed for RC-1.

## 3. Boot-order invariants (enforced by loader)

On start, `backend/v3/config/loader.py::load_or_die()` MUST succeed. It verifies:
1. Manifest SHA matches on-disk artifact SHAs.
2. Readiness artifact SHA = `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9`.
3. Readiness thresholds satisfy `0 < T_MEDIUM < T_HIGH < T_EXCEPTIONAL < 100`.
4. Every readiness `dim_rule_id` resolves to a `readiness_rules` entry.
5. Cascade state order = `[READY_004, READY_003, READY_002, READY_001]`.
6. Every GVD `qid` resolves in FFQ Master.

Any failure = fail-closed boot; the backend refuses to start.

## 4. Post-deploy verification (must all PASS)

```bash
# 1. Backend health (deployment gate) — MUST return 200 with status: "ok"
curl -sf "$REACT_APP_BACKEND_URL/api/v3/health/config"

# 2. Certified configs listed
curl -sf "$REACT_APP_BACKEND_URL/api/v3/health/config" | jq '.configs.readiness_composite_rule'
# → { "version": "1.0.0", "status": "CERTIFIED" }

# 3. Integrity audit — MUST show zero integrity_violation rows for a fresh deploy
curl -sf "$REACT_APP_BACKEND_URL/api/v3/admin/integrity-audit" | jq '.counts'
# → verified may increase over time; canonical_outputs_integrity_violation MUST be 0 on fresh envs

# 4. Observability responds
curl -sf "$REACT_APP_BACKEND_URL/api/v3/admin/observability" | jq '.counters | keys'
```

## 5. Smoke test (full user flow)

Load `<PROD_URL>/v3` → click **Begin the assessment** → answer all 24 questions → land on `/v3/results/:assessmentId` → verify:
- 4 active blocks with prose.
- 4 pending blocks with `pending_artifact:*` reasons.
- Onboarding banner visible.
- **Download snapshot** button downloads a PDF containing only the active blocks.

## 6. Failure handling on deploy

- Backend refuses to start → check `/var/log/supervisor/backend.err.log` for `INVARIANT_FAILED:` — the loader message tells you which invariant tripped.
- Frontend blank → confirm `REACT_APP_BACKEND_URL` is set at build time; SPA route matching requires it.
- Narrative always pending (executable=false) → confirm the readiness artifact was included in the deploy; check `GET /api/v3/health/config` for the `readiness_composite_rule` entry (must show `status: "CERTIFIED"`).

## 7. Rollback

Never patch RC-1. If verification fails, roll back to previous production tag using Emergent's rollback UI (see `RC1_ROLLBACK_GUIDE.md`).
