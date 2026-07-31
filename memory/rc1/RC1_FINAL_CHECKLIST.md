# RC-1 Final Checklist — Stabilization Complete

**Date:** 2026-07-24
**Baseline:** 271 passed / 45 strict xfailed / 0 failed
**Scope:** V3 surface (`/v3/*` + `/api/v3/*`). V1 untouched.

This is the terminal readiness document for RC-1. Every item below is either ✅ satisfied in code + tests today, or ⚙️ requires a **configuration-only** step at deploy time (no code changes needed).

---

## 1. Operational

| # | Item | Status | Evidence |
|---|---|---|---|
| 1.1 | Admin surface (`/api/v3/admin/*`) is authenticated | ✅ | `backend/v3/security.py::require_admin` on `admin`, `reminders/admin/*`, `analytics/admin/*` routers. Verified 503→401→200 in live smoke. |
| 1.2 | Admin token uses constant-time comparison | ✅ | `hmac.compare_digest` — `test_rc1_stabilization.py::TestAdminAuth::test_constant_time_compare` |
| 1.3 | Admin sealed when token unset (fail-closed) | ✅ | `test_admin_sealed_when_token_unset` — live smoke returned 503 with `admin_sealed`. |
| 1.4 | Rate limits on public POST endpoints | ✅ | See §11 of `RC1_DEPLOYMENT_GUIDE.md`. Live smoke: burst 8 → 5×200 + 3×429. |
| 1.5 | Normal user experience unaffected | ✅ | Limits sized for real usage: 60 responses/min covers ≥3 concurrent users on the same NAT; 5 new-assessments/min covers ≥5 concurrent starts. |
| 1.6 | Rate-limit bypass hatch for ops load tests | ✅ | `V3_RATELIMIT_BYPASS` + `X-Rate-Limit-Bypass` header. Never exposed to end users. |
| 1.7 | Reminder dispatch idempotent + auditable | ✅ | `message_sha` per row; existing rows never re-inserted. |
| 1.8 | Reminders skip cleanly when Resend not configured | ✅ | Status `skipped`, reason `resend_not_configured`. No exceptions. |

---

## 2. Security

