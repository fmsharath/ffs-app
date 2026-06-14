# FFQ-DESIGN-V3 — Master Review

**Status:** Ready for Sprint 1 execution.
**Date:** 2026-02
**Mode:** Constitution v2 Build First Principle ACTIVE.

---

## 0. What FFQ-DESIGN-V3 is

A deterministic, configuration-driven behavioural intelligence platform. The build:
- Treats Excel/JSON config files as **executable truth** (Rules Engine, FFQ Master, CAD, DIMM, GVD).
- Routes raw responses through 5 deterministic engines before any AI is touched.
- Restricts AI to *verbalization only* — AI never derives facts, only renders pre-computed truth.
- Demands replay determinism: same responses + same config versions = byte-identical behavioural outputs.
- Treats every behavioural truth output as immutable + versioned for auditability.

---

## 1. The 7 sprints in one page

| # | Sprint | Scope | Status |
|---|---|---|---|
| 1 | Foundation | Project structure, 8 DB collections scaffolded, landing, assessment shell, placeholder questions, session + trace IDs, version ledger placeholder | ⏳ Ready to build |
| 2 | Question Engine | Load FFQ Master config, render questions one-at-a-time, response persistence, N/A handling, dynamic routing, save/resume, 11 new trace events | ⏳ |
| 3 | Canonical Attribute Store + Rules Engine | ATTR Store w/ primary + secondary mappings, score normalization (1–7), weighting, pillar validity, pillar + overall aggregation, replay metadata, GVD harness shell | ⏳ |
| 4 | Derived Intelligence | DI → BCON → RG (max 3) → Primary FLN → Identity → Age. Confidence bands. 15 new trace events. GVD extension | ⏳ |
| 5 | Final Deterministic Layer + CRP | Readiness, Opportunity Stack (3), Lead Signals, CTA, Canonical Render Payload (14-field immutable JSON) | ⏳ |
| 6 | AINC + Results + Share + Lead Capture | AI renders 10 narrative artefacts from CRP only. 9-section Results page. Identity-first share card. Post-value lead capture | ⏳ |
| 7 | Operational + Governance | Trace Console, Replay Engine, Version Ledger, Admin Portal, CRM, GVD Runner, CVS Runner, Feature Flags, Metrics, Security separation | ⏳ |

---

## 2. The 5-layer architecture

```
┌──────────────────── GOVERNANCE LAYER ─────────────────────┐
│  Constitution v2 · DAS · DAS v1.1 · DFMRS v2 · TIS        │
└────────────────────────────────────────────────────────────┘
                            ↓ inherits
┌─────────────────────── TRUTH LAYER ───────────────────────┐
│  FFQ Master v3.0 (24Q × 7-point × 6 pillars)              │
│  CAD v1 (47 canonical ATTR_* IDs)                         │
│  CTT v1.0 (frozen principles; full content PENDING)       │
└────────────────────────────────────────────────────────────┘
                            ↓ executed by
┌────────────────────── COMPUTE LAYER ──────────────────────┐
│  Rules Engine v3.0:                                       │
│    • 24 questions w/ ATTR mappings                        │
│    • 6 pillars w/ min-valid-response gates                │
│    • 90 behavioural attributes                            │
│    • 128 behaviour labels                                 │
│    • 92 contradiction rules                               │
│    • 44 opportunity rules                                 │
│    • 5 readiness dimensions                               │
│    • 6 financial age components                           │
│    • 107 lead signals                                     │
│    • 8 archetypes                                         │
│    • 3 module triggers                                    │
│    • 8 report assembly rules                              │
└────────────────────────────────────────────────────────────┘
                            ↓ resolved by
┌────────────── DERIVED INTELLIGENCE LAYER ─────────────────┐
│  DIMM v1.0 — 10 mapping matrices:                         │
│    ATTR → DI → BCON → RG → Primary FLN                    │
│    Primary FLN → {Identity, Age, Readiness, Opportunity,  │
│                   Lead Signal} → CTA                      │
│                                                            │
│  10 FLNs · 4 readiness categories · 3-tier opportunity    │
│  Confidence bands (H/M/L) from Stability Matrix           │
└────────────────────────────────────────────────────────────┘
                            ↓ assembles → CRP (immutable)
┌──────────────────── NARRATIVE LAYER ──────────────────────┐
│  AINC v2.0 — receives CRP only                            │
│  Generates 10 narrative artefacts                         │
│  Never modifies deterministic truth                       │
└────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────── UX / OPERATIONAL ──────────────────────┐
│  UXRB v1.1 — component-first, 9-section Results page      │
│  Sprint 7: Trace Console · Replay · Admin · CRM · GVD/CVS │
│           runners · Version Ledger · Cert Dashboard       │
└────────────────────────────────────────────────────────────┘
```

