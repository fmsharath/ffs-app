# FFQ V3 — Product Requirements Document

## Original problem statement

Re-platform the "Financial Fitness Quotient" (FFQ) app to a deterministic, governed system (FFQ-DESIGN-V3). App functions as a viral acquisition engine for an advisory practice. V3 requires strict separation of concerns: Truth Layer (CAD), Compute Layer (Rules Engine), and Narrative Layer (AINC). AI is ONLY allowed to verbalize pre-calculated deterministic outputs, never to derive behavioural truth. V3 builds alongside live V1 under `/v3/*` namespaces (zero disruption).

## Governance rules

- **NO invented behavioural conclusions** — ALL prose from certified deterministic engines.
- **FROZEN STATE** — engine drafts stay in `/memory/recovery_drafts/` until AC commands Phase 2 activation.
- **Backward compatibility** — additive canonical outputs; historical rows verify unchanged.
- **8-step atomic activation loop** per `memory/ffq_v3_engine_activation_workflow.md`.

## Current state (2026-07-24 · RC-1.1 Product Hardening complete)

**Baseline:** 251 passed / 45 strict xfailed (+22 new RC-1.1 tests).

**Active engines:**
- Sprint 3: `overall_ffq`, `pillar_scores`, `financial_age`
- Sprint 5: `readiness_composite_rule_v1` (CERTIFIED)
- AINC v0.1.0-scaffold: 4 active blocks, 4 truthful pending diagnostics

**Governance artifacts registered:**
- `readiness_composite_rule_v1.json` — **CERTIFIED** (behavioural_readiness active)
- `followup_catalogue_v1.json` — **SCAFFOLD** (Financial Age Confidence remains fail-closed)

**V3 route tree:**
- `/v3` — landing
- `/v3/assess`, `/v3/assess/q`, `/v3/done`
- `/v3/results/:assessmentId` — reflection + Share-with-advisor modal + PDF
- `/v3/share/:shareToken` — Advisor handoff (warm copy)

**RC-1.1 additions (this session):**
- **Advisor Copy Polish** — warm, human tone across ribbon, modal, error copy, onboarding banner
- **Rich Share Preview** — `/api/v3/share/{token}/preview` OG-tagged HTML bridge + `/api/v3/share/{token}/og.png` deterministic PIL PNG (1200×630, cached). Default OG tags added to `public/index.html`.
- **Snapshot Reminder Infrastructure** — `services/reminders.py` with deterministic email templates, `POST /api/v3/assessments/{id}/reminders`, `POST /api/v3/admin/reminders/dispatch`, Resend integration reused from V1. Emails reference only certified block titles; idempotent via `message_sha`.
- **Early Product Analytics** — `services/analytics.py` + `POST /api/v3/analytics/event` + `GET /api/v3/admin/analytics/summary`. PII-minimal, allow-listed event vocabulary, no behavioural profiling. Frontend event emitters wired into V3AssessStart, V3Done, V3ResultsScaffold, V3AdvisorShare, PDF download.
- **RC1.1_PRODUCTION_AUDIT.md** — full accessibility / mobile / performance / security / broken-link / error-handling / empty-state / loading-state audit.
- **RC1.1_LAUNCH_READINESS.md** — env vars, backups, monitoring, error reporting, rate limiting, email deliverability, SSL, robots/sitemap, privacy, admin recovery, rollback, smoke tests.

**Endpoints (RC-1.1 new):**
- `GET  /api/v3/share/{token}/preview` — OG-tagged HTML for social/messenger crawlers
- `GET  /api/v3/share/{token}/og.png` — deterministic 1200×630 PNG (cached)
- `POST /api/v3/assessments/{id}/reminders` — opt-in for 7d + 30d
- `GET  /api/v3/assessments/{id}/reminders` — list rows
- `GET  /api/v3/admin/reminders/pending` — queue inspection
- `POST /api/v3/admin/reminders/dispatch` — send due reminders (dry_run supported)
- `POST /api/v3/analytics/event` — event ingest (allow-listed)
- `GET  /api/v3/admin/analytics/summary` — aggregated funnel + device split

**Pre-launch P0 blockers** (see `RC1.1_LAUNCH_READINESS.md §13`):
1. Rate limiting on public POST endpoints
2. Admin bearer-token guard on `/api/v3/admin/*`
3. `PUBLIC_APP_URL` + `SENDER_EMAIL` env in prod
4. `CORS_ORIGINS` tightened to production hostname
5. Resend sender domain verified (SPF+DKIM+DMARC)
6. Sentry (frontend + backend)
7. Retention policy published
8. Confirm Mongo backup retention window

**Stub engines (governance-blocked):** `financial_identity`, `primary_fln`, `archetype`, contradiction 92-rule expansion. `financial_age_confidence` scaffolded but fail-closed.

## Roadmap

**RC-1.1 (complete):** Advisor Copy Polish + Rich Share Preview + Snapshot Reminder + Analytics + audits.
**RC-1.2 (pending user direction):** Address the 8 P0 launch blockers above (all platform/operational, no engine changes).
**RC-2 Path A activation gates (AC-authored, still governance-blocked):**
  1. Follow-up catalogue rules
  2. Threshold table
  3. GVD extension (R05)
**RC-3:** G07 Batch 2 or sequential Sprint 5 activations.

## Documents

- `memory/ffq_v3_engine_activation_workflow.md` — 8-step atomic activation contract
- `memory/PRODUCTION_READINESS_REPORT.md` — full production readiness assessment
- `memory/recovery_drafts/_ac_decisions_ledger.md` — provisional AC verdicts
- `memory/recovery_drafts/_cross_artifact_gaps.md` — 16 decision groups
- `memory/recovery_drafts/readiness_engine_spec_v1.draft.md` — active engine spec
- `memory/recovery_drafts/readiness_thresholds_v1.draft.md` — active engine thresholds
- `memory/recovery_drafts/confidence_engine_spec_v1.draft.md` — Model A axis (not yet validated)
- `memory/readiness_composite_rule_v1.activation_spot_audit.md` — activation audit
