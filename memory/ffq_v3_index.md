# FFQ-DESIGN-V3 — Living Spec Index

**Last updated:** 2026-02 (after Sprint 1 execution)
**Total files received:** 16 of ~20 expected (4 still pending or absorbed: EABC, EAI, PBP, RMF, full CTT)
**Status:** Sprint 1 ✅ FROZEN. Constitution v2 Build First Principle ACTIVE. Sprint 2 ready to start.

---

## 📚 Files received

### Truth Layer
| # | File | Status | Notes |
|---|---|---|---|
| 1 | **FFQ Master V3.xlsx** | ✅ ingested | 24 questions × 7-point scoring (Score 1-7); full coaching copy (High/Med/Low); follow-up logic; behaviour engine mappings; contradiction/opportunity opportunities; readiness/financial-age contributions; lead signals; principles applied; sample narratives. **45+ columns per question.** |
| 2 | **CAD v1.xlsx** (Canonical Attribute Dictionary) | ✅ ingested | 47 canonical attributes (ATTR_*). The single source of truth for behavioural vocabulary. Each row defines: definition, why-it-matters, derived-from-questions, primary/secondary engines, user-visible flag, stability, PFA trackable, weight, contradiction/opportunity links, narrative keywords, CRM value. |
| 3 | **CTT v1.0 Draft.docx** (Canonical Truth Tables) | ⚠️ STUB | 20 chapter outlines, no content. Only "Frozen Principles" filled in: *Single Primary FLN · CTT defines truth not computation · AINC verbalizes only · Reflection Gaps user-facing · Deterministic mappings only · Version every evaluation.* Likely superseded operationally by the Rules Engine xlsx. **Confirm with user.** |

### Compute Layer
| # | File | Status | Notes |
|---|---|---|---|
| 4 | **Rules Engine v3.0 (CANONICAL_ATTR_MIGRATED).xlsx** | ✅ ingested | 12 operational sheets — this is the **executable spec**. See breakdown below. |

#### Rules Engine v3.0 — Sheet-by-sheet
| Sheet | Rows | Purpose |
|---|---|---|
| `Question Detail` | 24 | Per-question pillar, construct, ATTR mapping, weight, score formula, N/A handling |
| `Pillar Definitions` | **6** | **6 pillars** (not 4 like the current build) — questions per pillar + score formula |
| `Behavioural Attributes` | **90** | Per-ATTR: contributing questions, aggregation rule, downstream engines, interpretation rule |
| `Behaviour Labels` | **128** | User-facing labels (e.g. "Action Taker", "Calm Investor") w/ trigger logic |
| `Contradiction Rules` | **92** | Cross-question contradictions w/ severity, narrative template, score impact |
| `Opportunity Rules` | **44** | Friction/opportunity surfaces w/ priority + user-facing language |
| `Readiness Dimensions` | **5** | **Awareness · Willingness · Openness · Accountability · Capacity for Change** (new concept) |
| `Financial Age` | 6 | 6 maturity components → score → age bracket label (new concept) |
| `Lead Signals` | **107** | Per-trigger: CRM tag, severity, suggested internal action |
| `Archetypes` | **8** | **8 archetypes** (current build has 6). Each w/ primary/secondary ATTR conditions + narrative direction + CRM use |
| `Module Triggers` | 3 | Which modules (Advisor Context, Support System, …) activate on which response types |
| `Report Assembly` | 8 | 8 report sections w/ input source, ATTR deps, "one sentence mirror" |

### Governance Layer
| # | File | Status | Notes |
|---|---|---|---|
| 5 | **Project Constitution v1.0 Expanded.docx** | ✅ ingested | 13 sections, 22 frozen principles. Governs all artifacts. **AINC v2 references "v2.0" — need to confirm if v2 exists or v1 is current canonical.** |

### Narrative Layer
| # | File | Status | Notes |
|---|---|---|---|
| 6 | **AINC v1.docx** (AI Narrative Contract, original) | ✅ ingested | Short — superseded by v2.0 |
| 7 | **AINC v2.0.docx** (AI Narrative Contract, full) | ✅ ingested | 32 sections + 6 appendices. Defines input payload schema, output structure, narrative hierarchy, forbidden behaviours, evidence attribution, few-shot examples, validator requirements, golden test payloads, full production prompt template, escalation rules, completion register. **Operational dependency:** Constitution v2.0, CAD v1.x, Rules Engine v3.0, FFQ Master V3. |

### Pending — user mentioned coming
- 🕒 **7 sprint prompts** (from ChatGPT) — coming separately
- 🕒 **~17 more docs** in subsequent batches
- ❓ **Constitution v2.0** if it exists
- ❓ **Completed CTT** if it exists beyond the stub
- ❓ **UI/IA/screen/flow specs** (Batch C)
- ❓ **Brand/visual specs** if updated

---

## 🧭 22 Frozen Principles (from Constitution)