---

## 3. The 9 runtime collections (DAS-locked)

| Collection | Purpose | Mutability |
|---|---|---|
| `AssessmentSession` | User-level state during active session | Mutable |
| `AssessmentResult` | Final outputs for completed assessment | **Immutable** |
| `User` | Contact info, consent, source — PII layer | Mutable (contact only) |
| `QuestionResponse` | Per-question response with N/A flag, version metadata | **Append-only** (per B3) |
| `DerivedScore` | Normalized question + pillar + overall scores | **Immutable** |
| `DerivedInsight` | DI, BCON, RG, Identity, Age, Readiness, Opportunities, CTA | **Immutable** |
| `ReportSnapshot` | Final report payload + AINC narrative + PDF URL | **Immutable** |
| `ConfigVersion` | Per-assessment Version Ledger (10 versions + build_hash) | **Immutable** |
| `CRMLeadSignal` | Internal lead signals, severity, rationale — separate from User PII | **Immutable** |
| `WaitlistEntry` | PFA priority waitlist | Mutable |

V3 namespace prefix: `v3_` (e.g. `v3_assessment_session`, `v3_question_response`).

---

## 4. The 6 config JSONs (DAS-locked)

Loaded on backend boot from `/app/backend/v3/config/`:

| File | Source | Validates |
|---|---|---|
| `config_manifest.json` | Master | All config file names, versions, checksums, compatibility rules |
| `ffq_master.json` | FFQ Master v3.0 xlsx | 24 questions, ladders, follow-ups, coaches, mappings, edge cases |
| `rules_engine.json` | Rules Engine v3.0 xlsx | All 12 sheets compiled — scoring, behaviour, contradiction, opportunity, readiness, age, archetype, lead, modules, report assembly |
| `ux_components.json` | UXRB v1.1 | Section order (9), gating model (none — post-value capture), share card fields, render rules |
| `narrative_templates.json` | AINC v2 | Prompt templates, narrative guardrails, validator requirements |
| `schema_version.json` | All | JSON schema version + compatibility matrix |

---

## 5. The 22 frozen principles (must be enforced at every layer)

**Process invariants (1–13)**: Validate First · Context Validation Before Recommendation · Recommendation Continuity · Roadmap Integrity · Implementation Practicality · Pillar Freeze Rule · No Placeholder Rule · Configuration-Driven · Deterministic Execution · Component Reusability · Canonical Vocabulary · CAD as Single Source of Truth · Derived Intelligence (all outputs derive from ATTRs).

**UX invariants (14–22)**: Behaviour Over Labels · Development Over Diagnosis · Financial Behaviour Over Financial Status · Reflection Before Selection · Modular Follow-Up · Identity Before Analytics · Celebrate Before Calibrate · Curiosity Before Conversion · Insight Before Instruction.

**Constitution v2 adds**: Deterministic Lineage · Immutable Identifiers · Audit Trails · Migration Safety · Explainable Dependencies · Constitutional Compliance · AI as Interpretation Layer (never source of truth) · **Build First Principle** · Constitutional Supremacy.

---

## 6. Dependency hierarchy (Constitution v2 §5)

