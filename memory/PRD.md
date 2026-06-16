# The Financial Fitness Quotient
A Sharath Mascarenhas initiative · Tagline: "Measure the strength of your financial life."

## Stack
FastAPI + React (CRA) + MongoDB. Resend for lead emails. JWT cookie auth (admin). jsPDF + html2canvas for downloadable artifacts.

## Implemented (Dec 2025 → Feb 2026)


### Feb 2026 — FFQ-DESIGN-V3 Sprint 5 Scaffolding (drafts-first + fail-closed stubs) ✅
Per Architecture Council ruling: "Do not invent derivation logic or heuristic mappings." Sprint 5 ships SCAFFOLDING ONLY.
- **Forensic finding**: DIMM v1.0, CTT v1.0, DFMRS v2.0, AINC v2.0 + frozen rules_engine.json contain ZERO certified mapping content for Identity / FLN / Archetype / Readiness composite / Age confidence. Same governance wall as contradictions C001–C092.
- **5 governed mapping spec drafts published** in `/app/memory/`: `ffq_v3_fln_identity_mapping_spec.md`, `ffq_v3_reflection_gap_fln_mapping_spec.md`, `ffq_v3_archetype_conditions_spec.md`, `ffq_v3_readiness_composite_rule_spec.md`, `ffq_v3_financial_age_confidence_rule_spec.md`. Each follows the standard workflow (mapping spec → review → SHA-lock → freeze).
- **5 engine stubs** (`v3/services/sprint5_engines.py`) — every engine returns `{executable: false, reason: "pending_artifact:<file>", specification: "<spec path>"}`. Single catalogue drives both pipeline + status block. Forward-compatible: when an artifact lands, only the per-engine evaluate_* changes; schema unchanged.
- **Pipeline integration** — `primary_fln`, `financial_identity`, `archetype`, `behavioural_readiness`, `financial_age_confidence`, plus `sprint5_engine_status` dict all stamped on every `/finalize` response and persisted on `v3_pipeline_runs`.
- **Replay invariant holds with stubs** — `replay_fingerprint` is computed AFTER Sprint 5 stubs land, so byte-stability covers the full Sprint 5 surface today and continues when stubs flip to real outputs.
- **No-invention guarantee enforced** by pytest — forbidden output keys like `identity_id`, `fln_id`, `archetype`, `age`, `confidence` MUST NOT appear in stub output. `TestForwardCompatibilityTripwire.test_no_engine_silently_became_executable` will fail loudly when any engine flips, forcing engineer acknowledgement in the same PR (Sprint 5 equivalent of GVD strict-xfail).
- **Test suite: 68 passed, 38 xfailed** (15 new Sprint 5 tests added).
- Live verification: every /finalize response carries `sprint5_engine_status` with exact missing-artifact names + memory spec paths.
- Acceptance doc: `/app/memory/ffq_v3_sprint5_acceptance.md`

### Feb 2026 — FFQ-DESIGN-V3 Sprint 4 (Contradictions · Reflection Gaps · Opportunities · Lead Signals · Follow-ups) ✅
Snapshot-only deterministic engines layered onto Sprint 3 pipeline. No prose interpretation.
- **Deterministic Contradiction Evaluator** (`v3/services/contradiction_evaluator.py`) — parses ONLY structured conditions. **6 Cross-Question rules (C093–C098) execute**; **92 Question-Level rules (C001–C092) marked `not_executable_pending_structured_condition`** (loaded + traceable but never fired without certified structured conditions). Pipeline stamps `contradiction_coverage: "partial"` until C001–C092 are certified.
- **Reflection Gap generator** (`v3/services/reflection_gaps.py`) — max 3 per assessment (constitutional ceiling). Sourced from fired contradictions only. Deterministic severity-ranked ordering.
- **Opportunity Stack engine** (`v3/services/opportunity_engine.py`) — uniform trigger across all 51 certified rules. Three-tier output `{immediate, next, later}` per uniform priority_logic.
- **Lead Signal engine** (`v3/services/lead_signals.py`) — uniform trigger across all 90 certified rules. Confidence-tagged (`High|Medium|Low`, never binary). Server-side fields (severity_rule, crm_tag, why_it_matters, suggested_internal_action) stripped from client payload.
- **Follow-up Response capture** (`v3/services/followup_store.py` + `POST /api/v3/assessments/{id}/followups`) — append-only enrichment. Pytest invariant `test_followup_enrichment_does_not_change_score_path` proves canonical outputs (Identity/Age/FLN/Score/ATTR) are byte-identical with/without follow-ups.
- **Pipeline chain** per AC order: score → ATTR → contradictions → reflection gaps → opportunities → lead signals → readiness → financial age → replay_fingerprint.
- **Persistence** extends `v3_pipeline_runs` with contradictions, reflection_gaps, opportunity_stack, opportunities_full, lead_signals_internal, contradiction_coverage.
- **Test suite: 53 passed, 38 xfailed** (xfails = GVD CVCs awaiting Sprint 5 DI/Identity/FLN engines).
- **Backlog item filed**: `/app/memory/ffq_v3_contradiction_conditions_backlog.md` — governed `contradiction_conditions_v1.json` artifact spec covering C001–C098. Workflow: mapping spec → review → generation → SHA lock → boot validation → freeze approval.
- Acceptance doc: `/app/memory/ffq_v3_sprint4_acceptance.md`

