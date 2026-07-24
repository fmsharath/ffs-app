# RC-1 Environment Variable Reference

All URLs, credentials, and ports come from `.env` files ONLY. Missing values MUST fail-fast — never provide fallbacks in code. The startup env validator (`backend/v3/env_validator.py::validate_or_die`) enforces this before the config loader runs.

---

## Backend — `backend/.env`

### Required always (any environment)

| Variable | Purpose | Notes |
|---|---|---|
| `MONGO_URL` | MongoDB connection URI | Set by Emergent platform; never edit key name |
| `DB_NAME` | Mongo database name | Set by Emergent platform; never edit key name |

### Required in production (validator enforces when `APP_ENV=production` or `V3_STRICT_ENV=1`)

| Variable | Purpose | Example / Notes |
|---|---|---|
| `V3_ADMIN_TOKEN` | Bearer for `/api/v3/admin/*` | Generate with `python -c "import secrets;print(secrets.token_urlsafe(48))"`. Rotate quarterly. |
| `PUBLIC_APP_URL` | Absolute production base URL used in reminder emails + share-preview canonical links | e.g. `https://app.fynfit.com` — no trailing slash |
| `SENDER_EMAIL` | Resend "from" address | MUST be a verified domain sender (see `RC1_DEPLOYMENT_GUIDE.md §8`). Never `onboarding@resend.dev` in production. |
| `RESEND_API_KEY` | Resend production API key | From https://resend.com/api-keys. Scope: sending access. |
| `CORS_ORIGINS` | Comma-separated allowed origins | e.g. `https://app.fynfit.com,https://fynfit.com`. Wildcard `*` is REJECTED in production. |

### Recommended for production (env-gated features stay off if unset)

| Variable | Purpose | Notes |
|---|---|---|
| `APP_ENV` | Environment name | Set to `production` to activate strict env validator + affects Sentry `environment`. Preview/dev leave unset. |
| `SENTRY_DSN` | Backend Sentry project DSN | If unset, Sentry backend init is skipped. |
| `SENTRY_TRACES_SAMPLE_RATE` | Traces sampling (0.0-1.0) | Default `0.0` — no performance traces sent. Consider `0.05` in production. |
| `SENTRY_RELEASE` | Release identifier | Defaults to `ffq-v3-rc1`. Change per deploy tag. |

### Optional ops hatches

| Variable | Purpose | Notes |
|---|---|---|
| `V3_STRICT_ENV` | Force strict env validation even outside production | Set to `1` in staging to mirror production validation |
| `V3_RATELIMIT_BYPASS` | Secret that disables rate limits when sent in `X-Rate-Limit-Bypass` header | For ops load tests. Never expose to users. |
| `V3_HEALTHPROBE_TOKEN` | Optional shared secret for `GET /api/v3/health/probe` | If unset, probe is publicly reachable (default posture for uptime monitors). If set, requires `?token=<value>` or `Authorization: Bearer <value>`. Independent of `V3_ADMIN_TOKEN`. |

### Untouched by V3 (leave existing V1 values as-is)

| Variable | Purpose |
|---|---|
| `ADMIN_EMAIL` | V1 admin login email |
| `ADMIN_PASSWORD` | V1 admin login password |

---

## Frontend — `frontend/.env`

Build-time only. Changing values requires a rebuild.

### Required

| Variable | Purpose | Notes |
|---|---|---|
| `REACT_APP_BACKEND_URL` | Public API base URL | Consumed by `frontend/src/v3/lib/v3api.js`. Set by Emergent platform. |

### Recommended for production

| Variable | Purpose | Notes |
|---|---|---|
| `REACT_APP_SENTRY_DSN` | Frontend Sentry project DSN | If unset, Sentry frontend init is skipped. |
| `REACT_APP_ENV` | Environment name | Defaults to `preview`. Set to `production` to align Sentry tagging. |
| `REACT_APP_SENTRY_RELEASE` | Release identifier | Defaults to `ffq-v3-rc1`. Match the backend `SENTRY_RELEASE` for correlated releases. |
| `REACT_APP_SENTRY_TRACES_SAMPLE_RATE` | Frontend traces sampling | Default `0` — no performance traces. |

---

## Do not touch

Do not add fallback values in code (e.g. `os.environ.get("MONGO_URL", "mongodb://localhost")`). Missing config MUST raise at boot. Enforced by `backend/v3/env_validator.py`, `backend/v3/routes/ainc.py`, `backend/v3/routes/assessments.py`, and `backend/v3/config/loader.py`.

## Ports (fixed by Kubernetes ingress — do not modify)

- Backend internal: `0.0.0.0:8001`
- Frontend internal: `0.0.0.0:3000`
- All `/api/*` traffic is routed to backend; everything else to frontend.

## MongoDB collections used by V3

| Collection | Purpose |
|---|---|
| `v3_assessment_sessions` | Assessment sessions |
| `v3_question_responses` | Per-question responses |
| `v3_followup_responses` | Follow-up enrichment (reserved for RC-2 Path A) |
| `v3_pipeline_runs` | Persisted canonical outputs + integrity hashes |
| `v3_share_links` | Advisor Handoff Mode share tokens |
| `v3_snapshot_reminders` | 7d + 30d reminder rows |
| `v3_analytics_events` | Product analytics events |
| `v3_config_versions` | Boot-time manifest version log |
| `v3_runtime_trace` | Runtime execution traces |

RC-1 does NOT create or migrate any of these on deploy — they are lazy-created on first insert.
