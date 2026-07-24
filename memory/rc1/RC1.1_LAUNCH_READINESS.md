# RC-1.1 Launch Readiness Checklist

**Purpose:** operational + platform readiness for the first real-user launch of FFQ V3.
**Companion doc:** `RC1.1_PRODUCTION_AUDIT.md` (product + UX + accessibility audit).
**Baseline:** 251 passed / 45 strict xfailed.

Each item is ✅ ready today, ⚠️ acceptable-but-recommend, or ❌ needs action before launch.

---

## 1. Environment variables

**Backend (`backend/.env`):**

| Variable | Purpose | Status | Notes |
|---|---|---|---|
| `MONGO_URL` | Mongo connection URI | ✅ | Managed by platform. Never hardcode. |
| `DB_NAME` | Mongo database name | ✅ | Managed by platform. |
| `CORS_ORIGINS` | Allowed origins | ⚠️ | Currently `*`. Tighten to the production hostname before public launch. |
| `RESEND_API_KEY` | Snapshot reminder email | ⚠️ | Required for reminder dispatch. If unset, dispatch marks rows `skipped` with reason `resend_not_configured` — safe, but no emails go out. |
| `SENDER_EMAIL` | Reminder "from" | ⚠️ | Defaults to `onboarding@resend.dev` (Resend sandbox). Set to a verified production domain before launch. |
| `PUBLIC_APP_URL` | Absolute base URL used inside reminder emails + preview HTML | ❌ | Not currently set. **Add before launch** — otherwise reminder links fall back to `REACT_APP_BACKEND_URL` which may include `.preview.emergentagent.com`. |
| `V3_ADMIN_TOKEN` | Bearer for `/api/v3/admin/*` | ❌ | **Not yet wired.** See audit §11 P0-2. Recommend adding + a `require_admin` dependency on the admin router before public traffic. |

**Frontend (`frontend/.env`):**

| Variable | Status |
|---|---|
| `REACT_APP_BACKEND_URL` | ✅ Managed by platform. |

**Do not add fallbacks in code.** Missing config must fail loud at boot (this is enforced by `backend/v3/config/loader.py`).

---

## 2. Database backups

| Item | Status |
|---|---|
| MongoDB automated backups | ⚠️ Depends on hosting. Emergent-managed Mongo takes daily snapshots by default. **Confirm retention window with platform before launch** — recommend ≥ 14 days. |
| Point-in-time recovery available | ⚠️ Verify. If not available, add a nightly `mongodump` to object storage. |
| Backup restore procedure documented | ❌ Add a `RC1.1_BACKUP_RESTORE.md` once retention is confirmed. |

**Collections that must be backed up:**
`v3_assessment_sessions`, `v3_question_responses`, `v3_pipeline_runs`, `v3_share_links`, `v3_snapshot_reminders`, `v3_analytics_events`, `v3_followup_responses`, `v3_runtime_trace`, `v3_config_versions`.

---

## 3. Monitoring and logging

| Item | Status |
|---|---|
| Backend logs → `/var/log/supervisor/backend.{out,err}.log` | ✅ |
| Frontend logs → `/var/log/supervisor/frontend.{out,err}.log` | ✅ |
| Boot-time `INVARIANT_FAILED:*` grep | ✅ Documented in `RC1_OPERATIONS_RUNBOOK.md`. |
| In-process observability counters at `/api/v3/admin/observability` | ✅ |
| Integrity audit at `/api/v3/admin/integrity-audit` | ✅ |
| Analytics summary at `/api/v3/admin/analytics/summary` | ✅ |
| Log shipping to a central sink | ❌ Emergent's default stdout log capture is sufficient for RC-1.1 users; consider Loki/CloudWatch shipping for RC-1.2 if we grow beyond ~1000 sessions/day. |

**Recommended alarms (manual for RC-1.1):**
- `canonical_outputs_integrity_violation` count > 0 → page immediately.
- Backend 5xx rate > 1% over 5 minutes → investigate.
- Reminder dispatch `failed` rate > 10% → investigate.

---

## 4. Error reporting

| Item | Status |
|---|---|
| Sentry / equivalent frontend error capture | ❌ Not wired. **Strongly recommended before launch.** Sentry SDK cost: ~50 KB. Wire `Sentry.init` in `frontend/src/index.js` behind `REACT_APP_SENTRY_DSN` env. Only capture exceptions — no session replay, no user metadata. |
| Sentry / equivalent backend error capture | ❌ Not wired. Same recommendation — `sentry-sdk[fastapi]`, `SENTRY_DSN` env, `send_default_pii=False`. |
| Structured error surfacing today | ✅ FastAPI HTTPExceptions surface machine-readable `code`s; frontend surfaces friendly copy per code. |

---

## 5. Rate limiting

**Currently no rate limits.** Public POST endpoints:

