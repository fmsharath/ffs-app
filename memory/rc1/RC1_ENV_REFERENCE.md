# RC-1 Environment Variable Reference

All URLs, credentials, and ports come from `.env` files ONLY. Missing values MUST fail-fast — never provide fallbacks in code.

## Backend — `backend/.env`

| Variable | Required | Purpose | Notes |
|---|---|---|---|
| `MONGO_URL` | ✅ | MongoDB connection URI | Set by Emergent platform; never edit key name |
| `DB_NAME` | ✅ | Mongo database name | Set by Emergent platform; never edit key name |
| `CORS_ORIGINS` | Optional | Comma-separated allowed origins | If unset, uses framework default |
| `RESEND_API_KEY` | V1 only | Email for V1 flow | Untouched by V3 |

RC-1 uses ONLY `MONGO_URL` and `DB_NAME` from the V3 code path.

## Frontend — `frontend/.env`

| Variable | Required | Purpose | Notes |
|---|---|---|---|
| `REACT_APP_BACKEND_URL` | ✅ | Public API base URL | Consumed by `frontend/src/v3/lib/v3api.js` |

The V3 frontend does not require any other env var.

## Do not touch

Do not add fallback values in code (e.g. `os.environ.get("MONGO_URL", "mongodb://localhost")`). Missing config MUST raise at boot. This is enforced by `backend/v3/routes/ainc.py`, `backend/v3/routes/assessments.py`, and `backend/v3/config/loader.py`.

## Ports (fixed by Kubernetes ingress — do not modify)

- Backend internal: `0.0.0.0:8001`
- Frontend internal: `0.0.0.0:3000`
- All `/api/*` traffic is routed to backend; everything else to frontend.

## MongoDB collections used by V3

| Collection | Purpose |
|---|---|
| `v3_assessments` | Assessment sessions |
| `v3_responses` | Per-question responses |
| `v3_followup_responses` | Follow-up enrichment (currently unused by AINC blocks) |
| `v3_pipeline_runs` | Persisted canonical outputs + integrity hashes |
| `v3_observability_counters` | Runtime metrics |

RC-1 does NOT create or migrate any of these on deploy — they are lazy-created on first insert.
