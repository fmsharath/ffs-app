# FFQ V3 — Product Requirements Document

## Original problem statement

Re-platform the "Financial Fitness Quotient" (FFQ) app to a deterministic, governed system (FFQ-DESIGN-V3). App functions as a viral acquisition engine for an advisory practice. V3 requires strict separation of concerns: Truth Layer (CAD), Compute Layer (Rules Engine), and Narrative Layer (AINC). AI is ONLY allowed to verbalize pre-calculated deterministic outputs, never to derive behavioural truth. V3 builds alongside live V1 under `/v3/*` namespaces (zero disruption).

## Governance rules

- **NO invented behavioural conclusions** — ALL prose from certified deterministic engines.
- **FROZEN STATE** — engine drafts stay in `/memory/recovery_drafts/` until AC commands Phase 2 activation.
- **Backward compatibility** — additive canonical outputs; historical rows verify unchanged.
- **8-step atomic activation loop** per `memory/ffq_v3_engine_activation_workflow.md`.

## Current state (2026-07-23 · post-RC-1 second delta — RC-2 Path A scaffold)

**Baseline:** 229 passed / 45 strict xfailed (+10 new scaffold-invariant tests, +7 new xfail tripwires vs 219/38). Production polish pass complete (iteration_9). Post-RC-1 QA pass complete (iteration_10 · 100% backend + 100% frontend).

**Active engines:**
- Sprint 3: `overall_ffq`, `pillar_scores`, `financial_age`
- Sprint 5: `readiness_composite_rule_v1` (activated 2026-06-16; GVD 50/50)
- AINC v0.1.0-scaffold: 4 active blocks, 4 truthful pending diagnostics

**Governance artifacts registered:**
- `readiness_composite_rule_v1.json` — status **CERTIFIED** (behavioural_readiness active)
- `followup_catalogue_v1.json` — status **SCAFFOLD** (financial_age_confidence remains fail-closed; empty catalogue, awaiting AC ratification)

**V3 route tree:**
- `/v3` — landing
- `/v3/assess` — start session
- `/v3/assess/q` — 24-Q questionnaire
- `/v3/done` — completion bridge
- `/v3/results/:assessmentId` — results (share-card + banner + narrative + PDF + Share-with-advisor modal)
- `/v3/share/:shareToken` — Advisor Handoff Mode (token-scoped read-only reflection view, integrity-verified)

**Post-RC-1 additions:**
- **RC-1 Deployment prep** (2026-07-23) — `.gitignore` unblocked for `.env`; deployment_agent = warn (V1 legacy only); stale endpoint refs corrected in RC-1 docs.
- **Advisor Handoff Mode** (2026-07-23) — `/api/v3/share/*` endpoints + `/v3/share/:shareToken` page. Governance identical to owner path; testing subagent 100% pass.
- **RC-2 Path A scaffold** (2026-07-23) — `followup_catalogue_v1.json` scaffold artifact, loader wiring with `get_followup_catalogue_artifact()` + `get_followup_catalogue_status()`, pure `services/confidence_evidence.py` FEI helper, engine `evaluate_financial_age_confidence` upgraded to consume catalogue+thresholds while remaining fail-closed (envelope byte-identical to pre-scaffold stub). 17 new tests (10 scaffold-invariant passing + 7 xfail-strict certification tripwires). NO activation — awaiting AC-authored catalogue rules + threshold table.

**Stub engines (governance-blocked):** `financial_identity`, `primary_fln`, `archetype`, contradiction 92-rule expansion. `financial_age_confidence` now has scaffold plumbing but remains fail-closed.

## Roadmap (see PRODUCTION_READINESS_REPORT.md §4-6)

**RC-1 (deployment-ready):** V3 scaffold with governed transparency framing.
**RC-1.1:** Advisor Handoff Mode.
**RC-1.2 (P1 next):** Advisor Copy Polish → Rich Share Preview (OG metadata) → Snapshot Reminder.
**RC-2 Path A activation gates (AC-authored):**
  1. Follow-up catalogue rules — per-Q `applicable_when` + `completion_predicate`
  2. Threshold table — `T_HIGH`, `T_MEDIUM`, `T_NULL_RATIO` (in `financial_age_confidence_rule_v1.json` or `rules_engine.json §confidence_rules`)
  3. GVD extension (R05) — `followup_snapshot` per CVC
**RC-3:** G07 Batch 2 (archetype translation) OR sequential Sprint 5 activations (FLN → Identity → Archetype → Contradictions).

## Documents

- `memory/ffq_v3_engine_activation_workflow.md` — 8-step atomic activation contract
- `memory/PRODUCTION_READINESS_REPORT.md` — full production readiness assessment
- `memory/recovery_drafts/_ac_decisions_ledger.md` — provisional AC verdicts
- `memory/recovery_drafts/_cross_artifact_gaps.md` — 16 decision groups
- `memory/recovery_drafts/readiness_engine_spec_v1.draft.md` — active engine spec
- `memory/recovery_drafts/readiness_thresholds_v1.draft.md` — active engine thresholds
- `memory/recovery_drafts/confidence_engine_spec_v1.draft.md` — Model A axis (not yet validated)
- `memory/readiness_composite_rule_v1.activation_spot_audit.md` — activation audit
