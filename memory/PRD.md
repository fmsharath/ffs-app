# FFQ V3 — Product Requirements Document

## Original problem statement

Re-platform the "Financial Fitness Quotient" (FFQ) app to a deterministic, governed system (FFQ-DESIGN-V3). App functions as a viral acquisition engine for an advisory practice. V3 requires strict separation of concerns: Truth Layer (CAD), Compute Layer (Rules Engine), and Narrative Layer (AINC). AI is ONLY allowed to verbalize pre-calculated deterministic outputs, never to derive behavioural truth. V3 builds alongside live V1 under `/v3/*` namespaces (zero disruption).

## Governance rules

- **NO invented behavioural conclusions** — ALL prose from certified deterministic engines.
- **FROZEN STATE** — engine drafts stay in `/memory/recovery_drafts/` until AC commands Phase 2 activation.
- **Backward compatibility** — additive canonical outputs; historical rows verify unchanged.
- **8-step atomic activation loop** per `memory/ffq_v3_engine_activation_workflow.md`.

## Current state (2026-07-23 · post-RC-1 first delta)

**Baseline:** 219 passed / 38 strict xfailed (+15 new share-link unit tests). Production polish pass complete (iteration_9). Post-RC-1 QA pass complete (iteration_10 · 100% backend + 100% frontend).

**Active engines:**
- Sprint 3: `overall_ffq`, `pillar_scores`, `financial_age`
- Sprint 5: `readiness_composite_rule_v1` (activated 2026-06-16; GVD 50/50)
- AINC v0.1.0-scaffold: 4 active blocks, 4 truthful pending diagnostics

**V3 route tree:**
- `/v3` — landing
- `/v3/assess` — start session
- `/v3/assess/q` — 24-Q questionnaire
- `/v3/done` — completion bridge
- `/v3/results/:assessmentId` — results (share-card + banner + narrative + PDF + **Share-with-advisor modal**)
- `/v3/share/:shareToken` — Advisor Handoff Mode (token-scoped read-only reflection view, integrity-verified)

**Post-RC-1 additions (2026-07-23):**
- **RC-1 Deployment prep** — `.gitignore` unblocked for `.env`; deployment_agent status = warn (only V1 legacy WARN, out of scope). Stale endpoint references in `RC1_DEPLOYMENT_CHECKLIST.md`, `RC1_DEPLOYMENT_GUIDE.md`, `RC1_OPERATIONS_RUNBOOK.md` corrected to `/api/v3/health/config`. Deployment log entry added.
- **Advisor Handoff Mode** — `/api/v3/share/*` endpoints + `/v3/share/:shareToken` page. Governance identical to owner path: `verify_pipeline_run_or_fail` on mint AND consumption; fail-closed on unknown / revoked / expired tokens; token metadata endpoint does not leak `assessment_id`; PDF snapshot re-uses deterministic renderer with mode-aware filename/label.

**Stub engines (governance-blocked):** `financial_identity`, `primary_fln`, `archetype`, `financial_age_confidence`, contradiction 92-rule expansion.

## Roadmap (see PRODUCTION_READINESS_REPORT.md §4-6)

**RC-1 (deployment-ready):** V3 scaffold with governed transparency framing.
**RC-1.1 (this session):** Advisor Handoff Mode.
**RC-1.2 (P1 next):** Snapshot Reminder — in-app banner on return + Resend-delivered email nudge.
**RC-2:** G07 Batch 2 (archetype translation) OR follow-up catalogue authorship (Confidence Model A).
**RC-3:** GVD extensions + threshold tables → sequential Sprint 5 activations.

## Documents

- `memory/ffq_v3_engine_activation_workflow.md` — 8-step atomic activation contract
- `memory/PRODUCTION_READINESS_REPORT.md` — full production readiness assessment
- `memory/recovery_drafts/_ac_decisions_ledger.md` — provisional AC verdicts
- `memory/recovery_drafts/_cross_artifact_gaps.md` — 16 decision groups
- `memory/recovery_drafts/readiness_engine_spec_v1.draft.md` — active engine spec
- `memory/recovery_drafts/readiness_thresholds_v1.draft.md` — active engine thresholds
- `memory/recovery_drafts/confidence_engine_spec_v1.draft.md` — Model A axis (not yet validated)
- `memory/readiness_composite_rule_v1.activation_spot_audit.md` — activation audit
