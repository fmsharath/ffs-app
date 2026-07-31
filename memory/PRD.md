# FFQ V3 — Product Requirements Document

> ## 🧊 RC-1 FEATURE FREEZE · ACTIVE (Product Validation Mode)
> **Effective 2026-07-24 · lifts on the exit criteria in `memory/rc1/RC1_48HR_MONITORING.md §6`.**
>
> **Scope during freeze:** production deployment, env configuration, Resend SPF/DKIM/DMARC verification, 48-hour production monitoring, feedback capture in `RC1_FEEDBACK_LOG.md`, **internal validation dashboard at `GET /api/v3/dashboard`** (operational instrumentation only).
>
> **NOT permitted during freeze:** RC-2, Financial Age Confidence activation, FLN, Archetypes, Timeline, CRM integrations, user-facing UX enhancements. All requests get logged in `RC1_FEEDBACK_LOG.md §5-6` and deferred.
>
> **Emergency-patch triggers (integrity, data loss, security, deliverability collapse, boot failure, non-determinism) — see `RC1_48HR_MONITORING.md §5`.**

## Original problem statement

Re-platform the "Financial Fitness Quotient" (FFQ) app to a deterministic, governed system (FFQ-DESIGN-V3). App functions as a viral acquisition engine for an advisory practice. V3 requires strict separation of concerns: Truth Layer (CAD), Compute Layer (Rules Engine), and Narrative Layer (AINC). AI is ONLY allowed to verbalize pre-calculated deterministic outputs, never to derive behavioural truth. V3 builds alongside live V1 under `/v3/*` namespaces (zero disruption).

## Governance rules

- **NO invented behavioural conclusions** — ALL prose from certified deterministic engines.
- **FROZEN STATE** — engine drafts stay in `/memory/recovery_drafts/` until AC commands Phase 2 activation.
- **Backward compatibility** — additive canonical outputs; historical rows verify unchanged.
- **8-step atomic activation loop** per `memory/ffq_v3_engine_activation_workflow.md`.

## Current state (2026-07-24 · RC-1 Stabilization Mode complete — launch-ready)

**Baseline:** 271 passed / 45 strict xfailed (+42 new tests in this session, no regressions).

**Active engines:** Sprint 3 (`overall_ffq`, `pillar_scores`, `financial_age`) + Sprint 5 (`behavioural_readiness`, CERTIFIED). AINC v0.1.0-scaffold rendering 4 active blocks + 4 truthful pending diagnostics.

**Governance artifacts:**
- `readiness_composite_rule_v1.json` — **CERTIFIED**
- `followup_catalogue_v1.json` — **SCAFFOLD** (Financial Age Confidence fail-closed)

**RC-1 Stabilization additions (this session):**
- **Admin auth** — `backend/v3/security.py::require_admin` on every `/api/v3/admin/*` endpoint. Constant-time bearer compare (`hmac.compare_digest`). Fail-closed 503 when `V3_ADMIN_TOKEN` unset.
- **Rate limiting** — per-IP sliding window on 7 public POST endpoints. `V3_RATELIMIT_BYPASS` header hatch for ops load tests.
- **Sentry** — backend + frontend, env-gated. Backend: `send_default_pii=False`. Frontend: `beforeSend` strips request bodies, cookies, query strings.
- **Env validator** — `backend/v3/env_validator.py::validate_or_die` runs at startup; fails fast on missing production env vars (respects `APP_ENV=production` or `V3_STRICT_ENV=1`); rejects wildcard CORS in production.
- **Deployment docs** — `RC1_DEPLOYMENT_GUIDE.md` gained sections on SPF/DKIM/DMARC verification for Resend, admin-token setup, rate-limit table, Sentry init + source-map upload.
- **`RC1_FINAL_CHECKLIST.md`** — terminal readiness document across 10 dimensions (operational, security, deployment, monitoring, rollback, accessibility, smoke tests, governance, test baseline, deploy-time config).

