# Sprint 2 — Acceptance Report

**Status:** ✅ FROZEN — all 11 acceptance criteria green. Live-verified on both desktop + mobile.
**Date:** 2026-02
**Mode:** Constitution v2 Build First Principle ACTIVE.

---

## Acceptance criteria — verbatim from the Sprint 2 prompt

| # | Criterion | Status |
|---|---|---|
| 1 | FFQ Master config loads successfully | ✅ Boot log: `ffq_master v=3.0.0 sha=53206f29a309 questions=24 pillars=6` |
| 2 | Questions render from configuration | ✅ Live verified — Q1 *"If your primary source of income stopped unexpectedly…"* rendered from FFQ Master, not placeholder |
| 3 | Response options render correctly | ✅ 7 opaque options (`opt_1` … `opt_7`) per question, server resolves to score |
| 4 | User can answer and navigate | ✅ Click opt_5 on Q1 → advances to Q2; Back nav restores previous |
| 5 | Responses persist | ✅ Mongo `v3_question_responses` append-only with `version_seq` increment |
| 6 | N/A works without scoring as zero | ✅ N/A path stores `excluded_from_scoring=true`, `raw_value=null`, `normalized_score=null` (never zero) |
| 7 | Progress updates | ✅ % only, never "X of N". Verified 0% → 4.2% → 8.3% on saved responses |
| 8 | Save/resume works | ✅ Snapshot endpoint materializes latest-per-qid; loader-aware eligible count populated on session create |
| 9 | Runtime trace captures all question events | ✅ 11 of 11 Sprint 2 event types fired in a single E2E run (see distribution below) |
| 10 | Missing metadata is reported, not invented | ✅ Boot logs `ROUTING_METADATA_MISSING` once + emits `metadata_warning` on rejected option_ids |
| 11 | No scoring / AI / results / CTA / FLN / Identity / Age logic exists yet | ✅ confirmed — engine ships score normalization + N/A handling only |

---

## What was built

### Backend new files
- `/app/backend/v3/config/loader.py` — **fail-closed loader** (DCP-042 + DCP-046):
  - Manifest schema check
  - SHA-256 verification against `config_manifest.json`
  - 5 boot invariants (24 questions / unique IDs / `display_order == [1..24]` / 6 pillars × 4 / per-question required fields & 7-option ladder)
  - `MappingProxyType` freeze post-validation — manifest immutable in-process
  - Server-side `get_question_by_id()` (full payload) + client-side `get_client_view()` (stripped)
  - `resolve_option_score(qid, option_id)` server-only
  - `routing_policy = "linear_default_no_metadata"` logged once at boot
- `/app/backend/v3/services/question_engine.py` — pure functions:
  - `get_next_client_view`, `get_client_view_by_display_order`, `compute_progress`, `normalize_response`, `get_follow_up_trigger_status`
- `/app/backend/v3/routes/health.py` — `GET /api/v3/health/config` (200 only when booted; 503 otherwise; includes versions + routing + counts)

### Backend modified
- `/app/backend/v3/routes/__init__.py` — mounted health router
- `/app/backend/v3/routes/assessments.py`:
  - `POST /api/v3/assessments/{id}/responses` now accepts `option_id` (opaque) + `is_na`; rejects unknown option_ids with `rejection_reason: "unknown_option_id_for_question"`; stores `normalized_score` **only on the server-side document** (stripped from API responses)
  - `GET /api/v3/assessments/{id}/render` — returns stripped client view of next question + progress
  - `GET /api/v3/assessments/{id}/render/{display_order}` — Back navigation
  - `POST /api/v3/assessments` now populates Version Ledger with `ffq_master_version=3.0.0` + `constitution_version=2.0` + `build_hash`
  - `_require_booted_config()` guard on every Sprint 2+ route (returns 503 if loader not booted)
  - Snapshot `GET /api/v3/assessments/{id}` strips `normalized_score` from response projection
- `/app/backend/v3/routes/trace.py` — accepts union of Sprint 1 + Sprint 2 events (`ACCEPTED_TRACE_EVENTS`)
- `/app/backend/v3/models/trace.py` — `SPRINT2_EVENTS` set added
- `/app/backend/server.py` — `@app.on_event("startup")` calls `v3_loader.load_or_die()` (broad-except so legacy `/api/v1` survives if V3 boot fails; V3 routes themselves return 503 in that case)

