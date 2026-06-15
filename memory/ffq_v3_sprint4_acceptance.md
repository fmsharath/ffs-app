# Sprint 4 — Implementation Acceptance

**Status:** ✅ COMPLETE — frozen, tested, regression-guarded.
**Date:** 2026-06-15
**Constitutional posture:** Architecture Council approved (Path B — only structured conditions execute; prose stays loaded but not executable).

---

## What landed in Sprint 4

### 1. Deterministic Contradiction Evaluator
**File:** `/app/backend/v3/services/contradiction_evaluator.py`

- Structured atom grammar: `Q<n> [score] (≥|≤|>|<|>=|<=|==|!=|=) <int>` with `AND` conjunction. Unicode ≥/≤ normalized to ASCII operators.
- **6 Cross-Question rules execute** (C093–C098). Atoms parsed once at evaluation, applied deterministically against the snapshot. Insufficient information on any atom prevents firing.
- **92 Question-Level rules** (C001–C092) loaded + structurally present in every pipeline result with `executable: false` and `reason: "not_executable_pending_structured_condition"`. Their `raw_condition` prose is preserved verbatim for the future certification artifact.
- Every pipeline result carries `contradiction_coverage: "partial"` until C001–C092 are certified.
- No prose interpretation anywhere. Fail-closed on any parse error of a Cross-Question condition.

### 2. Reflection Gap Generator
**File:** `/app/backend/v3/services/reflection_gaps.py`

- Max 3 reflection gaps per assessment (constitutional ceiling).
- Derived from FIRED contradictions ONLY.
- Deterministic ranking: severity (High > Medium > Low) → #canonical_attributes (desc) → rule order (stable tiebreak).
- Each gap carries `reflection_gap_id` (RG_01..RG_03), source contradiction id, severity, ATTR ids, trigger qids, narrative_template.

### 3. Opportunity Stack Engine
**File:** `/app/backend/v3/services/opportunity_engine.py`

- Trigger semantic uniform across all 51 certified Opportunity_Rules:
  > *"Trigger when any source question score ≤ 4 or matching follow-up/advisory signal is selected."*
- Priority semantic uniform across all 51 rules:
  > *"High if triggered by 2+ questions or any related score ≤ 2; Medium if one trigger; Low if contextual only."*
- Output: three-tier stack `{immediate, next, later}` with deterministic ranking within each tier.
- Follow-up-only triggers classified as `later` (contextual) per certified rule.

### 4. Lead Signal Engine
**File:** `/app/backend/v3/services/lead_signals.py`

- Trigger semantic uniform across all 90 Lead_Qualification_Rules.
- **Confidence model (deterministic, never binary):**

  | rule.severity_rule | score_evidence ≥ 2 | score_evidence == 1 | follow-up only |
  |---|---|---|---|
  | High | High | Medium | Low |
  | Medium | Medium | Low | Low |

- Two outputs per pipeline run:
  - `lead_signals_internal` — full record including server-side fields (`severity_rule`, `crm_tag`, `why_it_matters`, `suggested_internal_action`). Persisted to `v3_pipeline_runs`.
  - `lead_signals_client` — strict client-safe subset (`lead_rule_id`, `lead_signal`, `canonical_attribute_ids`, `confidence` only). Returned in the API response.
- pytest `test_client_payload_strips_server_fields` enforces no server field can leak.

### 5. Follow-up Response Capture (enrichment-only)
**Files:** `/app/backend/v3/services/followup_store.py`, `POST /api/v3/assessments/{id}/followups`

- Append-only `v3_followup_responses` collection. (`followup_version_seq` per qid).
- Follow-up signals influence Opportunity / Lead triggers as **additive** evidence.
- **NEVER mutate canonical outputs** (Identity / Age / FLN / Reflection Gaps / Score / ATTR Store). Pytest invariant `test_followup_enrichment_does_not_change_score_path` proves this byte-for-byte.

### 6. Pipeline chain (per AC order)
```
Responses (frozen snapshot)
  → normalize → weight
  → pillar scores → overall FFQ
  → score band
  → ATTR Store aggregation (append-only)
  → behaviour labels
  → CONTRADICTIONS  (6 executable, 92 pending)
  → REFLECTION GAPS (≤3, from fired contradictions)
  → OPPORTUNITIES   (51 rules, immediate/next/later)
  → LEAD SIGNALS    (90 rules, confidence-tagged)
  → readiness
  → financial age
  → replay_fingerprint = SHA-256(canonical-sorted-key JSON)
  → contradiction_coverage = "partial"
```