| Endpoint | Recommended limit |
|---|---|
| `POST /api/v3/assessments` | 5 / minute / IP |
| `POST /api/v3/assessments/{id}/responses` | 60 / minute / IP |
| `POST /api/v3/assessments/{id}/finalize` | 3 / minute / IP |
| `POST /api/v3/assessments/{id}/share-links` | 10 / hour / IP |
| `POST /api/v3/assessments/{id}/reminders` | 5 / hour / IP |
| `POST /api/v3/analytics/event` | 120 / minute / session_id |
| `POST /api/v3/share/{token}/revoke` | 20 / hour / IP |

Implementation option (in order of preference): (a) upstream ingress / CDN (Cloudflare rate rules), (b) `slowapi` (`pip install slowapi`) with `Limiter` per-route decorators — 30-min integration.

**Status:** ❌ **P0 for public launch.**

---

## 6. Email deliverability (Resend)

| Item | Status |
|---|---|
| Resend account verified | ⚠️ Verify with ops. |
| Production sender domain SPF+DKIM verified in Resend | ❌ Currently `onboarding@resend.dev` (sandbox). Verify a production domain before launch. |
| DMARC record on sender domain | ❌ Add `v=DMARC1; p=none; rua=mailto:dmarc@…`. |
| Reminder email subject/preview text tested in Gmail/Apple Mail/Outlook | ❌ Send a test to each on launch day. |
| Unsubscribe / opt-out mechanism | ❌ Not yet built. RC-1.1 opt-in is explicit + assessment-scoped, so there's no marketing list. Add a `?unsubscribe=…` link in reminder body once we grow beyond RC-1.1. |
| Bounce/complaint monitoring | ⚠️ Resend dashboard tracks these. Recommend a weekly manual check for RC-1.1. |

**Status:** ❌ **P0 for public launch** — cannot send from an unverified sender.

---

## 7. SSL / TLS

| Item | Status |
|---|---|
| Preview URL served over HTTPS | ✅ |
| HTTP → HTTPS redirect | ✅ Emergent ingress default. |
| HSTS header | ⚠️ Add `Strict-Transport-Security: max-age=31536000; includeSubDomains; preload` at ingress. |
| No mixed content | ✅ All assets served over HTTPS. |
| Backend `Set-Cookie` `Secure` + `SameSite=Lax` | ✅ Cookies (currently only client-side session tracking) use Secure by default under HTTPS. |

---

## 8. Robots / sitemap

| Item | Status |
|---|---|
| `robots.txt` | ⚠️ Not present. Recommendation: create `/app/frontend/public/robots.txt` with `Allow: /` for the landing/assess/results paths and `Disallow: /v3/share/` (share links are private — should not be indexed). |
| `sitemap.xml` | ⚠️ Optional for RC-1.1. Add for `/`, `/v3`, `/v3/assess` if we want SEO on landing. Not needed for share pages. |
| OG/Twitter metadata on landing | ✅ Added in `public/index.html` at RC-1.1. |
| Per-share OG metadata | ✅ Served by `/api/v3/share/{token}/preview` — verified in this pass. |

---

## 9. Privacy policy + Terms + Cookies

| Item | Status |
|---|---|
| `/privacy` route exists | ✅ V1 privacy page still live. Verify link visible from V3 landing. |
| Terms of Use published | ⚠️ Confirm URL. If missing, publish before public launch. |
| Cookie banner | ✅ V1 `CookieBanner` component renders on all routes (visible in every screenshot). |
| Cookie categories described | ⚠️ Current banner says "essential + analytics". Ensure the categories align with what we actually set: session token, PostHog cookie, Emergent script cookies. |
| PII stored: enumerate | ✅ Only `email` (in `v3_snapshot_reminders`) if the user opts in. Analytics store no email/IP. Assessment responses are anonymous by session id. |
| Retention policy documented | ❌ Draft a short retention note: `v3_assessment_sessions` and `v3_pipeline_runs` kept indefinitely (historical documents per DCP-045); `v3_snapshot_reminders` deleted 90 days after last `sent_at`; `v3_analytics_events` rolled up after 12 months. |

---

## 10. Admin recovery procedures

| Scenario | Procedure |
|---|---|
| Backend refuses to start (INVARIANT_FAILED) | `RC1_ROLLBACK_GUIDE.md` — roll back to previous tag via Emergent's rollback UI. Never patch RC. |
| Integrity violation on a pipeline_run | `RC1_OPERATIONS_RUNBOOK.md` §2. Escalate; forensic investigation, no auto-repair. |
| Reminder queue backing up | `POST /api/v3/admin/reminders/dispatch?dry_run=true` to inspect; `dry_run=false` to force dispatch; `?limit=N` to cap. |
| Analytics collection growing too large | `db.v3_analytics_events.deleteMany({ts_utc: {$lt: <threshold>}})` — manual for RC-1.1. |
| Share link abuse | `POST /api/v3/share/{token}/revoke` — idempotent. Then invalidate the underlying assessment via a governed re-finalise. |
| Follow-up catalogue activation attempt (RC-2 path) | Xfail tripwires in `test_confidence_activation.py` will fire — do NOT force. Follow governance loop in `memory/ffq_v3_engine_activation_workflow.md`. |

---

## 11. Rollback procedure

