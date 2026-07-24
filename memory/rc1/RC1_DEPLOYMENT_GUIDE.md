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

## 8. Resend (reminder email) domain verification

The snapshot reminder feature dispatches email via Resend. Sandbox sender `onboarding@resend.dev` MUST NOT be used in production — messages will land in spam or bounce.

**Before enabling reminder dispatch in production:**

1. **Verify a sender domain in Resend.** Log in at https://resend.com/domains → **Add Domain** → enter the FFQ production domain (e.g. `fynfit.com` or a dedicated subdomain such as `notifications.fynfit.com`).

2. **Publish the DNS records shown by Resend on the FFQ zone.** Typical records:

   **SPF (TXT on `@` or the sender subdomain):**
   ```
   v=spf1 include:_spf.resend.com ~all
   ```
   If you already have an SPF record, MERGE the include — do NOT publish two SPF records (breaks alignment).

   **DKIM (CNAME).** Resend generates one or two selectors, e.g.:
   ```
   resend._domainkey.<subdomain>   CNAME   <hash>.dkim.resend.com
   ```
   Copy the selector name + target verbatim from the Resend UI.

   **DMARC (TXT on `_dmarc.<domain>`):**
   ```
   v=DMARC1; p=none; rua=mailto:dmarc-reports@<domain>; adkim=s; aspf=s
   ```
   Start with `p=none` for two weeks, monitor aggregate reports, then move to `p=quarantine` and eventually `p=reject` once you have zero misalignments.

3. **Wait for propagation** (5-60 minutes) then click **Verify** in the Resend UI. All three records MUST show verified before enabling reminder dispatch.

4. **Set `SENDER_EMAIL`** in the production `backend/.env` to the verified address (e.g. `reminders@notifications.fynfit.com`). Never use `onboarding@resend.dev` in production.

5. **Set `RESEND_API_KEY`** in the production `backend/.env` — a production key from https://resend.com/api-keys (scoped to `Full access` or `Sending access`).

6. **Test deliverability** immediately after: opt-in a monitored inbox with `POST /api/v3/assessments/{id}/reminders` and force-dispatch with `POST /api/v3/admin/reminders/dispatch`. Confirm inbox delivery (Gmail + Apple Mail + Outlook) and check the Gmail "Show original" header for `SPF=pass`, `DKIM=pass`, `DMARC=pass`.

7. **Monitor** the Resend dashboard weekly for bounces/complaints. RC-1.2+ will add an automated bounce feedback loop.

## 9. Admin surface authentication

`/api/v3/admin/*` endpoints are gated by a bearer token. Without configuration they return `503 admin_sealed`.

**Set `V3_ADMIN_TOKEN` in production `backend/.env`** with a strong random string:
```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

Callers must send `Authorization: Bearer <token>`. Tests: `backend/v3/tests/test_rc1_stabilization.py::TestAdminAuth`.

## 10. Rate limiting

Public POST endpoints are rate-limited per client IP (X-Forwarded-For aware). Defaults:

| Endpoint | Limit |
|---|---|
| `POST /api/v3/assessments` | 5 / minute |
| `POST /api/v3/assessments/{id}/responses` | 60 / minute |
| `POST /api/v3/assessments/{id}/finalize` | 3 / minute |
| `POST /api/v3/assessments/{id}/share-links` | 10 / hour |
| `POST /api/v3/share/{token}/revoke` | 20 / hour |
| `POST /api/v3/assessments/{id}/reminders` | 5 / hour |
| `POST /api/v3/analytics/event` | 120 / minute |

If a burst is legitimately expected during a launch event, set `V3_RATELIMIT_BYPASS=<secret>` in the environment and send the value in the `X-Rate-Limit-Bypass` header. Not exposed to end users.

## 11. Sentry (optional but recommended for production)

**Backend:** set `SENTRY_DSN` in `backend/.env`. Optional: `SENTRY_TRACES_SAMPLE_RATE=0.05`, `SENTRY_RELEASE=ffq-v3-rc1`, `APP_ENV=production`. Backend init is `send_default_pii=False` — no request bodies, no headers with PII.

**Frontend:** set `REACT_APP_SENTRY_DSN` (and optionally `REACT_APP_ENV`, `REACT_APP_SENTRY_RELEASE`, `REACT_APP_SENTRY_TRACES_SAMPLE_RATE`) at build time. The frontend init strips `event.request.data`, `event.request.query_string`, and cookies before send — assessment responses never leave the pod.

**Source maps (frontend):** `yarn build` emits `.map` files alongside the JS bundles. Upload them to Sentry using `@sentry/cli`:
```bash
sentry-cli releases new "ffq-v3-rc1"
sentry-cli releases files "ffq-v3-rc1" upload-sourcemaps frontend/build/static/js --url-prefix "~/static/js"
sentry-cli releases finalize "ffq-v3-rc1"
```
Do NOT deploy `.map` files to the CDN in production.

## 12. External uptime monitoring (Uptime Robot / BetterStack / etc.)

A dedicated lightweight probe endpoint is available for external status pages:

```
GET /api/v3/health/probe
```

**Response contract:**
- `200 OK`  body: `{"status": "ok"}` — application booted, config valid, database reachable, ≥1 CERTIFIED artifact loaded
- `503`     body: `{"status": "unavailable"}` — any of the above failing
- `401`     body: `{"status": "unauthorized"}` — probe token required but not supplied

The response body is intentionally minimal — it never leaks which subsystem is degraded. Operators use `/api/v3/admin/system-health` (admin-bearer-gated) for that.

**Auth (optional):**
- If `V3_HEALTHPROBE_TOKEN` is **unset**, the probe is publicly reachable — the standard posture for uptime monitors.
- If `V3_HEALTHPROBE_TOKEN` is **set**, the probe requires either `?token=<value>` OR `Authorization: Bearer <value>`. The token is INDEPENDENT of `V3_ADMIN_TOKEN`, so rotating one does not disturb the other.

**Recommended uptime-monitor config:**
- Method: `GET`
- Interval: 1 or 5 minutes
- Alert if: status code ≠ 200 for 2 consecutive probes
- Optional keyword check: response body contains `"ok"`
- Timeout: 10 seconds (typical p50 is ~150 ms + your network latency)

**Performance:** the probe uses a dedicated Motor client with a 1.5-second server-selection timeout, so it cannot hold up the request-handling pool during a Mongo blip. Never proxied through the CAD/AINC pipeline.


**Backend:** set `SENTRY_DSN` in `backend/.env`. Optional: `SENTRY_TRACES_SAMPLE_RATE=0.05`, `SENTRY_RELEASE=ffq-v3-rc1`, `APP_ENV=production`. Backend init is `send_default_pii=False` — no request bodies, no headers with PII.

**Frontend:** set `REACT_APP_SENTRY_DSN` (and optionally `REACT_APP_ENV`, `REACT_APP_SENTRY_RELEASE`, `REACT_APP_SENTRY_TRACES_SAMPLE_RATE`) at build time. The frontend init strips `event.request.data`, `event.request.query_string`, and cookies before send — assessment responses never leave the pod.

**Source maps (frontend):** `yarn build` emits `.map` files alongside the JS bundles. Upload them to Sentry using `@sentry/cli`:
```bash
sentry-cli releases new "ffq-v3-rc1"
sentry-cli releases files "ffq-v3-rc1" upload-sourcemaps frontend/build/static/js --url-prefix "~/static/js"
sentry-cli releases finalize "ffq-v3-rc1"
```
Do NOT deploy `.map` files to the CDN in production.