### 7. Persistence additions
`v3_pipeline_runs` now records:
- `contradiction_coverage` (string)
- `contradictions` (full evaluator output — fired/not_fired/not_executable)
- `reflection_gaps` (≤3 records)
- `opportunity_stack` (3-tier dict)
- `opportunities_full` (flat ranked triggered list)
- `lead_signals_internal` (full server-side records with CRM/severity context)

### 8. API surface
`POST /api/v3/assessments/{id}/finalize` response (extended):
```json
{
  "contradiction_coverage": "partial",
  "contradictions_fired_count": <int>,
  "contradictions_pending_structured_condition_count": <int>,
  "reflection_gaps":  [...],
  "opportunity_stack": { "immediate":[...], "next":[...], "later":[...] },
  "lead_signals":     [client-safe subset only],
  ...existing Sprint 3 fields...
}
```
`POST /api/v3/assessments/{id}/followups` — accepts `{question_id, signal_label, signal_value, payload}`. Append-only.

### 9. Tests
- `/app/backend/v3/tests/test_sprint4.py` — **19 tests covering structured parser, evaluator coverage, Reflection Gap ranking, Opportunity priority logic, Lead Signal confidence mapping, server-field stripping, follow-up enrichment determinism, replay invariance.**
- Combined test suite: **53 passed, 38 xfailed** (xfails are GVD CVCs still awaiting Sprint 5 engines).

### 10. End-to-end verification (live)
```
Q12=7, Q14=2 → C097 fires
  contradiction_coverage:                  partial
  contradictions_fired_count:              1
  contradictions_pending_structured_count: 92
  reflection_gaps_count:                   1
    first gap: RG_01 "Portfolio-Goal Gap" severity=Medium
  opportunity_stack[immediate]:            3
  opportunity_stack[next]:                 0
  opportunity_stack[later]:                2
  lead_signals_count:                      9 (all confidence-tagged; no server fields in client payload)
  overall_ffq_score:                       65.97
  replay_fingerprint:                      6feec32fab04e3105355ab96e3a338c6…
```

---

## Architecture Council items honoured

| AC directive | How it landed |
|---|---|
| No free-text interpreter | 92 Question-Level rules marked `not_executable_pending_structured_condition`. Zero prose translation. |
| Rules already exist in `rules_engine.json` for structured cases | Cross-Question conditions parsed & evaluated; everything else preserved verbatim. |
| Reflection Gaps depend on contradictions | Source = fired contradictions only; coverage = partial until C001–C092 certified. |
| Maximum 3 Reflection Gaps | Hard cap in `MAX_REFLECTION_GAPS = 3`. |
| Opportunity ranking AFTER Reflection Gaps | Pipeline order enforced. |
| Lead Signals are confidence values, never binary | `confidence ∈ {"High","Medium","Low"}` per rule. |
| Follow-ups never change canonical outputs | Pytest `test_followup_enrichment_does_not_change_score_path` proves byte-identical canonical block with/without follow-ups. |
| Backlog item: governed `contradiction_conditions_v1.json` | See `/app/memory/ffq_v3_contradiction_conditions_backlog.md`. |

---

## What's NOT in Sprint 4 (per AC, deferred to Sprint 5)

- Financial Identity engine
- FLN engine
- Financial Age engine (single integer + confidence label — contract locked)
- Behavioural Readiness composite
- Archetype resolution
- DI sub-engines (BCON, RG, FLN, Identity, Age confidence bands)

When these land, the 38 strict-xfail GVD CVCs will start passing one-by-one and must be removed from `GVD_AWAITING_SPRINT_4_5` in the same PR.

---

## Files of reference (Sprint 4)

- `/app/backend/v3/services/contradiction_evaluator.py`
- `/app/backend/v3/services/reflection_gaps.py`
- `/app/backend/v3/services/opportunity_engine.py`
- `/app/backend/v3/services/lead_signals.py`
- `/app/backend/v3/services/followup_store.py`
- `/app/backend/v3/services/scoring_pipeline.py` (chain extended)
- `/app/backend/v3/routes/assessments.py` (finalize extended + followups endpoint)
- `/app/backend/v3/tests/test_sprint4.py`
- `/app/memory/ffq_v3_contradiction_conditions_backlog.md` (governed artifact spec)