### Feb 2026 — FFQ-DESIGN-V3 Sprint 3 (deterministic Rules Engine + 50-case GVD) ✅
Greenfield V3 namespace (`/api/v3/*`, `/v3/*`) — V1 untouched.
- **Frozen configuration** — `cad.json` (45 ATTRs) + `rules_engine.json` (598 governance rows across 14 sheets) + `gvd.json` (50 certified validation cases) generated/byte-verified via `/app/scripts/v3_sprint3_*.py`. SHAs locked in `config_manifest.json` with cross-version compatibility matrix.
- **Fail-closed loader** boots with 12 invariants (counts, version compat, 0 orphan ATTR_*, 0 orphan Q-ids, pillar consistency, GVD case ATTRs resolve, GVD case Qs resolve). Any violation → app refuses to serve.
- **Shared normalization layer** (`v3/config/normalization.py`, versioned) — single source of truth for regex token extraction; used by loader + scoring pipeline + GVD harness (no parser drift).
- **Append-only Canonical ATTR Store** (`v3_attr_aggregations`) — never mutated; recomputation increments `derivation_seq`. 277 records per assessment.
- **Snapshot-only scoring pipeline** (`v3/services/scoring_pipeline.py`) — pure deterministic function. Inputs → normalize → weight → pillar → overall → ATTR aggregation → score band → behaviour labels → readiness → financial age.
- **Version Ledger enhanced** — every assessment records manifest_sha + 4 source_shas + 4 json_shas + `assessment_runtime_hash` (composite SHA-256 of all canonical SHAs). Same configs → identical hash; any change → new fingerprint.
- **Canonical Replay invariant** — every `v3_pipeline_runs` record carries `replay_fingerprint` (SHA-256 of canonical-sorted-key result JSON). Same inputs → byte-identical fingerprint, guaranteed. Production-verified.
- **`/api/v3/assessments/{id}/finalize`** — runs pipeline on snapshot (409 if in_progress), persists ATTR Store + pipeline_runs + surfaces `replay_fingerprint`.
- **50-case GVD regression firewall** — pytest with strict-xfail baseline (12 pass, 38 xfailed awaiting Sprint 4/5 engines). Any drift in either direction → visible CI signal. **`34 passed, 38 xfailed`**.
- End-to-end verified twice: re-finalize on same snapshot returns byte-identical replay_fingerprint with derivation_seq incremented.
- Acceptance doc: `/app/memory/ffq_v3_sprint3_acceptance.md`

