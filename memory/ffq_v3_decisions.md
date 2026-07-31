# FFQ-DESIGN-V3 — Locked Decisions

**Status:** FROZEN — these answers are now constitutional for the V3 build.
**Source:** User-provided ChatGPT-mediated decisions, all 22 open questions resolved.
**Lock date:** 2026-02
**DCP coverage:** DCP-035 through DCP-045 (constitutional amendments)

---

## 🛑 Conflict Resolution Hierarchy (must be applied before any deterministic ambiguity is resolved)

If two specifications conflict, resolve in this order:

1. Project Constitution
2. Approved Constitutional DCPs
3. DFMRS
4. Canonical Attribute Dictionary (CAD)
5. Rules Engine
6. FFQ Master
7. Canonical Truth Tables (CTT)
8. Derived Intelligence Mapping Matrix (DIMM)
9. AINC
10. Emergent AI Build Contract (EABC)
11. Emergent AI Instructions (EAI)
12. Sprint Specifications
13. Production Build Playbook (PBP)
14. Release Management Framework (RMF)
15. UXRB / Design Documents
16. Marketing Assets

**If ambiguity remains after applying this hierarchy, STOP and report the conflict. Never invent behaviour.**

This hierarchy supersedes the original Constitution v2 §5 dependency hierarchy where the two differ (it inserts DCPs and DIMM and adds operational tiers like EABC/EAI/PBP/RMF).

---

## 🧭 Product boundary — FFQ vs PFA (frozen by DCP-038 + DCP-045)

```
              FFQ (Cross-sectional Snapshot)
                    │
Responses ──► Behavioural Truth ──► Identity ──► Age ──► Readiness ──► CTA
                    │
─────────────────────────────────────────────────────────
                    │
              PFA (Longitudinal Behaviour Engine)
                    │
Assessment 1 ─► Assessment 2 ─► Assessment 3 ─► …
                    │
                    ▼
        Momentum · Trajectory · Behaviour Change ·
        Identity Drift · Age Progression · Habit Evolution ·
        Decision Stability
```

FFQ is a **single-point snapshot of behavioural truth at a moment in time.**
PFA is **trajectory across multiple FFQ snapshots.**
**Nothing in FFQ v1 may compute longitudinal behaviour.**

---

## 📋 DCP-numbered decision register

| DCP | Decision | Status |
|---|---|---|
| **DCP-035** | Full Results never gated behind email/OTP. Lead capture is invitation-based after value delivery. | ✅ Frozen |
| **DCP-036** | Canonical Results Order = Mirror → FLN → Identity → Age → Reflection Gaps → Strengths → Opportunities → Readiness → CTA | ✅ Frozen |
| **DCP-037** | FFQ Score = secondary supporting metric only. Never hero, never share card, never primary CTA driver. | ✅ Frozen |
| **DCP-038** | Behavioural Momentum removed from FFQ v1 and deferred entirely to PFA. | ✅ Frozen |
| **DCP-039** | ATTR Store uses append-only immutable history. No update-in-place. | ✅ Frozen |
| **DCP-040** | Returning-user identity resolution priority = Authenticated User → Verified Email → Verified Mobile → Cookie/Device. | ✅ Frozen |
| **DCP-041** | Existing leads archived. No retroactive behavioural migration or rescoring. | ✅ Frozen |
| **DCP-042** | Configuration auto-loads from frozen config directory with schema + version + checksum validation. | ✅ Frozen |
| **DCP-043** | Overall FFQ Score computed only via Rules Engine, never by direct averaging. | ✅ Frozen |
| **DCP-044** | Lead Signals stored as per-channel confidence scores (0.0–1.0), never booleans. | ✅ Frozen |
| **DCP-045** | Every assessment is a historical behavioural document — permanently replayable and immutable. | ✅ Frozen |

---

## 🔴 Critical / governance

### G3. Build mode — **PROCEED IMMEDIATELY**
Constitution v2 Build First Principle is active. Build until blocked by deterministic ambiguity, missing configuration, or constitutional conflict. No further pauses for confirmation on resolved items.

### M5. CTT — **MANDATORY, not yet received**
Stub is insufficient. Production requires the complete CTT. Until received, treat Rules Engine v3.0 + DIMM as the operational truth — but flag every CTT-dependent validator as *PROVISIONAL* in the cert report.

### B4. Returning user detection — **MULTI-TIER**
Priority order: Authenticated User → Verified Email → Verified Mobile → Cookie/Device. Identity Inertia only activates after a reliable identity match. **Never cookie-only.**

---

## 🟠 Data persistence

### B2. Existing live leads — **ARCHIVE UNTOUCHED**
No migration of behavioural truth. Existing leads frozen in place. If a legacy user retakes FFQ V3 → new assessment, new outputs, historical versions preserved separately. **No backfill rescoring ever.**

### B3. ATTR Store on re-answer — **APPEND HISTORY**
Never update-in-place. Every response edit creates a new versioned record. Current state materialized via "latest" view. Aligns with Constitutional Replay Guarantee.

