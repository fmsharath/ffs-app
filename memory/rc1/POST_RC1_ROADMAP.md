# Post-RC-1 Roadmap

Future work branches from `ffq-v3-rc1` — never mutates it. Each RC brings its own atomic activation cycle, its own deployment checklist, its own operations sign-off.

## RC-2 — Second Sprint 5 engine activation

**Goal:** activate the next engine in the AC-ordered chain that has an unblocked technical path.

### Candidate paths (AC-directed order)

**Path A — Follow-Up Enrichment authorship → `financial_age_confidence_rule_v1`**
1. AC authors follow-up catalogue (`applicable_when` + `completion_predicate` per follow-up question).
2. GVD extended with per-CVC follow-up snapshots (R05 couple).
3. AC authors confidence threshold table (`T_HIGH`, `T_MEDIUM`, `T_NULL_RATIO`).
4. R01' Confidence re-run against extended GVD.
5. On pass → 8-step atomic activation for `financial_age_confidence_rule_v1`.
6. AINC gate opens for `age_confidence` narrative block.
7. Refresh synthetic goldens per R11 A doctrine.

**Path B — G07 Batch 2 (archetype primary + secondary translation)**
1. Author `q_band_thresholds_v1.json` (per Q, band boundaries in the 1–5 range).
2. Structurally translate the 16 archetype conditions using Q-band grammar (G01 A).
3. GVD extension: add ≥1 CVC per 8 archetypes (G08 A ruling).
4. R01' Archetype on extended corpus.
5. On pass → 8-step atomic activation for `archetype_conditions_v1`.
6. AINC gate opens for `opening_identity` (still gated on `financial_identity` too).
7. Refresh synthetic goldens per R11 A doctrine.

Either path preserves the FROZEN STATE contract; the AC picks the priority.

### RC-2 exit criteria
- Backend baseline shifts from `204 passed / 38 xfailed` → new locked pair (e.g., `210 passed / N xfailed`).
- New engine's activation certification suite lands with the same 9-test taxonomy used by readiness.
- Frontend requires no code change — the AINC scaffold plug-in architecture flips the newly-activated block from pending to prose automatically.

## RC-3 — Full Sprint 5 chain + narrative-spec closure

**Goal:** activate the remaining Sprint 5 engines and land the narrative prose bodies.

### Sequence (AC-locked)
1. `reflection_gap_fln_mapping_v1` — requires G07 92-rule translation + G05 crosswalk (`taxonomy_crosswalk_v1`). Simultaneous with GVD scale audit.
2. `fln_identity_mapping_v1` — consumes FLN, straightforward once FLN lands.
3. `archetype_conditions_v1` — if not activated in RC-2.
4. `contradiction_conditions_v1` (92-rule expansion) — Batches 3..N per G07 staged plan.
5. Full `narrative_spec_v1` — AC-authored prose for all 10 K2 artefacts.

### RC-3 exit criteria
- All 8 narrative blocks render prose; onboarding banner naturally hides.
- 38 strict xfails pay down to 0 (or a small governance-locked residue for genuinely deferred cases).
- AINC engine version bumps from `0.1.0-scaffold` → `1.0.0` (full-coverage release).
- Full-flow user-facing snapshot no longer contains a `Composing soon` section.

## Post-RC-3 features (deferred earlier)

- **Copy Link Share** — private link per assessment for revisits/forwarding. _(Landed in RC-1.1 as Advisor Handoff Mode.)_
- **Score History Timeline** — user's finalised reflections over time.
- **Advisor Handoff Mode** — advisor-oriented rendering of the same deterministic content. _(Landed in RC-1.1.)_
- **Snapshot Reminder** — prompt returning users when a fresher snapshot is available. _(Backend infrastructure landed in RC-1.1; deliverability wiring depends on production Resend verification.)_
- **CRM integration** — advisory practice lead capture and routing.
- **CVS Runner** — Certified Verification Sweep infrastructure.
- **Runtime Trace Console** — per-run trace UI.

## Post-freeze backlog (added during RC-1 Validation Mode)

_Approved by user during the freeze; DO NOT begin until the 48-hour window closes cleanly and `RC1_FEEDBACK_LOG.md` has been reviewed._

### Production Observability Dashboard v2
Expand the existing internal validation dashboard (`GET /api/v3/dashboard`) with historical / trend views once RC-1 has real production data to feed them.

**Scope:**
- 7-day funnel trends (assessments started + completed + completion-rate over time)
- Advisor share trends (links created / opened / open-rate over time)
- Reminder delivery success trend (sent / failed / bounce over time)
- Deployment history (list of tag → deployed-at from `RC1_DEPLOYMENT_LOG.md`)
- System uptime history (rolling window of `/api/v3/health/probe` results)

**Constraints (carry forward from RC-1):**
- Admin-bearer gated (reuse `V3_ADMIN_TOKEN`)
- Internal-only, no user-facing surface
- No charts imported from external libraries unless approved (sparklines OK in inline SVG)
- No predictions, no AI summaries, no behavioural profiling
- All trends must be deterministic aggregates of the events we already collect — no new instrumentation without an explicit decision
- Uptime history must be time-bucketed from an on-disk log of probe results (a small append-only collection or a rolling file) — do NOT proxy an external service
- No governance-artifact changes; certified engines untouched

**Explicit non-goals:**
- Public status page — rejected during RC-1 freeze (2026-07-24). Do not revisit unless production users or advisors request it.

**Sequencing:** takes RC-1.2 slot IF real usage data indicates that ops-side pattern-spotting is the top pain. Otherwise deprioritise behind whatever the feedback log surfaces.

### Rejected during RC-1 freeze (record so we don't re-propose)

| Idea | Rejected on | Reason |
|---|---|---|
| Public `/api/v3/status` page (green/red dot) | 2026-07-24 | Authenticated dashboard + external uptime monitor are sufficient. Defer until production users or advisors ask. |

## Governance invariants across all future RCs

1. Every engine activation runs the 8-step atomic loop in `memory/ffq_v3_engine_activation_workflow.md`.
2. Every activation ships with a 9-test certification suite (determinism, output-bucket coverage, non-interference, historical immutability, tamper detection, forward-compat regression, compat-class agreement, rollback rehearsal, GVD paydown).
3. Compatibility class is declared per-engine and enforced by the manifest + boot invariants.
4. No prose is authored client-side. Ever.
5. Pending diagnostics are truth-first UX, not bugs.
6. FROZEN STATE preserved for every not-yet-activated engine.
7. RC-1 remains the immutable baseline; branches spawn from it; hotfixes ship as RC-1.x with the same discipline.