Documented in `RC1_ROLLBACK_GUIDE.md`. Summary:
1. Identify the last known-good tag (from `RC1_DEPLOYMENT_LOG.md`).
2. Trigger Emergent rollback UI.
3. Verify `/api/v3/health/config` returns 200 with expected artifact SHAs.
4. Verify `pytest backend/v3/tests/ -q` matches the pre-rollback baseline.
5. Append rollback entry to `RC1_DEPLOYMENT_LOG.md`.

---

## 12. Smoke tests after deployment

Run this block against the production URL immediately after every deploy.

```bash
API=$PRODUCTION_BACKEND_URL

# 1. Boot gate
curl -sf "$API/api/v3/health/config" | jq '.status,.constitution_version,.configs.readiness_composite_rule.status'

# 2. Integrity clean on fresh deploy
curl -sf "$API/api/v3/admin/integrity-audit" | jq '.counts.canonical_outputs_integrity_violation'

# 3. Assessment lifecycle (full round-trip)
AID=$(curl -s -X POST "$API/api/v3/assessments" -H 'Content-Type: application/json' \
  -d '{"session_id":"smoke-'"$(date +%s)"'","identity_tier":"cookie"}' | jq -r .assessment_id)
for i in $(seq 1 24); do
  DO=$(curl -s "$API/api/v3/assessments/$AID/render/$i" | jq -r .question.question_id)
  curl -s -X POST "$API/api/v3/assessments/$AID/responses" \
    -H 'Content-Type: application/json' \
    -d "{\"question_id\":\"$DO\",\"option_id\":\"opt_4\"}" > /dev/null
done
curl -s -X POST "$API/api/v3/assessments/$AID/finalize" | jq -r .status

# 4. Results endpoints
curl -sf "$API/api/v3/assessments/$AID/share-card"    | jq '.layout_version'
curl -sf "$API/api/v3/assessments/$AID/narrative"      | jq '.ainc_engine_version'

# 5. Share link + preview + OG
TOKEN=$(curl -s -X POST "$API/api/v3/assessments/$AID/share-links" \
  -H 'Content-Type: application/json' -d '{"mode":"advisor","expiry_days":7}' | jq -r .share_token)
curl -sf "$API/api/v3/share/$TOKEN/meta"        | jq
curl -sf "$API/api/v3/share/$TOKEN/preview"     | grep -c 'og:image\|twitter:card'    # expect 5
curl -sf "$API/api/v3/share/$TOKEN/og.png"      -o /tmp/og.png && file /tmp/og.png    # expect PNG image
curl -sf "$API/api/v3/share/$TOKEN/share-card"  | jq '.layout_version'
curl -sf "$API/api/v3/share/$TOKEN/narrative"   | jq '.ainc_engine_version'

# 6. Analytics + reminders (dry-run)
curl -s -X POST "$API/api/v3/analytics/event" -H 'Content-Type: application/json' \
  -d '{"event_name":"results_viewed","session_id":"smoke-session-1234","assessment_id":"'$AID'","meta":{}}' | jq
curl -s -X POST "$API/api/v3/assessments/$AID/reminders" -H 'Content-Type: application/json' \
  -d '{"email":"launch-smoke@example.com","consent":true}' | jq '.scheduled | length'   # expect 2
curl -s -X POST "$API/api/v3/admin/reminders/dispatch?dry_run=true" | jq '.sent'         # expect 0

# 7. Fail-closed sanity
curl -s -o /dev/null -w "%{http_code}\n" "$API/api/v3/share/BOGUS_TOKEN/share-card"      # expect 404
curl -s -X POST "$API/api/v3/share/$TOKEN/revoke" | jq -r .revoked                       # expect true
curl -s -o /dev/null -w "%{http_code}\n" "$API/api/v3/share/$TOKEN/share-card"           # expect 410
```

Also load these URLs in a real browser (desktop + mobile) and click through:
- `/v3` → begin
- `/v3/assess/q` → answer all 24
- `/v3/results/:id` → confirm ribbon-less owner view
- `/v3/share/:token` → confirm warm ribbon copy
- `/v3/share/BOGUS_TOKEN` → confirm warm error UI

---

## 13. Pre-launch P0 blocker summary

Nothing here modifies the FFQ engines. All items are platform/operational.

| # | Item | Owner | ETA |
|---|---|---|---|
| 1 | Add rate limiting on public POST endpoints | Engineering | 30-60 min |
| 2 | Add admin bearer-token guard on `/api/v3/admin/*` | Engineering | 20 min |
| 3 | Set `PUBLIC_APP_URL` + `SENDER_EMAIL` env in production | Ops | 5 min |
| 4 | Tighten `CORS_ORIGINS` to production hostname | Ops | 5 min |
| 5 | Verify Resend sender domain (SPF+DKIM+DMARC) | Ops | 30 min |
| 6 | Wire Sentry frontend + backend | Engineering | 30 min |
| 7 | Draft + publish retention policy update | Ops / Legal | 1-2 hr |
| 8 | Confirm Mongo backup retention window | Ops | 15 min |

Once #1-#8 are complete, RC-1.1 is launch-ready.
