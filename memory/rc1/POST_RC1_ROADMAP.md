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

- **Copy Link Share** — private link per assessment for revisits/forwarding.
- **Score History Timeline** — user's finalised reflections over time.
- **Advisor Handoff Mode** — advisor-oriented rendering of the same deterministic content.
- **Snapshot Reminder** — prompt returning users when a fresher snapshot is available.
- **CRM integration** — advisory practice lead capture and routing.
- **CVS Runner** — Certified Verification Sweep infrastructure.
- **Runtime Trace Console** — per-run trace UI.

## Governance invariants across all future RCs

1. Every engine activation runs the 8-step atomic loop in `memory/ffq_v3_engine_activation_workflow.md`.
2. Every activation ships with a 9-test certification suite (determinism, output-bucket coverage, non-interference, historical immutability, tamper detection, forward-compat regression, compat-class agreement, rollback rehearsal, GVD paydown).
3. Compatibility class is declared per-engine and enforced by the manifest + boot invariants.
4. No prose is authored client-side. Ever.
5. Pending diagnostics are truth-first UX, not bugs.
6. FROZEN STATE preserved for every not-yet-activated engine.
7. RC-1 remains the immutable baseline; branches spawn from it; hotfixes ship as RC-1.x with the same discipline.
