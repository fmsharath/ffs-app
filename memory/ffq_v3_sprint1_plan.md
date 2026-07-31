# Sprint 1 — Execution Plan

**Status:** Ready to execute on green-light.
**Build mode:** Constitution v2 Build First Principle ACTIVE.

---

## Scope (verbatim from Sprint 1 prompt)

Create the application foundation, DB/config structure, session model, landing page, and assessment shell. **No scoring, AI, Financial Identity, Financial Age, Reflection Gaps, or results logic.**

---

## Build order

1. Backend sub-package `/app/backend/v3/` with `routes/`, `models/`, `config/`
2. Frontend sub-tree `/app/frontend/src/v3/` with `pages/`, `components/`, `lib/`
3. 8 V3 Mongo collections (empty schemas — no rules wired)
4. V3 landing page (`/v3`)
5. Assessment start screen (`/v3/assess` step 0)
6. Assessment shell (`/v3/assess` step N — placeholder questions)
7. Basic progress indicator (% based, not "X of Y")
8. Placeholder completion screen (`/v3/done`)
9. Session ID + Trace ID generation
10. Save/resume scaffolding (multi-tier per B4: cookie now, Verified Email/Mobile in Sprint 6)
11. Version Ledger placeholder (10 fields: ffq_master / rules_engine / cad / dimm / ctt / ainc / gvd / constitution / build_hash / timestamp — all null in Sprint 1)
12. Runtime Trace placeholder (5 events: assessment_started, session_created, question_viewed, response_saved, assessment_progress_updated)

---

## Files to create

### Backend (`/app/backend/v3/`)
- `__init__.py`
- `models/__init__.py`
- `models/base.py` — PyObjectId + BaseDocument helpers (mirror existing pattern)
- `models/assessment.py` — `AssessmentSession`, `AssessmentResult`, `QuestionResponse` (skeleton schemas)
- `models/trace.py` — `RuntimeTrace`
- `models/version_ledger.py` — `ConfigVersion`
- `routes/__init__.py`
- `routes/assessments.py` — POST `/api/v3/assessments` (create) · GET `/api/v3/assessments/:id` · POST `/api/v3/assessments/:id/responses`
- `routes/trace.py` — POST `/api/v3/trace` (emit event)
- `config/__init__.py` — placeholder config loader (no-op in Sprint 1; activated in Sprint 2)
- `config/manifest.py` — `config_manifest` model + boot validation hook
- Wire `v3` router into `/app/backend/server.py` mount

### Frontend (`/app/frontend/src/v3/`)
- `App.v3.jsx` — V3-only route tree
- `pages/V3Landing.jsx` — landing (behavioural-clarity positioning, navy + gold, no investment language)
- `pages/V3AssessStart.jsx` — consent + start
- `pages/V3AssessShell.jsx` — placeholder question renderer (one-at-a-time, back/next, % progress)
- `pages/V3Done.jsx` — placeholder completion screen (no scoring)
- `lib/v3api.js` — V3 axios client with `/api/v3` base
- `lib/v3session.js` — local session_id + trace_id management (cookie + localStorage)
- `lib/v3trace.js` — fire-and-forget trace event emitter

### Existing files modified (minimal touch)
- `/app/backend/server.py` — mount V3 router (1 line)
- `/app/frontend/src/App.js` — add V3 route tree (3 lines)

### Memory
- Update `/app/memory/ffq_v3_index.md` — mark Sprint 1 as ▶ IN PROGRESS, then ✅ FROZEN on completion

---

## V3 routes summary

| Path | Method | Purpose |
|---|---|---|
| `/v3` | GET (FE) | Landing page |
| `/v3/assess` | GET (FE) | Start + shell |
| `/v3/done` | GET (FE) | Placeholder completion |
| `/api/v3/assessments` | POST | Create assessment + session + trace IDs |
| `/api/v3/assessments/:id` | GET | Resume snapshot |
| `/api/v3/assessments/:id/responses` | POST | Save a response (raw + flag fields only — no scoring) |
| `/api/v3/trace` | POST | Emit runtime trace event |

---

## Acceptance criteria (verbatim from Sprint 1)

1. ✓ User can open landing page (`/v3`)
2. ✓ User can start assessment (`/v3/assess`)
3. ✓ Session ID is created
4. ✓ Trace ID is created
5. ✓ User can move through placeholder questions
6. ✓ Responses can be saved (raw only)
7. ✓ Progress indicator updates (%-based)
8. ✓ User can leave and resume (session_id cookie + localStorage)
9. ✓ No scoring or AI logic invented
10. ✓ Architecture ready for Sprint 2 Question Engine integration

---

## What Sprint 1 explicitly will NOT do

- ❌ Touch `/api/v1/*`, `server.py` legacy routes, or the existing `leads` collection
- ❌ Load real FFQ Master content (placeholder questions only; Sprint 2 swaps them)
- ❌ Compute any score, normalize any response, derive any insight
- ❌ Use any AI / LLM
- ❌ Build PFA modules
- ❌ Hardcode question text inside React components
- ❌ Apply X-of-Y progress style (must be %-based per Sprint 2 rule, but enforce from day 1)

---

## Post-Sprint-1 verification

- `curl POST /api/v3/assessments` → returns assessment_id + session_id + trace_id
- `curl POST /api/v3/trace` w/ event → 200, doc appears in `v3_runtime_trace`
- Browser: open `/v3` → click Start → answer 3 placeholder questions → close tab → reopen `/v3/assess` → resume from question 4
- All 5 trace events emitted in correct order
- ESLint clean on all V3 frontend files
- No regression on existing `/`, `/quiz`, `/results/:id`