### Feb 2026 — Landing video-feedback visual refresh (iter 7)
Applied the user's 10-point Landing.jsx feedback from `Financial Fitness Quotient App.mp4`, verified on 1440x900 desktop + 390x844 mobile (frontend testing agent 100% pass):
- **Hero backdrop** — replaced corporate/AI-looking blobs with a CSS-only luxury navy + gold flowing SVG-curves backdrop (4 bezier paths with gradient strokes, viewBox 1440x900). Subtle radial gold/navy tints on the cream canvas. No image asset.
- **Sample score card readability** — restored visible cream panel (`bg-[#F9F8F6]/95` + xl shadow + gold border) — 73/100 + 4 pillars (Habits 88, Preparedness 75, Investing 84, Mindset 79) all crisp.
- **Our Framework icons** — gold lucide icons on navy badges with gold border/inset shadow (was white-on-navy). Premium luxury feel.
- **Methodology section** — heading→paragraph gap widened (mt-6→mt-8) + right-side pillar cards keep tight grid with leading-[1.85] on the body copy.
- **Trust list ("What we don't do")** — gap between h2 and paragraph tightened (mt-5→mt-3, measured 12px in test). 4 trust cards now use `items-stretch + h-full + flex` for equal heights and perfect bottom-alignment per row (testing reported 0.0px diff).
- **Final CTA spacing** — reduced top/bottom padding (py-24/32 → py-20/24) + mt-10→mt-8 for the button. Less excessive whitespace.
- **Footer** — restructured with max-w-7xl + bordered AMFI disclaimer row. Disclaimer copy ("MishMash Finserve · An AMFI Registered Mutual Fund Distributor. Mutual fund investments are subject to market risks...") rendered in 11px tracking-wide muted text as a true disclaimer, not prominent (per the AMFI brand reference image).
- **Mobile responsiveness** — verified: no horizontal overflow at 390px, hero stacks (sample-score above text), categories 1-col, pillar-weights 1-col, all 4 trust cards visible.

### Feb 2026 — "No-paid-deps" feature pass (iter 6)
Built every brainstorm-list item that doesn't require new paid third-party services:
- **Cost-of-Status-Quo Calculator** on Results — projected lakhs of wealth lost over 10–25y horizon (age-bracket-aware) if user doesn't act on their top gaps. Pure SIP FV math at 12% CAGR. Loss-aversion conversion lever.
- **Advisor Brief PDF** — 1-page jsPDF download labelled "Bring this to your advisor". Lean summary: client + score + level + 4 pillars + top 3 gaps + cost-of-status-quo + strength/blocker. Designed as a hand-off artefact.
- **Public Archetype pages** — new `/archetype/:slug` route (visionary, steady_builder, cautious_saver, bold_investor, aspirant, drifter). SEO-friendly with hero, live aggregate stats (population %, avg score, count), famous traits, common habits, growth edge, CTA. Compounding organic-search asset.
- **Archetype Twin Match card** on Results — anonymised closest peer by Euclidean distance on the 4-pillar score vector. Lazy-loaded after main result. Privacy-stripped output: age + profession + score + archetype + similarity %.
- **Personality-driven UI theming** — subtle archetype-specific background tint on Results page root (`data-archetype` attribute + CSS gradient). Calm, never loud.
- **Foundation Trust on Landing** (Cluster 🅰 finally landed):
  - "Built on proven financial principles" methodology section with 4 pillar weight cards (each 25%)
  - "What we don't do" trust list (4 promises: no bank login, no data sale, no commissions, DPDP deletion)
  - **Founder Note from Sharath Mascarenhas** (Cluster 🅲 partial) — personal "why I built this"
- New endpoints: `GET /api/v1/archetypes`, `GET /api/v1/archetypes/{id}`, `GET /api/v1/results/{id}/twin`
- New client event: `advisor_brief_downloaded` (whitelisted)
- Fix: derive_cost_of_status_quo age-bracket horizon mapping (was using broken startswith()) → now explicit set membership with en-dash + ASCII hyphen normalisation

### Feb 2026 — Conversion polish pass (Landing hook + CTA microcopy + live social proof)
Light copy / 1 new endpoint. Sits on existing data — no schema changes.
- **Hero hook** (option C, on-brand declarative): "Your income doesn't determine your financial fitness. Your habits do." Caveat-script accent on the word *fitness*.
- **Rotating curiosity strip** above the body copy — "Did you know · High earners often score lower than expected" (rotates through 6 lines every 4.5s with fade-in motion).
- **Live social-proof strip** — "77+ dossiers generated · 68/100 avg · +73 this week". Pulled from new `GET /api/v1/stats/public` endpoint (total_assessments + average_score + this_week_count).
- **CTA microcopy upgrade** — `Start the free test` → **Reveal My Score** (hero + final CTA); `Begin the test` → **Reveal My Score** (Quiz name step); `Get my score` → **Generate My Financial Dossier** (profile submit); `Get your score` (share section) → **Analyze My Financial Fitness**.
- **Stakes / loss-aversion thread** — body copy reframed: "audit of how your money *actually behaves*", "Small blind spots compound silently — knowing yours is the cheapest fix you'll make this year."
- **Profile step reframe** — "Where should we send your scorecard?" → "Where should we send your dossier?" with body explaining the dossier contents.

