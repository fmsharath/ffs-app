# RC-1 Deployment Runbook — Day of Launch

**Purpose:** a chronological, copy-paste-friendly runbook for the person running the RC-1 production deploy. Every step is a checkbox. If a step fails, STOP and read `RC1_ROLLBACK_GUIDE.md` — do not improvise.

**Sibling docs:**
- `RC1_DEPLOYMENT_GUIDE.md` — reference documentation for each subsystem
- `RC1_ENV_REFERENCE.md` — every env var explained
- `RC1_FINAL_CHECKLIST.md` — the readiness gate this runbook was authorised against
- `RC1_48HR_MONITORING.md` — what to watch AFTER this runbook completes
- `RC1_ROLLBACK_GUIDE.md` — recovery if anything below fails

**Baseline at freeze:** 271 passed / 45 strict xfailed / 0 failed.

---

## T-24h · Pre-flight (do the day before)

- [ ] **Freeze acknowledged** — no code changes since `ffq-v3-rc1` tag; confirm with `git log --oneline -5`.
- [ ] **Env values gathered** into a secure secret manager. Do NOT paste secrets into chat / tickets / commits.
- [ ] **Resend account access confirmed** — you can reach https://resend.com/domains.
- [ ] **DNS console access confirmed** — you can publish TXT / CNAME records on the FFQ zone.
- [ ] **Emergent workspace admin access confirmed** — you can set env vars + trigger a deploy.
- [ ] **Rollback tag identified** — write the last known-good production tag here: `______________________`.

## T-6h · Resend domain verification

Do this early — DNS propagation can take up to an hour, sometimes longer.

