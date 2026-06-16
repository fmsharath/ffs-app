# FFQ V3 — Developer Onboarding

This guide is for engineers picking up FFQ V3 work. V3 is the governed re-platform of the live V1 assessment. V1 is untouched.

---

## 1. Mental model in 30 seconds

V3 is a **three-layer architecture** with strict separation of concerns:

1. **Truth Layer (CAD)** — the certified canonical attribute dictionary; configuration only, no code logic.
2. **Compute Layer (Rules Engine)** — the deterministic scoring pipeline; consumes CAD + responses → emits canonical outputs.
3. **Narrative Layer (AINC)** — verbalises canonical outputs into prose; strictly forbidden from deriving behavioural truth.

> **Rule:** AI can only verbalise pre-calculated deterministic outputs. No heuristics, no inferences, no placeholder behavioural truth — anywhere in the codebase.

---

## 2. Source-of-truth files

| File | Purpose |
|------|---------|
| `/app/memory/ffq_v3_engine_activation_workflow.md` | **The governance constitution.** Read this BEFORE writing any V3 code. |
| `/app/memory/PRD.md` | Product requirements + V3 status |
| `/app/memory/test_credentials.md` | Test accounts |
| `/app/backend/v3/config/cad.json` | Canonical Attribute Dictionary (certified, SHA-locked) |
| `/app/backend/v3/config/rules_engine.json` | Scoring rules (certified, SHA-locked) |
| `/app/backend/v3/config/gvd.json` | 50-case Governed Verification Database (regression fixtures) |
| `/app/backend/v3/config/config_manifest.json` | Bundle SHAs + boot invariants |

---

## 3. Repository layout

```
/app/backend/v3/
├── config/                           # Certified artifacts + loader
│   ├── loader.py                     # Fail-closed boot; validates manifest SHAs
│   ├── normalization.py              # Input normalization
│   └── *.json                        # CAD, rules engine, GVD, manifest
├── models/                           # Pydantic models (BaseDocument, etc.)
├── routes/                           # FastAPI routers
│   ├── __init__.py                   # Mounts everything under /api/v3
│   ├── assessments.py                # POST /assessments, /finalize
│   ├── replay.py                     # GET /replay, /replay/{seq}
│   ├── admin.py                      # GET /admin/integrity-audit
│   ├── share_card.py                 # GET /share-card
│   ├── ainc.py                       # GET /narrative (fail-closed stub)
│   ├── trace.py                      # Runtime trace
│   └── health.py                     # Health check
├── services/                         # Pure logic (no I/O)
│   ├── question_engine.py
│   ├── attr_store.py
│   ├── scoring_pipeline.py           # The deterministic compute layer
│   ├── contradiction_evaluator.py
│   ├── reflection_gaps.py
│   ├── opportunity_engine.py
│   ├── lead_signals.py
│   ├── followup_store.py
│   ├── sprint5_engines.py            # Sprint 5 stubs (fail-closed)
│   ├── canonical_hash.py             # SHA-256 over canonicalized JSON
│   ├── runtime_hash.py               # Versioned composition (v1.0.0)
│   └── integrity_verifier.py         # Fail-closed verify-before-read
└── tests/                            # pytest suite
    └── conftest.py                   # Loads backend/.env for tests
```

```
/app/frontend/src/v3/
├── lib/
│   ├── v3api.js                      # Axios client
│   ├── v3session.js                  # Session helpers
│   └── v3trace.js                    # Trace helpers
└── pages/
    ├── V3Landing.jsx
    ├── V3AssessStart.jsx
    ├── V3AssessShell.jsx
    └── V3Done.jsx
```

---

## 4. The five integrity axes

V3 protects assessment integrity through five independently-verifiable axes. **Every consumer endpoint enforces all five before reading any canonical output.**

| Axis | Mechanism | Field |
|------|-----------|-------|
| Determinism | Canonical JSON serialization (sort_keys, separators, no NaN) | — |
| Output content | SHA-256 of canonicalized canonical_outputs | `canonical_outputs_hash` |
| Historical immutability | Write-once `canonical_outputs` on each `derivation_seq` | — |
| Replay determinism | Per-row recipe dispatch on stored version | `runtime_hash_version` |
| Consumer safety | Fail-closed verify-before-read, no auto-repair | — |

Implementation: `services/canonical_hash.py` + `services/runtime_hash.py` + `services/integrity_verifier.py`.

---

## 5. The activation order (LOCKED)

Sprint 5 engines activate in this exact sequence. **No engine activates without its certified artifact.** Each activation follows the 7-step atomic loop in the governance doc.

```
Age Confidence → Readiness Composite → FLN → Identity → Archetype → Contradiction Conditions
```

Currently all Sprint 5 engines are fail-closed stubs returning `{ executable: false, reason: "pending_artifact:..." }`. AINC narrative engine is also fail-closed (`reason: "pending_artifact:narrative_spec"`).

---

## 6. The 7-step atomic activation loop