### Feb 2026 — Viral hooks pass (4 high-virality identity surfaces + 4th Wrapped slide)
All five additions sit on top of existing scoring data — no new inputs from users:
- **Rarity badge** on the score card — `Pioneer` (with disclaimer) when <50 leads; `~X% share your profile` (archetype + age-bracket combo) when ≥50.
- **Wealth Superpower** card (gold) — branded label per highest-scoring pillar ≥60: Cashflow Conductor · Compounding Engine · Long-Term Compounder · Debt Sniper · Resilience Architect · Steady Hand · Future Cartographer. Null if no pillar ≥60 (we don't fabricate strengths).
- **Hidden Wealth Blocker** card (navy) — re-frames the #1 `gap`-severity Specific Observation as "What's secretly slowing your wealth".
- **Behavioural Contradictions** card — detects up to 2 cross-pillar mismatches (e.g. "You spend with discipline daily — but invest cautiously long-term"). 8 detection rules. Sticky because each captures a strength + gap in one observation.
- **Wrapped 4th slide** — "Insight Trifecta" bundling Superpower + Hidden Blocker + Contradiction. Wrapped download badge updated to "4 slides".
- **Referral tier scaffold** (no UI) — `referral_tier` field on results. free → bronze (2+) → silver (5+) → gold (10+). Uses unbounded `count_documents` for accurate gold detection. Foundation for future entitlements/unlocks.
- **Backfill block** in GET /results enriches legacy leads with the 3 new derivation fields on-the-fly so existing leads benefit without DB writes.

### Feb 2026 — Retention foundation (Phase 1: identity + visible MVP)
Architecture for the "assessment → journey" shift. Light surface area today, but unlocks #1, #2, #5, #6, #7, #11, #15, #18, #19 from the retention roadmap with no schema migration later.
- **`users` collection** — one row per email. Quiz submission auto-upserts (skipped for admin rows to protect role/password_hash). All assessments by the same email now share a `user_id`. Stamps current_score, current_archetype, current_level, assessment_count.
- **Financial Level (6, calm/zen)** — Awareness · Foundation · Momentum · Discipline · Mastery · Sovereignty. Mapped to score bands 0-19 / 20-39 / 40-59 / 60-74 / 75-89 / 90-100. Returned on every result with `progress_to_next` and `next_threshold`.
- **Next Best Action** — single highest-leverage move on every result, derived from top_improvements. Prominent navy card with Compass icon + focus area + scenario lift pill.
- **Score Delta** — top-level field on GET /results, populated only when the user has a prior assessment ≥7 days old. Shows delta + direction + previous→current + "N days ago" with up/down/flat arrows.
- **Re-assess in 30 days reminder** — dashed-gold card near the bottom of Results, sets the journey expectation.
- **5 future-feature collections scaffolded (indexes + Pydantic models, no endpoints yet)**: `goals`, `streaks`, `check_ins`, `actions`, `notifications`. Drops in for streaks, monthly check-ins, weekly pulse, challenges, AI coach nudges, Wrapped, etc.

### Feb 2026 — Trust pass (Cluster 🅱: specific intelligence)
On Results, makes the score feel rigorous & analytical rather than generic:
- **Specific Observations** — up to 6 number-driven, answer-grounded statements (e.g. "EMIs at ~30% of income is the borderline. A single rate hike pushes it into the danger zone…"), sorted gaps → watches → strengths. Severity is rendered via colour band + `data-severity` attribute.
- **Confidence indicator** — pill on score card ("Confidence · High"). Composite of completion %, answer-letter variety, and behavioural-spread variance.
- **Pillar peer benchmarks** — under each of the 7 fitness rings: "Top X% · age 30-44" (aggregated against same-age-bracket peers; only shown when ≥3 peers).
- **Scenario impact** — on each Top-3 Improvement: "Fix this → overall +N pts (current → new)". Computed by recomputing the score with the question set to its max option.
- **Methodology card** — collapsed `<details>` on Results: pillar weights (4 × 25%), one-paragraph plain-language summary, plus the confidence breakdown.
- Backend: new functions `derive_specific_observations`, `derive_confidence`, `derive_scenario_impacts`, `_overall_with_override`; GET `/results/{id}` adds `pillar_benchmarks[]`.

### Feb 2026 — Monetization-ready architecture scaffolding (no UI changes)
- **Append-only `events` collection** with stable taxonomy (`backend/events.py`):
  - Server-fired: `quiz_submitted`, `result_viewed`, `referral_signup`, `couple_started`, `couple_completed`, `admin_export`
  - Client-fired (whitelisted via `POST /api/v1/events`): `quiz_started`, `section_completed`, `reveal_completed`, `share_clicked`, `wrapped_downloaded`, `card_downloaded`, `story_downloaded`, `pdf_downloaded`, `referral_copied`
  - Fire-and-forget writes, indexed on `(event_type, created_at)` + `(result_id|lead_id, created_at)`
  - Foundation for: AI Coach memory, retention/funnel analytics, B2B aggregate dashboards, Score-API behavioural signals, A/B testing
- **`/api/v1` namespace** — transparent path-rewrite alias for all `/api/*` routes. Frontend client is on `/api/v1` from this commit. Lets us evolve a public/B2B Score-API surface later without forking handlers.
- **Frontend `logEvent()` helper** in `src/lib/api.js` with auto session_id (`sessionStorage.ffq_sid`). Never throws.

### Feb 2026 — Dopamine UX pass
- **Quiz milestone transitions**: between each section a "Milestone unlocked" screen plays for 1.7s with the section's "milestone" label (e.g. "Spending Behaviour Mapped", "Resilience Layer Calibrated", "Wealth Velocity Measured", "Money Psychology Decoded").
- **Results reveal sequence** (3 stages, ~7.5s total, then auto-transitions to full results):
  - Step 01 — "Analysing your financial behaviour…" with spinner
  - Step 02 — "We found N patterns affecting your future wealth."
  - Step 03 · Your dossier — counting score (ease-out cubic, 1.6s) + verdict + archetype reveal
  - Skips on reload via `sessionStorage.ffq_revealed_{resultId}`
- **Wrapped 3-slide downloads** (`download-wrapped-button`) — Spotify-Wrapped style: navy SCORE slide → gold PERSONALITY slide → navy ACTIONS slide. Each is 1080×1920 PNG (captured at 540×960 @ scale=2).
- **Premium "Dossier" WhatsApp copy** — share text reframed as an intelligence dossier ("🗂  My Financial Fitness Dossier just dropped. Score: *X/100*…") instead of a casual brag.

### Brand
- Renamed FynFit → "The Financial Fitness Quotient"
- Wealthfront-tone hero copy, signed "A Sharath Mascarenhas initiative"

### Quiz
- 32 questions (4 sections × 8) sourced from user's Google Sheet
- **Options randomly shuffled** per session (prevents pattern-gaming / lazy clicking)
- **Per-question AI Coach explainer** (32 pre-authored static notes shown above options, dismissible)
- 4 section intro screens
- **Partial-reveal teaser** after Q32 — shows blurred score + lock, prompts profile/email to unlock
- Profile form: email, phone, age bracket, profession, family status, multi-select challenges, webinar opt-in
- **DPDP + GDPR consent** checkboxes (required privacy consent + optional marketing)
- Accepts `?ref=CODE` (referral) and `?couple=ID` (couple invite) params

### Results
- Score card (score + verdict + archetype + "Top X%")
- Archetype (1 of 6), Risk profile, **Finance Age** card (chrono vs finance age with verdict)
- **Couple compatibility CTA** — generates invite link to share with partner
- Radar chart + radial gauges + Top 3 improvements with prescriptive actions
- Downloads: square card PNG, 9:16 Story PNG (Instagram), multi-page PDF report
- Share: WhatsApp, X, LinkedIn, Facebook, Instagram (Story download), Copy link

### Couple Compatibility
- `POST /api/couples/start/:result_id` → couple_id
- Partner takes quiz with `?couple=ID`
- `GET /api/couples/:id` returns side-by-side scores + compatibility analysis + archetype pair
- `/couples/:id` page: waiting state (invite link + WhatsApp share) → comparison view (compatibility score + section-by-section gaps + joint verdict)

### Privacy / Compliance
- `/privacy` page (DPDP 2023 + GDPR plain-language)
- Sticky **cookie banner** (Accept / Essentials only)
- `/api/privacy/delete-request` — self-serve data erasure

### Admin
- `/admin/login`, `/admin/leads` (with search + 4 stat cards), `/admin/analytics`
- Analytics dashboard: leads over time line chart, score distribution bar, archetype pie, age + profession lists
- **CSV export** at `/api/admin/leads.csv`
- All admin endpoints behind JWT cookie auth

### Public
- `/leaderboard` — Top 20 fittest + Top inviters (anonymised first-name + last-initial)
- Footer Privacy + Leaderboard links

### Backend endpoints
- `GET /api/quiz/questions` (returns shuffled options + explainers + sections + profile options)
- `POST /api/leads` (requires `consent_privacy=true`)
- `GET /api/results/:id` (with percentile, friends, referral_code)
- `GET /api/leaderboard`
- `POST /api/couples/start/:result_id`, `GET /api/couples/:id`
- `POST /api/privacy/delete-request`
- `GET /api/admin/leads`, `/admin/stats`, `/admin/analytics`, `/admin/leads.csv`
- `POST /api/auth/login`, `/logout`, `/me`

## Config / Credentials
- Admin: admin@fynfit.com / FynFit@2025 (override via ADMIN_EMAIL / ADMIN_PASSWORD env)
- Resend: env vars RESEND_API_KEY, SENDER_EMAIL, LEAD_NOTIFICATION_EMAIL (empty by default → emails skipped without error)
- MongoDB collections: leads, users, couples

## Deferred to backlog (call out)
- **AI Coach as chatbot** (current implementation: pre-authored static text per question — sufficient for explanations as user requested)
- **Admin: edit questions / change scoring weights in UI** — requires moving Qs from code → DB, significant work (P1 next)
- **Webhook / HMAC handoff** to secondary personal-finance app (P1, awaiting user kick-off)
- **Resend API key** still empty in `.env` — emails silently skipped. Add a real key to enable lead notifications.
- **Refactor**: extract `WrappedSlide1/2/3` and `RevealSequence` from `Results.jsx` (now 1080+ lines) into `/components` for maintainability
- **Multilingual (i18n)** — Hindi / regional Indian languages
- **Weekly drip email sequence** — Resend wiring exists; templates + scheduler TBD
- **UTM / paid-ads attribution** dashboard
- **Scale infra tuning** (Mongo connection pool, indexes already added for leads/couples)

---

## V3 RE-PLATFORM — Status (governed; live alongside V1)

V3 is being built under `/app/backend/v3/` and `/api/v3/*`. V1 is untouched.

### Sprint status
- ✅ Sprints 1–4: ATTR Store, Snapshot Scoring Pipeline, Contradictions (partial), Opportunity Engine, Reflection Gaps, Lead Signals, /finalize, 50-case GVD regression harness
- 🔒 Sprint 5: Scaffolding in place; all engines fail-closed stubs awaiting certified artifacts (FROZEN STATE)
- 🟢 Sprint 5 prep PR (2026-06-16): Hash infrastructure + persistence schema for content-addressable integrity (Backward Compatible)

### Governance framework
Locked at `/app/memory/ffq_v3_engine_activation_workflow.md` (8 sections, permanently frozen subject only to constitutional override):
1. Standing instruction — governance precedes implementation
2. Compatibility Principle (Backward/Forward/Breaking + transitivity)
3. Reference-template doctrine (normative, not prescriptive)
4. 7-step atomic activation loop
5. Hard rules (5 integrity axes, write-once, content-addressable, versioning, cascades, GVD discipline)
6. Per-artifact activation requirements
7. Activation ordering: Age Confidence → Readiness → FLN → Identity → Archetype → Contradiction Conditions
8. Governance Minimalism Principle (with constitutional-override-gated Self-limiting clause)

### Hash infrastructure (2026-06-16)
- `backend/v3/services/canonical_hash.py` — canonicalization recipe + SHA-256
- `backend/v3/services/runtime_hash.py` — versioned composition (v1.0.0); per-row dispatch
- `/finalize` now persists: `canonical_outputs`, `canonical_outputs_hash`, `runtime_hash`, `runtime_hash_version`
- Legacy fields preserved unchanged: `assessment_runtime_hash`, `replay_fingerprint`
- Verified deterministic across re-finalize; tamper detection working

### Test baseline
- 114 passed / 38 strict xfailed (was 72/38 pre-hash-infra PR)
- 38 xfails are Sprint 5 GVD cases awaiting certified artifacts

### Blockers
- 🔴 P0: Certified `financial_age_confidence_rule_v1.json` from Architectural Council

### P1 scaffolds (2026-06-16)
- ✅ `GET /api/v3/assessments/{id}/replay` + `.../replay/{seq}` — Sprint 7 replay endpoint with fail-closed `canonical_outputs_hash` verification (HTTP 500 `canonical_outputs_integrity_violation` on tamper; 409 `pre_hash_infrastructure_row` on legacy rows; 500 `runtime_hash_version_unsupported` on unknown version)
- ✅ `GET /api/v3/admin/integrity-audit` — sweeps `v3_pipeline_runs`, classifies every row (verified / pre-hash / violation / unsupported version); read-only, no auto-repair
- ✅ `GET /api/v3/assessments/{id}/share-card` — identity-first share-card payload with 9 layout slots; fail-closed (None + pending_reason) on stub canonical outputs; `SHARE_CARD_LAYOUT_VERSION=1.0.0`
- ✅ `GET /api/v3/assessments/{id}/narrative` — AINC narrative engine stub; 7-block taxonomy locked; all blocks fail-closed (`prose=None`, `pending_reason=pending_artifact:narrative_spec`); `AINC_ENGINE_VERSION=0.0.0-stub`
- Test baseline: **152 passed / 38 strict xfailed**
- All consumers verify `canonical_outputs_hash` via shared `services/integrity_verifier.py` before reading

### P1 Frontend + Docs (2026-06-16)
- ✅ `/app/docs/V3_DEVELOPER_GUIDE.md` — V3 stack onboarding (3-layer architecture, 5 integrity axes, 7-step activation loop, repo layout, common pitfalls)
- ✅ `frontend/src/v3/lib/v3api.js` — extended with `fetchReplay()`, `fetchShareCard()`, `fetchNarrative()`
- ✅ `frontend/src/v3/pages/V3ResultsScaffold.jsx` — new route `/v3/results/:assessmentId`
  - Consumes `/share-card` + `/narrative` in parallel
  - Identity-first 9-slot layout with hero treatment
  - Fail-closed UI states (no client-side prose substitution)
    - `pending_artifact:*` → "Composing soon"
    - `dependency_unmet:*` → "Awaiting upstream"
    - `not_yet_persisted` → "Pending"
  - Integrity footer surfaces `canonical_outputs_hash` (truncated) + `runtime_hash_version` + `ainc_engine_version` as trust signals
  - Dedicated error UI for: `pre_hash_infrastructure_row` (409), `canonical_outputs_integrity_violation` (500), `runtime_hash_version_unsupported` (500), `no_pipeline_run_for_assessment` (404)
- Live verified: 9 slots rendered, 6 pending states correctly labeled, integrity footer displays SHA + recipe version
- Backend baseline preserved: **152 passed / 38 strict xfailed**

### P1 Observability (2026-06-16)
- ✅ `backend/v3/services/observability.py` — diagnostic-only, fail-open instrumentation
  - In-process counters + histograms (p50/p95/p99/max)
  - `time_block()` context manager for stage timing
  - `emit_event()` for structured logs
  - Histogram cap (2048 samples FIFO eviction) keeps memory bounded
- ✅ Wired into route layer ONLY (compute layer purity preserved by structural anti-drift test)
- ✅ Instrumented endpoints: `/finalize` (pipeline_ms + hash_ms + served), `/replay`, `/replay/{seq}`, `/share-card`, `/narrative`, `/admin/integrity-audit`
- ✅ NEW: `GET /api/v3/admin/observability` — read-only counter + histogram snapshot
- Live verified: counters increment per request, histograms populate with elapsed timings, fail-open behaviour holds under simulated lock failure
- Backend baseline: **167 passed / 38 strict xfailed** (15 new observability tests + 1 anti-drift purity test)

### Governance invariants enforced by observability layer
- Compute layer (`scoring_pipeline`, `sprint5_engines`, etc.) does NOT import observability — enforced by structural pytest invariant
- All telemetry primitives fail-open (catch all internal exceptions)
- Business exceptions propagate transparently through `time_block`
- Counters/histograms NEVER feed back into canonical_outputs
