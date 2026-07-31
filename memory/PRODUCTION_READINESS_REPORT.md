# FFQ V3 — Production Readiness Report

**Date:** 2026-06-16 (updated post iteration_9 QA)
**Scope:** V3 route tree (`/v3/*`). V1 (`/`, `/quiz`, `/results/*`, admin, couples, leaderboard) is out of scope.
**Backend baseline:** **204 passed / 38 strict xfailed** — held across all QA iterations.
**Frontend QA:** iteration_8 (full E2E) → iteration_9 (mobile-fix retest) — both **PASS**.
**Governance state:** FROZEN STATE preserved for all stub engines. No governance drafts opened during production polish.

---

## 1. Working Features ✅

### Full end-to-end flow (verified iteration_8)
| Step | Route | Status |
|---|---|---|
| Landing | `/v3` | ✅ Renders, CTA `v3-cta-start` navigates to `/v3/assess` |
| Session start | `/v3/assess` | ✅ Creates assessment, redirects to questionnaire |
| Questionnaire | `/v3/assess/q` | ✅ Renders 24 Qs one-at-a-time; pillar label + explanation + 7 options + progress bar + back nav |
| Completion | `/v3/done` | ✅ Bridges to results |
| Results | `/v3/results/:assessmentId` | ✅ Share-card, banner, narrative, integrity footer, PDF download |

### Deterministic narrative engine
- **AINC engine v0.1.0-scaffold** — pure deterministic renderer over persisted `canonical_outputs`.
- **4 active blocks** render deterministic prose today:
  - `overall_score` (Sprint 3 `overall_ffq`)
  - `financial_age` (Sprint 3 `financial_age`)
  - `pillar_strengths` (Sprint 3 `pillar_scores`)
  - `behavioural_readiness` (Sprint 5 — activated 2026-06-16, GVD 50/50 paydown)

### Governance-truthful pending diagnostics
- **4 pending blocks** show exact `pending_artifact:*.json` reasons — never invented, never hidden:
  - `opening_identity` → `fln_identity_mapping_v1.json`
  - `age_confidence` → `financial_age_confidence_rule_v1.json`
  - `primary_fln` → `reflection_gap_fln_mapping_v1.json`
  - `growth_edges` → `reflection_gap_fln_mapping_v1.json`

### Production UX
| Feature | Status |
|---|---|
| First-run onboarding banner (`v3-onboarding-banner`) | ✅ Shown when any block pending; states live/pending counts truthfully |
| Downloadable PDF snapshot (`v3-snapshot-download-btn`) | ✅ 6.2 KB PDF; only rendered blocks + Composing-Soon footer; never invents prose |
| Cookie banner | ✅ Global, Accept / Essentials-only |
| Fail-closed 404 for bad assessment IDs | ✅ `v3-results-error` with `code=no_pipeline_run_for_assessment` |
| Mobile responsive (375x812) | ✅ No horizontal overflow (iteration_9 fix) |
| A11y aria-labels on pending reasons | ✅ Screen-reader translates `pending_artifact:*` to human sentence |
| Zero console errors across all V3 routes | ✅ Verified iteration_8 |

### Backend integrity plumbing
- `POST /api/v3/assessments/:id/finalize` — persists `canonical_outputs`, `canonical_outputs_hash`, `runtime_hash`.
- `GET /api/v3/assessments/:id/narrative` — deterministic AINC render.
- `GET /api/v3/replay/:id` — hash-verified replay, fail-closed on tamper.
- `GET /api/v3/admin/integrity-audit` — integrity report.
- `GET /api/v3/admin/observability` — observability metrics.
- All routes tested; 204 passed / 38 xfailed baseline holds.

---

## 2. Stubbed Features ⏳

These have deterministic fail-closed stubs; the UI truthfully shows their pending state.

| Engine | Route/block impact | Blocker |
|---|---|---|
| `financial_identity` | `opening_identity` narrative block | Consumes primary_fln → chained |
| `primary_fln` | `primary_fln` + `growth_edges` narrative blocks | G07 92-rule translation + G05 crosswalk |
| `archetype` | (referenced in `opening_identity`) | G07 archetype translation + G08 GVD extension |
| `financial_age_confidence` | `age_confidence` narrative block | Follow-up catalogue + GVD extension + threshold table |
| `contradictions` (expansion) | 6 of 98 rules active (Cross-Question only) | G07 92-rule translation |
| `narrative_spec_v1` full prose authorship | 8 of 10 K2 artefacts pending | G16 AC-authored prose per artefact |

---

## 3. Known Blockers 🚧

### Real (not fixable in this PR)
- **G07 92-rule structural translation** (contradiction_conditions_v1) — required prerequisite for `primary_fln`, `financial_identity`, `growth_edges`, richer contradiction firings.
- **G05 taxonomy crosswalk** — cannot be authored purely structurally until G07 lands (empirical firings needed).
- **GVD scale mismatch** — the 6 Cross-Question contradiction rules require `Q_score ≥ 6` but GVD responses top out at 5. Even after G07, a GVD-scale audit is required for empirical certification.
- **Confidence discriminator axis** — `valid_pillar_ratio` is uniform across all 50 GVD CVCs; requires **Model A (follow-up enrichment)** artefacts + GVD extension.