| # | Item | Status | Evidence |
|---|---|---|---|
| 2.1 | No hardcoded secrets in code | ✅ | `deployment_agent` clean. All keys from `.env`. |
| 2.2 | Env validator fails fast on missing production vars | ✅ | `backend/v3/env_validator.py::validate_or_die` — 8 tests in `test_rc1_stabilization.py::TestEnvValidator`. |
| 2.3 | Wildcard CORS rejected in production | ✅ | `test_production_rejects_wildcard_cors`. |
| 2.4 | Bearer token uses ≥ 192 bits entropy at generation time | ⚙️ | Deploy step: `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Documented in `RC1_DEPLOYMENT_GUIDE.md §9`. |
| 2.5 | Share tokens are 24-byte URL-safe (192 bits) | ✅ | `secrets.token_urlsafe(24)` — 15 tests in `test_share_link.py`. |
| 2.6 | HTML-escape user-derived values in preview HTML | ✅ | `html.escape()` in `_preview_html` + `_dead_link_html`. |
| 2.7 | Analytics events reject non-scalar meta | ✅ | `_sanitise_meta` — 4 tests. |
| 2.8 | Analytics events reject unlisted event names | ✅ | `ALLOWED_EVENTS` allow-list — 2 tests. |
| 2.9 | Sentry backend uses `send_default_pii=False` | ✅ | `server.py::startup_event` |
| 2.10 | Sentry frontend strips `request.data`, cookies, query string | ✅ | `frontend/src/index.js::beforeSend` |
| 2.11 | Fail-closed on manifest / config errors | ✅ | Loader raises `FailClosedError` — server refuses to start. |
| 2.12 | Fail-closed on integrity failures at read time | ✅ | `verify_pipeline_run_or_fail` on every share-card / narrative / share / preview / OG-image path. |
| 2.13 | No new AI/LLM calls introduced during stabilization | ✅ | Grep for `openai\|anthropic\|gemini\|claude\|LiteLLM\|LlmChat` in V3 routes returns zero hits. |

---

## 3. Deployment

| # | Item | Status | Evidence |
|---|---|---|---|
| 3.1 | `.gitignore` does not exclude `.env` | ✅ | Verified by `deployment_agent` re-scan. |
| 3.2 | All URLs, ports, tokens from env — no defaults | ✅ | `os.environ["MONGO_URL"]` (no `.get`) etc. |
| 3.3 | Endpoints match documented paths | ✅ | Corrected stale refs in `RC1_DEPLOYMENT_CHECKLIST.md`, `RC1_DEPLOYMENT_GUIDE.md`, `RC1_OPERATIONS_RUNBOOK.md`. |
| 3.4 | Deployment guide has SPF/DKIM/DMARC section | ✅ | `RC1_DEPLOYMENT_GUIDE.md §8`. |
| 3.5 | Deployment guide has admin-token setup section | ✅ | `RC1_DEPLOYMENT_GUIDE.md §9`. |
| 3.6 | Deployment guide has rate-limit table | ✅ | `RC1_DEPLOYMENT_GUIDE.md §10`. |
| 3.7 | Deployment guide has Sentry + source-map upload steps | ✅ | `RC1_DEPLOYMENT_GUIDE.md §11`. |
| 3.8 | Deployment log has RC-1 prep entry | ✅ | `RC1_DEPLOYMENT_LOG.md`. |
| 3.9 | Env reference lists every required + optional variable | ⚙️ | Recommended: update `RC1_ENV_REFERENCE.md` before launch with new vars: `V3_ADMIN_TOKEN`, `PUBLIC_APP_URL`, `SENDER_EMAIL`, `RESEND_API_KEY`, `SENTRY_DSN`, `REACT_APP_SENTRY_DSN`, `APP_ENV`, `V3_STRICT_ENV`, `V3_RATELIMIT_BYPASS`. |

---

## 4. Monitoring, logging, error reporting

| # | Item | Status | Evidence |
|---|---|---|---|
| 4.1 | Structured backend logs shipped to stdout | ✅ | `logger.info/warning/error` used consistently. |
| 4.2 | Boot invariants surfaced with `INVARIANT_FAILED:` prefix | ✅ | Loader + env validator. |
| 4.3 | In-process observability counters | ✅ | `GET /api/v3/admin/observability` (admin-gated). |
| 4.4 | Integrity audit endpoint | ✅ | `GET /api/v3/admin/integrity-audit` (admin-gated). |
| 4.5 | Analytics summary endpoint | ✅ | `GET /api/v3/admin/analytics/summary` (admin-gated). |
| 4.6 | Reminder queue inspection endpoint | ✅ | `GET /api/v3/admin/reminders/pending` (admin-gated). |
| 4.7 | Sentry backend integration (env-gated) | ✅ | Init in `startup_event`; refuses to init if `SENTRY_DSN` unset — no network activity. |
| 4.8 | Sentry frontend integration (env-gated) | ✅ | Init in `frontend/src/index.js`; refuses to init if `REACT_APP_SENTRY_DSN` unset. |
| 4.9 | Sentry `ErrorBoundary` wrapped around React tree | ✅ | `frontend/src/index.js`. |
| 4.10 | Alarms defined for production | ⚙️ | Documented in `RC1.1_LAUNCH_READINESS.md §3` — Ops sets thresholds. |

---

## 5. Rollback

| # | Item | Status | Evidence |
|---|---|---|---|
| 5.1 | Rollback procedure documented | ✅ | `RC1_ROLLBACK_GUIDE.md`. |
| 5.2 | Rollback preserves data (append-only pipeline_runs, share_links, reminders, analytics) | ✅ | All collections are append-only; rollback reverts code, not data. |
| 5.3 | Rollback smoke test defined | ✅ | `RC1_ROLLBACK_GUIDE.md` + smoke bash in `RC1.1_LAUNCH_READINESS.md §12`. |

---

## 6. Accessibility (baseline WCAG AA)

Full audit in `RC1.1_PRODUCTION_AUDIT.md §1`. Summary:

| # | Item | Status |
|---|---|---|
| 6.1 | Semantic landmarks on results + share pages | ✅ |
| 6.2 | Body-copy contrast passes AA | ✅ 14.6:1 |
| 6.3 | Muted color contrast — used only for eyebrow/footnote ≥ 10-11 px | ⚠️ Acceptable; documented for RC-1.2 refinement |
| 6.4 | All interactive elements carry `data-testid` | ✅ |
| 6.5 | Modal `aria-modal="true"` + `role="dialog"` | ✅ |
| 6.6 | Alt/aria-hidden on decorative elements | ✅ |
| 6.7 | Focus outlines visible (Tailwind default) | ⚠️ Recommended: add `focus-visible:ring-2` in RC-1.2 |
| 6.8 | Reduced-motion respected | ✅ (no motion animations to guard) |

None of the ⚠️ items block launch.

---

## 7. Smoke tests

| # | Item | Status |
|---|---|---|
| 7.1 | Full-flow curl script in launch readiness doc | ✅ `RC1.1_LAUNCH_READINESS.md §12` |
| 7.2 | Fail-closed sanity checks (bogus token → 404, revoked → 410) | ✅ |
| 7.3 | Admin auth smoke (503→401→200) | ✅ verified live |
| 7.4 | Rate limit smoke (burst → 429) | ✅ verified live |
| 7.5 | OG preview endpoint returns valid HTML with OG tags | ✅ live smoke: 5 `og:*` / `twitter:*` meta tags |
| 7.6 | OG PNG endpoint returns valid PNG | ✅ live smoke: PNG magic present, 30 KB |
| 7.7 | Reminder opt-in inserts 2 rows | ✅ |
| 7.8 | Analytics ingest + summary end-to-end | ✅ |

---

## 8. Governance posture (preserved)

| # | Item | Status |
|---|---|---|
| 8.1 | Certified engines untouched | ✅ |
| 8.2 | `canonical_outputs_hash` unchanged for identical inputs | ✅ |
| 8.3 | Follow-up catalogue remains SCAFFOLD | ✅ |
| 8.4 | `financial_age_confidence` remains fail-closed | ✅ |
| 8.5 | No new constitutional artifacts introduced during stabilization | ✅ |
| 8.6 | No new AI/LLM integration introduced | ✅ |
| 8.7 | Sprint 5 activation gates unchanged (7 xfail-strict tripwires still armed) | ✅ |
| 8.8 | Deterministic behaviour preserved | ✅ |

---

## 9. Test baseline

```
$ python -m pytest backend/v3/tests/ -q
271 passed, 45 xfailed, 1 warning in 2.02s
```

Session progression:
- Post-RC-1 start:   204 passed / 38 xfailed
- + Advisor Handoff: 219 passed / 38 xfailed (+15)
- + Confidence scaffold: 229 passed / 45 xfailed (+10, +7 xfail tripwires)
- + RC-1.1 infra:    251 passed / 45 xfailed (+22)
- + Stabilization:   **271 passed / 45 xfailed (+20)**

All engines certified today remain untouched. All 7 confidence-activation tripwires remain armed at `xfail(strict=True)`.

---

## 10. Deploy-time configuration checklist

Everything above is either ✅ landed in code, or ⚙️ needs to be set in the production environment. The ⚙️ items:

- [ ] `V3_ADMIN_TOKEN` — 48-byte URL-safe secret (see `RC1_DEPLOYMENT_GUIDE.md §9`)
- [ ] `PUBLIC_APP_URL` — absolute production URL (e.g. `https://app.fynfit.com`)
- [ ] `SENDER_EMAIL` — verified Resend sender (e.g. `reminders@notifications.fynfit.com`)
- [ ] `RESEND_API_KEY` — production Resend key
- [ ] `CORS_ORIGINS` — comma-separated production hostnames (never `*`)
- [ ] `APP_ENV=production` — activates the strict env validator
- [ ] `SENTRY_DSN` — backend Sentry project DSN
- [ ] `REACT_APP_SENTRY_DSN` — frontend Sentry project DSN (build-time)
- [ ] Resend domain SPF+DKIM+DMARC verified (see `RC1_DEPLOYMENT_GUIDE.md §8`)
- [ ] `RC1_ENV_REFERENCE.md` updated with the new vars
- [ ] Post-deploy smoke bash (`RC1.1_LAUNCH_READINESS.md §12`) run against production and archived

Once these 11 items are done in your production environment, RC-1 is **launch-ready**.