### E2. `pfa_classification` enum (future-facing, no runtime dependency)
```
NONE · FOUNDATION · PROTECTION · CASHFLOW · GOALS · INVESTING · TAX ·
ESTATE · BUSINESS · RETIREMENT · SUCCESSION · BEHAVIOUR
```

### E3. Config ingestion — **AUTO-LOAD ON BOOT**
Path: `/app/backend/v3/config/`. Production must boot from frozen config with schema + checksum + version validation. Admin upload is dev-only.

---

## 🟡 Scoring & rules

### F1. Pillar minimum responses — **READ FROM RULES ENGINE**
Source of truth: Rules Engine `Pillar Definitions` sheet. Never hardcode. If absent → fail validation. Never infer.

### F2. Overall FFQ score — **RULES ENGINE IS SOLE AUTHORITY**
Pipeline: Questions → Pillar Scores → Rules Engine → Overall FFQ Score. Never average questions directly.

### F3. Score normalization — **AS-IS**
Use configured values from FFQ Master `Score 1..Score 7` columns verbatim. No curve fitting, no percentile adjustment, no dynamic normalization.

### F4. N/A reason — **FLAG-ONLY**
Just `excluded_from_scoring = true`. No free text in V1. Fixed-reason enum may be added later for analytics.

---

## 🟡 Derived Intelligence

### H5. Confidence bands — **HIGH · MEDIUM · LOW**
Derived from DIMM Stability Matrix. Affects narrative wording only, never deterministic truth.

### I3. Lead Signal output — **PER-CHANNEL CONFIDENCE (0.0–1.0)**
Example:
```
advisory_fit   0.67
workshop_fit   0.82
coaching_fit   0.41
pfa_fit        0.91
newsletter_fit 0.56
```
Stored internally only. Never user-visible.

### I4. Readiness ID ↔ category aliases (FROZEN)
```
READY_001  →  READY_NOW
READY_002  →  BUILDING_FOUNDATION
READY_003  →  AWARE_NOT_ACTING
READY_004  →  EARLY_EXPLORATION
```

### I5. **Momentum — DEFERRED TO PFA**
V1 always emits `MOM_999 UNKNOWN` (or omits the field). Longitudinal momentum (Improving / Stable / Regressing / Volatile) is computed only by PFA when a 2nd assessment exists. **Sprints 4–5 must not implement Momentum logic.**

---

## 🟢 UX / Results experience

### K1. Lead gating — **NEVER GATE THE REPORT**
Frozen flow:
```
Assessment → Full Results → Share Option →
Invitation ("Would you like to save your report...?") → Lead Capture
```
Sprint 6 wins over UXRB v1's "B+ gating". Lead capture is **always after value delivery**.

### K2. Section order — **SPRINT 6 CANONICAL**
```
1. Mirror Statement
2. Financial Life Narrative
3. Financial Identity
4. Financial Age
5. Reflection Gaps (max 3)
6. Strengths
7. Opportunity Stack (Immediate / Next / Later)
8. Behavioural Readiness
9. Call To Action
```
Principle: "This understands me" before "This classified me."

### K3. FFQ Score — **DEMOTED TO SUPPORTING METRIC**
**NOT** allowed in: Section 1 / hero card / share card / primary takeaway / lead page / primary CTA.
**Allowed** only as a small supporting indicator inside the report, e.g.:
> Behavioural Score: 82 / 100
> This score summarizes your current behavioural maturity based on your responses. It is not intended to define your financial capability or potential.

User should remember Identity + Narrative + Financial Age — not a number.

### K4. Brand palette — **LUXURY NAVY + ANTIQUE GOLD CONFIRMED**
- Primary: `#0F1E47` (navy)
- Accent: `#C6A052` (antique gold)
- UXRB-compatible (warm, calm, premium; no red-heavy failure cues).

---

## 🟢 Sprint 7 operational

### J1. Certification — **DUAL-LEVEL**
- Build-level: GVD + Replay + CVS pass → deployment gate cert
- Assessment-level: Trace + Replay + Versions stored per result

### J2. Mutation tests — **BOTH**
Mutate config AND responses. Verify deterministic resilience under controlled perturbation.

### J3. Invariant tests — **5 LAYERS**
- Cardinality (1 FLN / 1 Identity / 1 Age / 1 Readiness / 3 Opportunities / 1 CTA / 1 CRP)
- Constitutional principles (22 frozen principles)
- AI boundaries (no AI-authored facts, AI receives CRP only)
- Replay (same input + same versions → same output)
- CRP integrity (schema + immutability)

### J4. Admin auth — **REUSE EXISTING JWT-COOKIE SESSION**
No OTP, no external IDP for V3. Keep admin simple.

---

## ❓ Still open (non-blocking, defer until encountered)
- A6. AVS scope (likely Attribute Validation Service per DIMM §2) — confirm if separate doc exists.
- Full CTT delivery (M5) — flagged as PROVISIONAL until received.