- [ ] **Add a sender domain in Resend** (https://resend.com/domains → **Add Domain**). Recommended: a dedicated subdomain like `notifications.<production-domain>` to isolate deliverability reputation.
- [ ] **Publish the DNS records shown by Resend.** Typical set:
  - [ ] **SPF (TXT):** `v=spf1 include:_spf.resend.com ~all` (merge if you already have an SPF record — never publish two)
  - [ ] **DKIM (CNAME):** `resend._domainkey.<subdomain>` → `<hash>.dkim.resend.com` (copy the selector verbatim from the Resend UI)
  - [ ] **DMARC (TXT on `_dmarc.<domain>`):** `v=DMARC1; p=none; rua=mailto:dmarc-reports@<domain>; adkim=s; aspf=s`
- [ ] **Verify each record with `dig`:**
  ```bash
  dig +short TXT <domain>                    # expect the SPF include
  dig +short CNAME resend._domainkey.<sub>    # expect *.dkim.resend.com
  dig +short TXT _dmarc.<domain>              # expect the DMARC v=DMARC1 line
  ```
- [ ] **Click "Verify" in Resend UI.** All three records MUST show green. If not, wait 15 minutes and retry.

## T-2h · Production env configuration

Set every variable in the Emergent workspace **without** deploying yet. Reference: `RC1_ENV_REFERENCE.md`.

### Backend
- [ ] `V3_ADMIN_TOKEN` — generate a fresh 48-byte token: `python -c "import secrets;print(secrets.token_urlsafe(48))"`
- [ ] `PUBLIC_APP_URL=https://<production-domain>` (no trailing slash)
- [ ] `SENDER_EMAIL=reminders@notifications.<production-domain>` (must be the verified Resend sender)
- [ ] `RESEND_API_KEY` — production key from https://resend.com/api-keys
- [ ] `CORS_ORIGINS=https://<production-domain>` (never `*`)
- [ ] `APP_ENV=production` — activates the strict env validator
- [ ] `SENTRY_DSN` — backend Sentry project DSN
- [ ] `SENTRY_TRACES_SAMPLE_RATE=0.05` (optional; safe default)
- [ ] `SENTRY_RELEASE=ffq-v3-rc1`
- [ ] Keep existing: `MONGO_URL`, `DB_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` (V1)

### Frontend (build-time)
- [ ] `REACT_APP_BACKEND_URL=https://<production-domain>` (Emergent-managed; usually already set)
- [ ] `REACT_APP_SENTRY_DSN` — frontend Sentry project DSN
- [ ] `REACT_APP_ENV=production`
- [ ] `REACT_APP_SENTRY_RELEASE=ffq-v3-rc1`

## T-1h · Staging dry-run (optional but recommended)

If you have a staging pod that mirrors production shape, set `V3_STRICT_ENV=1` on it and restart. The env validator will refuse to boot if anything from the list above is missing. Fix any gaps here — production deploy should not surface first-time env errors.

- [ ] Staging boot passes with all production env vars set.
- [ ] Staging `curl -sf https://<staging>/api/v3/health/config` returns `status: "ok"`.
- [ ] Staging admin auth: `curl -H "Authorization: Bearer <TOKEN>" .../api/v3/admin/integrity-audit` returns 200; unauthed returns 401.
- [ ] Staging Sentry receives one deliberate test error (`throw new Error('rc1-launch-test')` in browser console once, or `sentry_sdk.capture_message("rc1-launch-test")` in a debug shell). Confirm event lands in the Sentry inbox and clean-up (mark resolved).

## T-0 · The deploy

- [ ] **Trigger the deploy** in the Emergent UI to the `ffq-v3-rc1` tag.
- [ ] **Watch `/var/log/supervisor/backend.err.log`** (or the platform's log tail). Look for:
  - `ffq.v3.env validate_or_die OK · production=True`
  - `[ffq.v3] Sentry backend initialised env=production`
  - `[ffq.v3] config boot OK`
  - Absence of any `INVARIANT_FAILED:` or `ENV_VALIDATION_FAILED:` lines.
- [ ] **If any invariant fails**: STOP. Do NOT retry. Go to `RC1_ROLLBACK_GUIDE.md` immediately.

## T+5m · Post-deploy smoke (mandatory)

Run the full smoke bash from `RC1.1_LAUNCH_READINESS.md §12` against the production URL. Key gates:

```bash
API=https://<production-domain>
ADMIN=<V3_ADMIN_TOKEN>

# 1. Health + integrity — MUST pass
curl -sf "$API/api/v3/health/config" | jq -r '.status,.constitution_version,.configs.readiness_composite_rule.status'
#   expect: ok, 2.0.0-v3, CERTIFIED

curl -sf -H "Authorization: Bearer $ADMIN" "$API/api/v3/admin/integrity-audit" | jq '.counts'
#   expect: canonical_outputs_integrity_violation = 0 on a fresh production deploy

# 2. Admin surface locked (unauth returns 401, not 200/500)
curl -so /dev/null -w "%{http_code}\n" "$API/api/v3/admin/integrity-audit"
#   expect: 401

# 3. Rate limit fires (burst 8 creates → last 3 = 429)
for i in $(seq 1 8); do
  curl -so /dev/null -w "$i:%{http_code} " -X POST "$API/api/v3/assessments" \
    -H 'Content-Type: application/json' -d '{"session_id":"launch_smoke_'"$i"'","identity_tier":"cookie"}'
done; echo
#   expect: 1:200 2:200 3:200 4:200 5:200 6:429 7:429 8:429

# 4. Preview + OG image scrape properly (WhatsApp / iMessage / Slack unfurl works)
TOKEN=$(curl -s -X POST "$API/api/v3/assessments/<AN_EXISTING_ASSESSMENT_ID>/share-links" \
  -H 'Content-Type: application/json' -d '{"mode":"advisor","expiry_days":7}' | jq -r .share_token)
curl -sf "$API/api/v3/share/$TOKEN/preview" | grep -c 'og:image\|twitter:card'
#   expect: 5
curl -sfI "$API/api/v3/share/$TOKEN/og.png" | grep -i content-type
#   expect: image/png
```

- [ ] All four smoke blocks pass with the expected outputs.
- [ ] Browser smoke: load `<PROD_URL>/v3`, click begin, answer 24 questions, land on results. Confirm ribbon-less owner view + share modal opens + polished copy.
- [ ] Mobile smoke: repeat on iOS Safari + Android Chrome (real devices, not emulator).

## T+15m · Reminder deliverability test

- [ ] Opt in a monitored inbox: `POST /api/v3/assessments/<ID>/reminders` with `{"email":"you@monitored.tld","consent":true}`.
- [ ] Force-dispatch: `POST /api/v3/admin/reminders/dispatch` (with the admin bearer).
- [ ] Confirm the reminder lands in the inbox (Gmail + Apple Mail + Outlook).
- [ ] In Gmail → **Show original** → verify all three: `SPF: PASS`, `DKIM: PASS`, `DMARC: PASS`.
- [ ] Clean up: `POST /api/v3/share/{token}/revoke` on the smoke share-link.

## T+30m · Sentry sanity

- [ ] Backend Sentry received the "initialised" breadcrumb.
- [ ] Frontend Sentry received a `pageview` (or a deliberate test error — clean up after).
- [ ] Set alert rules per `RC1_48HR_MONITORING.md §2`.

## T+1h · Log the deploy

- [ ] Append an entry to `RC1_DEPLOYMENT_LOG.md`:
  ```markdown
  ### YYYY-MM-DD HH:MM UTC · <deployer> (production deploy)
  - Tag: ffq-v3-rc1
  - Baseline: 271 passed / 45 xfailed (frozen)
  - Env vars set: <count>/13
  - Resend domain: <sub.domain> — SPF/DKIM/DMARC all verified
  - Post-deploy smoke: PASS (all 4 gates)
  - Reminder deliverability: PASS (SPF/DKIM/DMARC all pass in Gmail)
  - Sentry backend + frontend: receiving events
  - Rollback tag on standby: <previous-tag>
  ```
- [ ] Archive the smoke output.
- [ ] Move to `RC1_48HR_MONITORING.md` for the next two days.

---

## Stop conditions (rollback triggers)

STOP the deploy and roll back if ANY of these happen:

- Backend log contains `INVARIANT_FAILED:` or `ENV_VALIDATION_FAILED:` after start.
- `/api/v3/health/config` returns non-200 or `status != "ok"` after boot.
- `/api/v3/admin/integrity-audit` shows `canonical_outputs_integrity_violation > 0` on a fresh deploy.
- Smoke bash burst of 8 does NOT produce the expected 5×200 + 3×429 pattern.
- Reminder deliverability test fails SPF or DKIM in Gmail's "Show original".

Rollback procedure: `RC1_ROLLBACK_GUIDE.md`.
