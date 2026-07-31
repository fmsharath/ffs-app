# RC-1 Production Deployment Checklist

Run this checklist top-to-bottom on every RC-1 (or RC-1.x hotfix) deployment. If any item is not ✅, do NOT ship.

## Pre-deploy

- [ ] Working tree is on `ffq-v3-rc1` tag exactly (`git describe` → `ffq-v3-rc1`).
- [ ] `git status` clean (no uncommitted changes).
- [ ] `python -m pytest backend/v3/tests/ -q` → **exactly `204 passed / 38 xfailed`**. Any delta = STOP.
- [ ] Frontend lint clean: `yarn eslint src/v3/` → 0 errors.
- [ ] `frontend/.env` has `REACT_APP_BACKEND_URL` matching the production hostname.
- [ ] `backend/.env` has `MONGO_URL` and `DB_NAME` (production values).
- [ ] Confirmed with the AC that RC-1 scope is unchanged (no unauthorised feature slipped in).

## Artifact integrity

- [ ] `backend/v3/config/readiness_composite_rule_v1.json` SHA-256 = `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9`
      (verify with `sha256sum backend/v3/config/readiness_composite_rule_v1.json`).
- [ ] `backend/v3/config/config_manifest.json` lists the readiness entry with `status: "CERTIFIED"` and `rolled_back: false`.
- [ ] `backend/v3/config/gvd.json` SHA-256 unchanged from RC-1 manifest.
- [ ] `backend/v3/config/rules_engine.json` SHA-256 unchanged from RC-1 manifest.

## Boot verification (post-deploy)

- [ ] Backend supervisor status = RUNNING.
- [ ] `/var/log/supervisor/backend.err.log` contains `[ffq.v3] config boot OK` on the latest start.
- [ ] `/var/log/supervisor/backend.err.log` contains NO `INVARIANT_FAILED:` on the latest start.
- [ ] `curl -sf $REACT_APP_BACKEND_URL/api/v3/health/config` returns 200 with `status: "ok"`.
- [ ] `curl -sf $REACT_APP_BACKEND_URL/api/v3/health/config | jq '.configs.readiness_composite_rule.status'` returns `"CERTIFIED"`.
- [ ] `curl -sf $REACT_APP_BACKEND_URL/api/v3/admin/integrity-audit | jq '.counts.canonical_outputs_integrity_violation'` returns `0` (new deployments only; existing preview data may have historical rows).

## Functional smoke (post-deploy)

- [ ] `/v3` landing page loads; `data-testid="v3-cta-start"` present.
- [ ] Clicking CTA navigates to `/v3/assess`.
- [ ] Full 24-question flow completes without console errors.
- [ ] `/v3/results/:assessmentId` renders:
  - [ ] 4 active blocks with prose (`data-testid="v3-narrative-prose-*"` × 4).
  - [ ] 4 pending blocks with `pending_artifact:*` reasons (`data-testid="v3-narrative-pending-reason-*"` × 4).
  - [ ] Onboarding banner present (`data-testid="v3-onboarding-banner"`).
  - [ ] Download snapshot button generates a PDF (`data-testid="v3-snapshot-download-btn"`).
- [ ] Mobile viewport (375×812): no horizontal scroll on `/v3/results/*`.
- [ ] Bad assessment ID → fail-closed error UI, no white-screen.

## Governance sign-off

- [ ] FROZEN STATE for all stub engines confirmed:
  - [ ] `financial_identity` = stub
  - [ ] `primary_fln` = stub
  - [ ] `archetype` = stub
  - [ ] `financial_age_confidence` = stub
- [ ] `test_credentials.md` reviewed — RC-1 uses NO credentials (unauthenticated flow); file may be empty.
- [ ] Sign-off recorded in `memory/rc1/RC1_DEPLOYMENT_LOG.md` (append per deploy).

## Rollback readiness

- [ ] Previous production tag (or Emergent rollback checkpoint) known and reachable.
- [ ] `RC1_ROLLBACK_GUIDE.md` linked in the deploy notes.

If any item fails → rollback and open an incident before re-deploying.