### Resolved during production polish
- ✅ Mobile horizontal overflow on `/v3/results` (iteration_9 fix; overflow-x-auto on JSON slots + `overflow-hidden` on Slot cards + `min-w-0 break-all` on pending-reason spans).
- ✅ Missing aria-labels on pending reasons (added).

### Environmental
- Preview environment; not a hardened production deployment.

---

## 4. Remaining Sprint 5 Engines

| Order | Engine | Technical readiness | Governance readiness |
|---|---|---|---|
| 1 | ~~`readiness_composite_rule_v1`~~ | ✅ ACTIVATED 2026-06-16 | Complete |
| 2 | `reflection_gap_fln_mapping_v1` | Draft + spot audit staged | 🚧 Blocked on G07 + G05 |
| 3 | `fln_identity_mapping_v1` | Draft + spot audit staged | 🚧 Blocked on FLN chain |
| 4 | `archetype_conditions_v1` | Draft + spot audit staged | 🚧 Blocked on G07 archetype + G08 GVD extension |
| 5 | `financial_age_confidence_rule_v1` | Spec + Model A axis locked | 🚧 Blocked on follow-up catalogue + GVD extension + threshold table |
| 6 | `contradiction_conditions_v1` (92-rule expansion) | Draft staged | 🚧 Blocked on G07 batch translation + Q-band grammar boot-invariants |
| 7 | Full `narrative_spec_v1` prose authorship | Structural approved | 🚧 Blocked on AC per-artifact prose |

**None of the remaining engines is a bug** — every one is governance-blocked per AC ruling. The system's fail-closed stubs are the correct behaviour.

---

## 5. Technical Debt 📋

Minor items — none are release blockers.

| Item | Impact | Recommendation |
|---|---|---|
| Share-card slots render raw JSON for object outputs (e.g. `financial_age.components`) | Cosmetic — governance-mandated diagnostic surface | Consider a `Raw canonical output` eyebrow once narrative spec authorship covers these outputs |
| PDF layout is single-column plain text | Adequate for scaffold; not brand-differentiated | Post-Sprint-5 upgrade to jsPDF+html2canvas visual snapshot |
| No V3 rate-limit / abuse hardening on public routes | Preview environment; matters at deploy time | Add rate limits before public launch |
| No client-side analytics on V3 (V1 has GA) | Deferred until V3 goes public | Wire analytics once Sprint 5 is closer to complete |
| Frontend has no automated E2E test framework (playwright/cypress) in-repo | QA runs via testing_agent | Consider adding a small Playwright suite for CI when the surface stabilises |
| `frontend/yarn.lock` is untracked | Cosmetic; auto-generated | `git add` before release commit |
| 38 strict xfails in backend test suite | Governance-locked; will pay down as engines activate | Do NOT flip these until their engine's activation PR |

---

## 6. Recommended Release Candidate Scope 🚀

The V3 tree is **RC-ready as a governed-scaffold release** with the following framing:

### RC-1 scope (ship this)
1. **All V3 routes live and stable** — landing → questionnaire → results → PDF download.
2. **Deterministic AINC scaffold** rendering 4 active blocks + 4 truthful pending diagnostics.
3. **Behavioural Readiness engine** — first Sprint 5 activation, GVD-validated 50/50.
4. **Onboarding banner** setting user expectations honestly ("4/8 sections ready; more will fill in as engines certify").
5. **PDF snapshot** — deterministic, no invented prose.
6. **Mobile responsive** (iteration_9 verified).
7. **Backend integrity plumbing** — hash-verified replay, integrity audit, observability endpoints active.

### RC-1 messaging
- Position this release as a **transparent, deterministic reflection engine** — the appearance of pending blocks IS the product differentiator (users can trust every line was produced by a certified engine).
- Onboarding banner already carries the correct message.

### NOT in RC-1
- The 5 remaining Sprint 5 engines (governance-blocked).
- Copy-link share and Score-History Timeline (deferred until engine coverage is richer).
- Advisor Handoff Mode.
- V1 deprecation (V3 runs alongside V1 for now).

### RC-2 goals (post-launch)
- Author G07 Batch 2 (16 archetype conditions) or begin follow-up catalogue for Confidence — whichever the AC prioritises.
- Extend GVD with follow-up snapshots (unblocks Confidence Model A validation).
- Author the Q-band threshold table `q_band_thresholds_v1.json` (unblocks archetype + contradiction Q-Level translation).

---

## 7. QA Sign-Off Summary

| Iteration | Scope | Result |
|---|---|---|
| iteration_8 | Full E2E QA (V3 landing, assessment, results, PDF, mobile, a11y, bad-ID, baseline) | PASS with 1 MEDIUM mobile-overflow blocker |
| iteration_9 | Mobile-overflow retest + a11y + regression | PASS · 100/100 · retest_needed=false |

**Backend:** 204 / 204 passed + 38 governance-locked xfails held. Zero regressions across the production-polish pass.
**Frontend:** 100% functional checks passing after iteration_9.
**Overall verdict:** **READY FOR RC-1** with the framing above.

---

## 8. Files Touched During Production Polish

- `frontend/src/v3/pages/V3ResultsScaffold.jsx` — mobile overflow fix, aria-label additions, onboarding banner, PDF download button, narrative refactor
- `frontend/src/v3/lib/v3api.js` — updated `fetchNarrative` docstring for v0.1.0-scaffold
- No backend files touched during production polish (readiness engine already active)
- No governance files touched (per user directive)

FROZEN STATE preserved throughout.