```
Constitution
   ↓
Constitutional amendments
   ↓
CAD (behavioural vocabulary single source of truth)
   ↓
Rules Engine
   ↓
FFQ Master
   ↓
UX Rulebook (UXRB)
   ↓
Design assets
   ↓
Generated reports
   ↓
Marketing collateral
```

**Conflict resolution:** higher authority wins. Lower layers inherit, never reinterpret.

**Special placement of Sprint 6 vs UXRB:** Sprint 6 supersedes UXRB on lead gating + section order + score visibility — per user decisions K1/K2/K3.

---

## 7. Migration strategy: live build → V3

**Decision:** Build V3 alongside under `/v3/*` namespace.

### Phase A — Cohabitation (Sprints 1–7 build)
- Existing `/`, `/quiz`, `/results/:id`, `/api/v1/*` → unchanged, serves current live build
- New `/v3`, `/v3/assess`, `/v3/results/:id`, `/api/v3/*` → serves V3
- New collections prefixed `v3_*` — no collision
- Existing `leads` collection: **archive untouched** (per B2)
- No data migration, no rescoring

### Phase B — Cutover (post-Sprint 7 cert pass)
- Flip frontend `/` to render V3 landing
- Move legacy build to `/legacy/*` for archive access
- Update header logo + nav
- Wait minimum 30 days before deprecating `/api/v1/*`

### Phase C — Legacy retirement (optional, after PFA launch)
- Read-only freeze on `/api/v1/*`
- Existing leads retain access to original dossier PDFs forever

---

## 8. The build sequence (respects Pillar Freeze Rule)

| Pillar | Sprints | Freeze gate |
|---|---|---|
| **Truth & Config** | Sprint 1 + Sprint 2 | All 24 questions render from FFQ Master, configs validated on boot. No scoring yet. |
| **Compute** | Sprint 3 | ATTR Store + scoring + pillar validity + GVD harness shell. Replay determinism verified. |
| **Derived Intelligence** | Sprint 4 + Sprint 5 | DI → BCON → RG → FLN → Identity → Age → Readiness → Opportunity → CTA → CRP. 50 GVD CVCs pass. |
| **Narrative & UX** | Sprint 6 | AINC integration, 9-section Results, identity-first share, post-value lead capture. |
| **Operational** | Sprint 7 | Trace Console, Replay Engine, Admin Portal, CRM, GVD Runner, CVS Runner, certification dashboard. |

**Pillar N+1 cannot begin until Pillar N is frozen** (per Constitution Principle 6).

---

## 9. Known gaps before production

1. **CTT full content** (M5) — stub only. Treated as PROVISIONAL by CVS until delivered. Does not block Sprints 1–7 build but blocks production certification.
2. **AVS specification** (A6) — likely Attribute Validation Service in DIMM §2. May be inferred from Rules Engine schema; flag if a separate doc surfaces.

---

## 10. Acceptance gates (per Sprint)

Each sprint ends when **its prompt's acceptance criteria** are fully met AND:
- All 22 frozen principles still hold
- All trace events emit
- Replay determinism verified on at least 1 GVD case for that sprint's scope
- Sprint freeze ledger updated in `/app/memory/ffq_v3_index.md`

---

## 11. Sprint 1 kickoff plan (proposed)

See `/app/memory/ffq_v3_sprint1_plan.md` (to be written next).

Scope:
- Backend: FastAPI sub-package `/app/backend/v3/` with `routes/`, `models/`, `config/`
- Frontend: `/app/frontend/src/v3/` with pages and components
- Collections: 8 V3-prefixed Mongo collections
- Routes: `/v3` landing, `/v3/assess` shell, `/v3/done` placeholder, `/api/v3/*` backend
- No touch to existing `/`, `/quiz`, `/results/:id`, `/api/v1/*`, or `leads` collection

Estimated files created: ~12 (4 backend models, 3 backend routes, 4 frontend pages, 1 config bootstrap).
Estimated time: single session.