**Process invariants** (govern how we build):
1. Validate First — verify existing artifacts before building new
2. Context Validation Before Recommendation — ask before assuming
3. Recommendation Continuity — every accepted item stays tracked until done/superseded/deferred/removed
4. Roadmap Integrity — reconcile against ledger at major checkpoints
5. Implementation Practicality — build complexity must match value
6. **Pillar Freeze Rule** — no pillar N+1 until N is reviewed and frozen
7. No Placeholder Rule — no skeleton code claiming completion
8. Configuration-Driven — logic in config, not hardcoded
9. Deterministic Execution — same config + same input = same output
10. Component Reusability — outputs work across web, PDF, share cards, advisor view, PFA
11. Canonical Vocabulary — every concept has ONE name + ATTR ID
12. **CAD is Single Source of Truth** for behavioural definitions
13. Derived Intelligence — Identity, Age, Readiness, Contradictions, Opportunities all derive from canonical ATTRs

**UX invariants** (govern what the user sees):
14. Behaviour Over Labels — evaluate behaviour, not self-perception
15. Development Over Diagnosis — improve self-awareness, never shame
16. Financial Behaviour Over Financial Status — income/wealth ≠ behaviour quality
17. Reflection Before Selection — response options must be first-person, conversational, reflective
18. Modular Follow-Up — reusable context modules asked once and cached
19. **Identity Before Analytics** — Financial Identity shown BEFORE score details
20. **Celebrate Before Calibrate** — strengths shown before gaps
21. **Curiosity Before Conversion** — value created before email/CTA ask
22. **Insight Before Instruction** — observation explained before action suggested

---

## 🔍 Gap analysis — current live build vs V3 spec

| Concept | Current Build | V3 Spec | Severity |
|---|---|---|---|
| Question count | 32 | 24 | 🔴 Schema migration |
| Score scale | 5-point | 7-point | 🔴 Schema migration |
| Pillars | 4 | 6 | 🔴 Schema migration |
| Archetypes | 6 | 8 | 🟠 Catalog expansion + re-classification |
| Behavioural Attributes (ATTR_*) | none | 47 canonical (CAD) + 90 derived | 🔴 New subsystem |
| Behaviour Labels | none | 128 | 🔴 New subsystem |
| Contradiction Rules | ~8 hand-coded | 92 declarative | 🟠 Major expansion |
| Opportunity Rules | none | 44 | 🔴 New subsystem |
| Readiness Dimensions | none | 5 (Awareness/Willingness/Openness/Accountability/Capacity) | 🔴 New subsystem |
| Financial Age | none | 6-component model | 🔴 New subsystem |
| Financial Identity | basic archetype label | governed by AINC w/ "Identity Before Analytics" | 🟠 UX restructure |
| Lead Signals → CRM | none | 107 typed signals | 🔴 New subsystem |
| Module Triggers | none | 3 module gateways | 🟡 Light addition |
| AI Narrative | static templates | AINC v2 governed (deterministic verbalization of compute output) | 🔴 New subsystem |
| Report Assembly | hand-coded sections in Results.jsx | 8 declarative sections per Report Assembly sheet | 🟠 Refactor + config-driven |

**Read:** This is **not a refactor**. It's a re-platforming on top of a configuration-driven engine with the existing build as a learning prototype.

---

## ❓ Open questions for the user

1. **CTT status** — the CTT v1.0 file is still a 20-chapter stub. Is the **Rules Engine v3.0 xlsx the operational replacement** for CTT, or is there a completed CTT document I should still expect? (The frozen principle says *"CTT defines truth not computation, AINC verbalizes only"* — so CTT and Rules Engine may be the **same truth from different angles** — design narrative vs operational tables.)
2. **Constitution version** — I have v1.0 Expanded. AINC v2.0 references "v2.0". Does a v2.0 exist, or has v1.0 Expanded been promoted to v2.0 conceptually?
3. **Migration path** — re-asking: (a) migrate in place, (b) build V3 alongside under `/v3/*` then cut over, (c) burn current build and start clean. Given the schema delta, my recommendation flips to **(b)** unless current build has zero traffic/leads we care about.
4. **Live leads** — the current build's `leads` collection holds real user data scored on the old 4-pillar/5-point model. Do we preserve, re-score on V3, or archive?
5. **Order of build** — Constitution's "Pillar Freeze Rule" means I can't build Pillar 2 until Pillar 1 is reviewed/frozen. **Which pillar is Pillar 1** in the build sense — Truth Layer (CAD/Master/CTT)? Compute Layer (Rules Engine)? Narrative Layer (AINC)? UI Layer? Worth confirming the intended construction order.

---

## 🚦 What I'm waiting for before writing any code

- [ ] Batch B: any UI/IA/screen specs + brand updates (if changed)
- [ ] The 7 sprint prompts the user mentioned
- [ ] Answers to the 5 open questions above
- [ ] User confirmation on migration path (a/b/c)