### Frontend modified
- `/app/frontend/src/v3/pages/V3AssessShell.jsx` — **complete rewrite**:
  - Removed hardcoded `PLACEHOLDER_QUESTIONS` array
  - Hydrates from `GET /render` on mount + after every save
  - Renders pillar eyebrow + question_text + explanation + opaque options
  - "This doesn't apply to me" confirm flow → POST is_na=true
  - Back button → `GET /render/{display_order-1}`
  - Progress is percent-only (no X-of-N anywhere)

### Frozen artefacts (referenced, not modified)
- `/app/backend/v3/config/ffq_master.json` — SHA `53206f29a3097ea3dc1b5615ec367c8db5cbd66352e46a59ac8ffd5055eb25c7`
- `/app/backend/v3/config/config_manifest.json` — SHA `f0cbefee5928278d0b4d0b3ca07ed75fa0c2ef4df9673ac026d321a55efc4bfb`

---

## Trace events captured in one E2E run (assessment `21cfe157…`)

```
assessment_started          1
session_created             1
session_resumed             1
question_rendered           3
response_recorded           3
response_normalized         3
n_a_selected                1
follow_up_trigger_checked   3
route_evaluated             3
progress_updated            3
metadata_warning            1    ← rejected option_id "opt_99" → no silent zero
Total                      23
```

11 of 11 Sprint 2 events implemented. `config_loaded` + `question_config_validated` emit at backend boot (not associated with a specific assessment_id by design — they're system-level).

---

## Score-isolation contract — live verification

Verified across `GET /render`, `GET /render/{order}`, and `GET /assessments/{id}` (snapshot):

| Field | Server holds | Client receives |
|---|---|---|
| `response_options[*].score` | ✅ | ❌ stripped (only `option_id` + `label`) |
| `primary_attr_id` | ✅ | ❌ |
| `secondary_attr_ids` | ✅ | ❌ |
| `primary_di_id` | ✅ | ❌ |
| `canonical_attribute_ids` | ✅ | ❌ |
| `coach.{high,medium,low}` | ✅ | ❌ |
| `behavioural_attributes_text` | ✅ | ❌ |
| `behaviour_engine_mapping_text` | ✅ | ❌ |
| `contradiction_opportunities_text` | ✅ | ❌ |
| `lead_signals_text` | ✅ | ❌ |
| `pfa_classification` | ✅ | ❌ |
| `mapping_status` | ✅ | ❌ |
| `normalized_score` (per response) | ✅ | ❌ stripped from snapshot |

**Zero leakage** in any client-facing payload.

---

## Confirmed no behavioural truth invented

- No scoring algorithm changes the source values — `normalize_response` does a literal table lookup against the loaded config and stores the exact score value.
- No follow-up routing implemented — `get_follow_up_trigger_status` only evaluates triggers for the trace log; it does not yet capture follow-up responses (deferred to Sprint 3+ per spec).
- No AI calls anywhere in the path.
- No FLN / Identity / Age / Readiness / Opportunity / CTA / Lead Signal logic introduced.
- The `routing_metadata_missing` warning is logged once, not inferred.

---

## Known limitations (planned to be addressed by later sprints)

1. **Routing engine** — Sprint 2 ships linear traversal only. When Rules Engine (Sprint 3) or DIMM (Sprint 4) introduce explicit routing metadata, the engine will evaluate it.
2. **Follow-up capture** — Sprint 2 evaluates trigger conditions and traces them, but does not render or persist follow-up responses. Sprint 3+ wires this.
3. **`config_loaded` + `question_config_validated`** — emitted at boot to stdout; not currently attached to a `v3_runtime_trace` document (no assessment_id available at boot time). Sprint 7's certification dashboard will surface these from the backend log directly.
4. **Configs awaiting delivery** — `rules_engine`, `cad`, `dimm`, `ainc`, `gvd` still null in the Version Ledger. Sprint 3+ will fill them as each is delivered + frozen.