**V3 route tree:**
`/` (RC-1 canonical entry → V3Landing, restored 2026-07-31 P0 routing fix), `/v3` (alias), `/v3/assess`, `/v3/assess/q`, `/v3/done`, `/v3/results/:assessmentId`, `/v3/share/:shareToken`. Legacy V1 kept reachable at `/v1`, `/quiz`, `/results/:resultId`, `/couples/:coupleId`, `/leaderboard`, `/privacy`, `/archetype/:slug`, `/admin/*`.

**2026-07-31 · P0 production routing fix (permitted under freeze — restores intended behaviour, no new features):** Root `/` was mapping to V1 `<Landing />`; 8 real users hit V1 `/quiz` and produced 0 V3 analytics events. `frontend/src/App.js` flipped `/` → `<V3Landing />`, added explicit `/v1` for legacy access, retained `/v3` alias and all V1 paths. Verified by `testing_agent_v3_fork` (iteration_11): V3 landing renders at `/`, V3 assessment flow reachable, `questionnaire_started` analytics counter increments in `/api/v3/admin/analytics/summary`, legacy `/v1` and `/quiz` intact. Backend baseline 295 passed / 45 xfailed / 0 failed unchanged.

**Endpoints (all RC-1.1+ endpoints preserved; admin subset now bearer-gated):**
- Public: `POST /api/v3/assessments`, `POST /api/v3/assessments/{id}/responses`, `POST /api/v3/assessments/{id}/finalize`, `GET /api/v3/assessments/{id}/share-card`, `GET /api/v3/assessments/{id}/narrative`, `POST /api/v3/assessments/{id}/share-links`, `GET/POST /api/v3/share/{token}/*`, `POST /api/v3/assessments/{id}/reminders`, `GET /api/v3/assessments/{id}/reminders`, `POST /api/v3/analytics/event`, `GET /api/v3/health/config`
- Admin (bearer-gated): `GET /api/v3/admin/integrity-audit`, `GET /api/v3/admin/observability`, `GET /api/v3/admin/analytics/summary`, `GET /api/v3/admin/reminders/pending`, `POST /api/v3/admin/reminders/dispatch`

**Deploy-time configuration remaining (11 items in `RC1_FINAL_CHECKLIST.md §10`):** `V3_ADMIN_TOKEN`, `PUBLIC_APP_URL`, `SENDER_EMAIL`, `RESEND_API_KEY`, `CORS_ORIGINS`, `APP_ENV=production`, `SENTRY_DSN`, `REACT_APP_SENTRY_DSN`, Resend domain DNS records verified, `RC1_ENV_REFERENCE.md` updated, post-deploy smoke archived.

**Stub engines (governance-blocked):** `financial_identity`, `primary_fln`, `archetype`, contradiction 92-rule expansion. `financial_age_confidence` scaffolded but fail-closed. **7 confidence-activation xfail tripwires remain armed.**

## Roadmap

**RC-1 (launch-ready · this session):** All operational P0s satisfied in code. 11 deploy-time env items remain (see §10 of final checklist).
**Post-launch (RC-1.2):** a11y polish (focus-visible rings, Esc-to-close on modal), mobile tap-targets, async-load of PostHog + Emergent scripts.
**RC-2 Path A activation gates (still AC-authored, governance-blocked):** follow-up catalogue rules, threshold table, GVD extension (R05).
**RC-3:** sequential Sprint 5 activations.

## Documents

- `memory/ffq_v3_engine_activation_workflow.md` — 8-step atomic activation contract
- `memory/PRODUCTION_READINESS_REPORT.md` — full production readiness assessment
- `memory/recovery_drafts/_ac_decisions_ledger.md` — provisional AC verdicts
- `memory/recovery_drafts/_cross_artifact_gaps.md` — 16 decision groups
- `memory/recovery_drafts/readiness_engine_spec_v1.draft.md` — active engine spec
- `memory/recovery_drafts/readiness_thresholds_v1.draft.md` — active engine thresholds
- `memory/recovery_drafts/confidence_engine_spec_v1.draft.md` — Model A axis (not yet validated)
- `memory/readiness_composite_rule_v1.activation_spot_audit.md` — activation audit