When a certified artifact arrives, execute these 7 steps as a **single atomic PR**:

1. **Generator** — engine module + rule loader from the certified JSON
2. **Spot Audit** — hand-verify outputs against certified examples
3. **Freeze** — hash artifact, register SHA, commit immutable copy
4. **Manifest** — update `config_manifest.json`; bind into `assessment_runtime_hash`
5. **Boot Invariants** — loader rejects boot on SHA mismatch
6. **Engine Activation** — flip stub from `pending_artifact:*` to live; persist canonical output **immutably** into the assessment snapshot
7. **GVD Paydown** — flip relevant `xfail(strict=True)` → passing in the same PR

See `/app/memory/ffq_v3_engine_activation_workflow.md` for full details.

---

## 7. Local development

### Backend
- Lives under `/app/backend/v3/*`
- All routes prefixed `/api/v3/*`
- Runs under supervisor (port 8001, hot-reload enabled)
- Restart only on `.env` / dependency changes: `sudo supervisorctl restart backend`

### Tests
```bash
cd /app && python -m pytest backend/v3/tests/ -q
```
Current baseline: **152 passed / 38 strict xfailed**. The 38 xfails are Sprint 5 GVD cases awaiting certified artifacts — they MUST flip to passing in the same PR that activates each engine.

### Lint
```bash
ruff check backend/v3/
```

### Live E2E spot check
```bash
API_URL=$(grep REACT_APP_BACKEND_URL /app/frontend/.env | cut -d= -f2)
AID=$(curl -s -X POST "$API_URL/api/v3/assessments" -H 'Content-Type: application/json' -d '{}' | jq -r .assessment_id)
curl -s -X POST "$API_URL/api/v3/assessments/$AID/finalize" -d '{"force":true}' -H 'Content-Type: application/json'
curl -s "$API_URL/api/v3/assessments/$AID/replay"
curl -s "$API_URL/api/v3/assessments/$AID/share-card"
curl -s "$API_URL/api/v3/assessments/$AID/narrative"
curl -s "$API_URL/api/v3/admin/integrity-audit?limit=10"
```

---

## 8. Common pitfalls

### ❌ Don't write derivation logic
If you find yourself writing `if response == "X" → output = "Y"` outside of a certified JSON artifact, **stop**. The Architectural Council certifies all mappings. Heuristics, inferences, fallback logic, and placeholder behavioural truth are governance violations.

### ❌ Don't mutate `canonical_outputs`
Once persisted, `canonical_outputs` is **write-once**. Any reprocessing creates a new `derivation_seq` row. There is no auto-repair path for tampered or pre-hash-infrastructure rows.

### ❌ Don't bypass `integrity_verifier`
Every new consumer endpoint MUST call `verify_pipeline_run_or_fail(row)` before reading any canonical output. This is the single fail-closed enforcement point.

### ❌ Don't add new fail-closed reason codes ad-hoc
Use the existing taxonomy: `pending_artifact:<spec_name>`, `dependency_unmet:<upstream>`, `pre_hash_infrastructure_row`, `canonical_outputs_integrity_violation`, `runtime_hash_version_unsupported`. Adding new codes is a governed change.

### ❌ Don't touch V1
V1 lives at `/app/backend/server.py` and `/app/frontend/src/pages/*` (non-V3 paths). It is live traffic. V3 is built alongside under `/v3/` namespaces. Do not modify V1 to support V3 needs.

### ✅ Do follow the reference template
Once `financial_age_confidence_rule_v1.json` activates, that PR becomes the canonical reference for all subsequent Sprint 5 activations. Match its **outcomes** (the 8-item behavioural contract), not necessarily its file layout.

---

## 9. Where to ask for help

- **Governance question** ("can I do X?") → read `ffq_v3_engine_activation_workflow.md`; if still unclear, escalate to the Architectural Council BEFORE writing code.
- **API surface question** → live OpenAPI: `${REACT_APP_BACKEND_URL}/api/v3/docs` (FastAPI auto-docs).
- **Test failure** → reproduce locally; check whether the failure crosses a governance boundary (e.g. flipping an xfail without certified artifact = violation).

---

## 10. Glossary

| Term | Meaning |
|------|---------|
| **AC** | Architectural Council |
| **AINC** | AI Narrative Composer |
| **ATTR** | Canonical Attribute |
| **CAD** | Canonical Attribute Dictionary |
| **canonical_outputs** | The write-once deterministic compute results for one derivation |
| **CVC** | Canonical Verification Case (GVD fixture) |
| **derivation_seq** | Monotonically-incrementing sequence number per assessment |
| **FLN** | Financial Life Need (Sprint 5 canonical output) |
| **FROZEN STATE** | Codebase locked awaiting certified governance artifacts |
| **GVD** | Governed Verification Database (regression fixtures) |
| **manifest_sha** | SHA bundle of all certified artifacts at boot |
| **xfail** | pytest "expected to fail" — Sprint 5 GVD cases awaiting their certified artifact |
