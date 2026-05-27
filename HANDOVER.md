# The Financial Fitness Quotient — Production Handover Document

**Audience:** Deployment vendor / agency taking FFT to production
**Owner:** Sharath Mascarenhas (MishMash Finserve)
**Last updated:** February 2026
**Status:** Feature-complete MVP, ready for production cutover with the gaps listed in §8

---

## 1 · Executive Summary (read this page first)

### What FFT is
The Financial Fitness Quotient is a 32-question consumer assessment that scores Indian users 0–100 on their financial fitness across four pillars (Habits & Discipline, Savings & Preparedness, Investing & Wealth, Mindset & Wellbeing). It generates personalised insights — score, archetype, financial level, hidden blocker, wealth superpower, contradictions — and is designed as the **top-of-funnel lead-magnet** for MishMash Finserve. Output flows into webinars and the upcoming Personal Financial Application (PFA).

### Tech stack at a glance
- **Backend:** FastAPI (Python 3) + MongoDB + Motor (async)
- **Frontend:** React 19 (CRA) + TailwindCSS + Shadcn UI + framer-motion + recharts + html2canvas + jsPDF
- **Auth:** JWT cookie (admin only); end-users are anonymous lead submissions
- **Email:** Resend SDK (key NOT wired today → silently skipped, see §8)
- **AI:** None active. `emergentintegrations` library pre-installed for future LLM use
- **Hosting today:** Emergent preview platform. Backend supervisor-managed on 0.0.0.0:8001; frontend on 3000; all `/api/*` routes proxied via Kubernetes ingress
- **Versioned API:** `/api/v1/*` is a transparent alias of `/api/*` — frontend already on v1

### Status snapshot

| Surface | Status |
|---|---|
| Landing page | ✅ Live, all conversion-polish features active |
| 32-question Quiz | ✅ Live, with milestones, AI Coach explainers, randomised options |
| Results page (~1,727 lines) | ✅ Live, with reveal sequence, all viral hooks, trust signals |
| Couples flow | ✅ Live |
| Leaderboard | ✅ Live |
| Admin dashboard + CSV export | ✅ Live (admin login: `admin@fynfit.com` / `FynFit@2025`) |
| GDPR/DPDP consent + self-serve deletion | ✅ Live |
| Events/analytics log | ✅ Live (foundation for future funnel dashboards) |
| Email notifications (Resend) | ⚠️ **Mocked** — RESEND_API_KEY empty → silently skipped |
| 30-day re-assessment nudge | ⚠️ Scaffolded only, no dispatcher |
| HMAC webhook to PFA | ⚠️ Scaffolded only, no dispatcher |
| Hindi/regional i18n | ❌ Not built |
| Admin question-editor UI | ❌ Not built (questions are hardcoded) |

### Critical action items for production cutover (deployment vendor must address)
1. **Provision Resend API key** + sender email + lead-notification email → set 3 env vars (see §9). Without this, no emails leave the platform.
2. **Override admin credentials** via `ADMIN_EMAIL` + `ADMIN_PASSWORD` env vars. Default credentials must NOT go to production.
3. **JWT secret** — set `JWT_SECRET` env var to a strong random string. Default is dev-only.
4. **MongoDB connection** — `MONGO_URL` + `DB_NAME` must point at the production cluster (not the Emergent dev DB). Indexes auto-create on first startup.
5. **CORS** — review allowed origins in `server.py` before exposing on a custom domain.
6. **Domain** — Frontend uses `REACT_APP_BACKEND_URL` to call the API. Build-time env, rebuild required if it changes.
7. **Rate-limiting + WAF** — none built into the app. Recommend layering Cloudflare / similar at the ingress.

---

## 2 · Product Surface — User Journeys

### Journey A · Anonymous user (lead capture flow)
1. Land on `/` — sees hero, curiosity strip, live social proof (`77+ dossiers · 68/100 avg · +N this week`)
2. Tap **Reveal My Score** → `/quiz`
3. Enter name → section intros → 32 questions (8 per section) → milestone screens between sections → blurred score teaser
4. Profile capture: email, age bracket, profession, family status, challenges, marketing consent
5. Submit → 3-stage dramatic reveal (Analysing → Found N patterns → BOOM countup) → full Results page
6. Download Wrapped (4-slide PNG), Card, Story, PDF · Share via WhatsApp/X/LinkedIn/FB/Instagram
7. Optional: invite partner for Couple Compatibility · Visit `/leaderboard`

### Journey B · Admin (MishMash internal)
1. `/admin/login` — JWT cookie auth
2. `/admin/leads` — searchable table with 4 stat cards
3. `/admin/analytics` — charts: leads over time, score distribution, archetype pie, age + profession breakdown
4. CSV export at `/api/v1/admin/leads.csv` — entire lead corpus (excluding raw answers)

### Journey C · Returning user (retention foundation)
- Same email submitting again → upserts into `users` collection (one journey per email)
- Second assessment ≥7 days after the first → Results page shows **Score Delta card** (+/- points · trajectory)
- All assessments by same email share one `user_id` (foundation for future re-engagement)

---

## 3 · Features Built (full inventory)

### 3.1 · Landing page
- Hero hook: *"Your income doesn't determine your financial fitness. Your habits do."* (Caveat-script accent on "fitness")
- Rotating curiosity strip — 6 lines, 4.5s rotation, fade animation
- Live social-proof strip from `GET /api/v1/stats/public` (total assessments + avg score + this-week count)
- Four-pillar explanation cards
- "How it works" 3-step section
- Sample score preview card
- Sticky cookie banner (Accept / Essentials only)
- Footer: Privacy · Leaderboard · Admin

### 3.2 · Quiz flow
- 32 questions, 4 sections × 8 questions each
- Options randomly shuffled per session (anti-pattern-gaming)
- Per-question AI Coach explainer (32 pre-authored static notes, dismissible)
- 4 section intro screens setting the theme of each pillar
- Milestone "unlocked" screens between sections (1.7s, animated)
- Partial-reveal teaser after Q32 — blurred score, prompts profile/email to unlock
- Profile capture form: name, email, phone, age bracket, profession, family status, challenges, webinar opt-in
- DPDP (India) + GDPR (EU) consent checkboxes — privacy required, marketing optional
- Referral capture via `?ref=CODE` query param
- Couple invite handling via `?couple=ID` query param

### 3.3 · Results page (full feature set)
- **Score card** with Top X% trophy, Rarity badge, Confidence pill, Verdict + Archetype + Financial Level + progress bar
- **3-stage dramatic reveal** on first view (skipped on reload via sessionStorage)
- **Score Delta card** when prior assessment ≥7 days old
- **Next Best Action** — single highest-leverage move, prominent navy CTA
- **Viral trio** (Wealth Superpower, Hidden Wealth Blocker, Behavioural Contradictions)
- **Specific Observations** (up to 6 number-driven statements, sorted gap/watch/strength with colour bands)
- **Methodology card** (collapsed `<details>` with pillar weights + confidence breakdown)
- **7-pillar fitness rings** with per-pillar peer benchmarks ("Top X% · age 30-44")
- **Top 3 improvements** with Scenario Impact pills ("Fix this → overall +N pts")
- **Money Personality traits** + **Risk profile** + **Finance Age** card
- **Couple Compatibility** CTA + referral leaderboard preview
- **Re-assess in 30 days** journey reminder
- **Wrapped 4-slide download** (1080×1920 PNG each): Score · Personality · Actions · Insight Trifecta
- **Single Card** + **Story (9:16)** + **PDF** downloads
- **Share row**: WhatsApp (Dossier framing), X, LinkedIn, Facebook, Instagram (story image), Copy link

### 3.4 · Couples Compatibility
- `POST /api/v1/couples/start/:result_id` → couple_id
- Partner takes quiz with `?couple=ID`
- `GET /api/v1/couples/:id` returns side-by-side scores + compatibility analysis + archetype pair
- `/couples/:id` page: waiting state (with WhatsApp invite link) → comparison view (compatibility score + section gaps + joint verdict)

### 3.5 · Leaderboard
- `/leaderboard` — Top 20 fittest + Top inviters, anonymised first-name + last-initial

### 3.6 · Admin
- `/admin/login` — JWT cookie auth
- `/admin/leads` — search + 4 stat cards (total leads, avg score, top archetype, this-week count)
- `/admin/analytics` — recharts: leads over time, score distribution, archetype pie, age + profession lists
- `/api/v1/admin/leads.csv` — paginated CSV export

### 3.7 · Privacy / Compliance
- `/privacy` — plain-language DPDP 2023 + GDPR explainer
- Sticky cookie banner (Accept / Essentials only)
- `/api/v1/privacy/delete-request` — self-serve data erasure by email

### 3.8 · Foundational architecture (no visible UI, supports future features)
- **`/api/v1` namespace** — transparent alias of `/api/*` for future versioning
- **`users` collection** — one row per email; auto-upserts on every lead submission (skipped for admin emails)
- **Append-only `events` collection** with stable taxonomy (server-fired + client-fired whitelist)
- **5 scaffolded collections** (Pydantic models + indexes, no endpoints yet): `goals`, `streaks`, `check_ins`, `actions`, `notifications`
- **Referral tier** scaffold (free → bronze → silver → gold) on every result, no UI gating today
- **Financial Level** (calm/zen named, 6 tiers) on every result
- **Methodology disclosure** + **Confidence indicator** + **Specific Observations** rules-engine in `backend/server.py`

---

## 4 · Backend API Reference

All routes prefixed with `/api` (legacy) or `/api/v1` (preferred — frontend uses v1).

### Public
- `GET /quiz/questions` — randomised options + explainers + sections + profile options
- `POST /leads` — requires `consent_privacy=true`, returns `result_id`
- `GET /results/:id` — full result with percentile, friends, score delta, rarity, referral_tier
- `GET /leaderboard` — top fittest + top inviters
- `GET /stats/public` — landing-page live counters
- `POST /couples/start/:result_id` → couple_id
- `GET /couples/:id` — comparison data
- `POST /privacy/delete-request` — self-serve deletion
- `POST /events` — client-side event ingestion (whitelisted types only)

### Admin (JWT cookie)
- `POST /auth/login` · `POST /auth/logout` · `GET /auth/me`
- `GET /admin/leads` · `GET /admin/stats` · `GET /admin/analytics`
- `GET /admin/leads.csv`

---

## 5 · Configuration & Secrets Checklist

### Backend `.env` (file path: `/app/backend/.env`)

| Variable | Status today | Production action |
|---|---|---|
| `MONGO_URL` | ✅ Set (dev) | **Point at production MongoDB cluster** |
| `DB_NAME` | ✅ Set | Confirm name matches production cluster |
| `ADMIN_EMAIL` | Default `admin@fynfit.com` | **Override with your admin's real email** |
| `ADMIN_PASSWORD` | Default `FynFit@2025` | **Override with a strong production password** |
| `JWT_SECRET` | Dev default | **Override with a 32+ char random string** |
| `RESEND_API_KEY` | ❌ Empty | **Provision from Resend.com** |
| `SENDER_EMAIL` | ❌ Empty | **Verified Resend sending domain** |
| `LEAD_NOTIFICATION_EMAIL` | ❌ Empty | **Internal MishMash inbox for lead pings** |

### Frontend `.env` (file path: `/app/frontend/.env`)
- `REACT_APP_BACKEND_URL` — must be the public production URL of the backend. **Frontend must be rebuilt** if this changes.

### MongoDB collections (auto-created on first startup)
`leads` · `users` · `couples` · `events` · `goals` · `streaks` · `check_ins` · `actions` · `notifications`

All indexes are created idempotently on app startup — no manual DB setup required.

---

## 6 · Deployment Notes

### Local dev → production parity
- App is deployed today on the Emergent preview platform (Kubernetes, supervisor-managed processes).
- For production deployment to your own infra:
  - **Backend:** Python 3.11+, `pip install -r requirements.txt`, run via `uvicorn server:app --host 0.0.0.0 --port 8001`. Production should use gunicorn-uvicorn workers or supervisor.
  - **Frontend:** Node 18+, `yarn install && yarn build`. Serve `build/` as static files (Nginx/Cloudflare Pages/Vercel-style).
  - **Ingress:** All `/api/*` traffic must reach the FastAPI service. All other traffic serves the React SPA (with HTML5 history fallback to `index.html`).
- **Hot reload** is enabled in dev; supervisor restarts on `.env` changes only. Production should not hot-reload.

### Recommended production setup
- Mongo Atlas (managed) — minimum M10, replica set
- Cloudflare in front of the SPA + WAF + DDoS protection
- App backend behind a load balancer (currently single-instance is fine for <10k assessments/day)
- Daily MongoDB backups
- Sentry or similar for error monitoring (NOT wired today — see §7)

### Scaling notes
- The `events` collection grows unbounded — set a TTL index on `created_at` (e.g. 18 months) before launch if storage is a concern.
- Per-pillar benchmarks in `GET /results` do 7 sequential aggregations. Fine up to ~5,000 leads. Beyond that, swap to a single `$facet` aggregation or precompute nightly.
- The `friends` query (referral comparisons) is capped at 20 results. Increase only if needed.

---

## 7 · Known Issues / Cosmetic Carryovers

| Issue | Severity | Notes |
|---|---|---|
| Recharts console warnings (`width(-1)/height(-1)`) on fitness rings | Cosmetic only | Carry-over from iter_3/4/5. Functional output is correct. Can be silenced by giving the chart containers explicit `minHeight`. |
| No error monitoring wired | Operational gap | Add Sentry SDK before launch (1 hour). |
| No analytics dashboard for the `events` collection | Internal blindspot | Data is captured; UI to query it not built. |
| No keyboard-only accessibility audit | Accessibility gap | App works for keyboard users but no formal audit / ARIA pass. |
| No OG meta tags on Landing | SEO gap | Wrapped slides cover the *result* sharing case; the *Landing* shared link will use default OG. |
| No SEO sitemap | SEO gap | Single-page app; consider pre-rendering Landing for organic search. |

---

## 8 · Features Deferred (with rationale)

### Deferred — awaiting user kick-off or specific dependency

| Feature | Why deferred | What it needs |
|---|---|---|
| **Resend wiring & lead-notification emails** | API key not yet provisioned by client | RESEND_API_KEY + sender domain |
| **30-day re-assessment nudge dispatcher** | Same as above + scheduler not yet added | Resend wired + APScheduler or external cron |
| **HMAC webhook → PFA (MishMash Personal Financial Application)** | PFA not yet built | PFA endpoint URL + shared HMAC secret. Sender scaffold in place. |
| **WhatsApp delivery of dossier** | WhatsApp Business API account not provisioned | WABA vendor (Wati/Gupshup/AiSensei) credentials |
| **Admin question-editor UI** | Lower priority than user-facing features; non-trivial scope | Move 32 Qs from code → DB + build CRUD admin UI |
| **Admin scoring-weight editor** | Same as above | Convert pillar weights to DB-config + admin form |

### Deferred — explicitly out of v1 scope (per client direction)

| Feature | Why deferred |
|---|---|
| Hindi / regional i18n | Defer to post-launch — current audience is English-comfortable |
| Premium / paid tier (Blueprint PDF, AI Coach subscription) | Client direction: "don't monetise too early" |
| Corporate / B2B HR wellness tier | Future B2B opportunity, not v1 |
| Affiliate marketplace | Intentional — would compromise trust positioning |
| Testimonials section on Landing | Awaiting real user quotes from client |
| Friend leaderboard with names | Privacy-first design choice |
| Future-You wealth projection simulator | Requires income/expense inputs not currently captured |
| Streaks / weekly pulse / monthly check-ins UI | Backend collections scaffolded; UI deferred until retention loop validated |
| Public Archetype landing pages (SEO) | Compounding asset, but not v1 |
| Annual State of Indian Financial Fitness report | Annual content artefact — first edition planned for end of FY26 |

### Refactor debt (cosmetic — not blocking launch)
- `Results.jsx` is ~1,727 lines. Strong candidate to extract into `/components/results/` (RarityBadge, FinancialLevelCard, ScoreDeltaCard, NextBestActionCard, WealthSuperpowerCard, WealthBlockerCard, ContradictionsCard, MethodologyCard, WrappedSlide1–4, ShareRow, RevealSequence).
- `server.py` is ~2,290 lines. Split into `/backend/scoring/`, `/backend/routes/`, `/backend/models/`, `/backend/auth/`.
- `Quiz.jsx` is ~700 lines. Could be split into 5 step components.

---

## 9 · Areas of Improvement (recommended for production)

### Must-do before launch
1. Set all production secrets (§5)
2. Add error monitoring (Sentry or equivalent)
3. Confirm CORS allowed origins match the production domain
4. Add a `robots.txt` and `sitemap.xml`
5. Add an `events` TTL index if storage budget is tight

### Should-do within 30 days of launch
6. Wire Resend + lead-notification email (highest-ROI dormant feature)
7. Add WhatsApp Business API for dossier delivery (India: WhatsApp open rate >90%)
8. Wire the FFT → PFA HMAC webhook handoff
9. Build the funnel-analytics dashboard on top of the existing `events` collection
10. Refactor `Results.jsx` into `/components/results/` before adding new features

### Nice-to-haves (no urgency)
11. Hindi i18n
12. Admin question + weights editor
13. Public Archetype SEO landing pages
14. AI Coach (real-time LLM-generated personalised explanations per question via `emergentintegrations` + Universal Key)
15. Adaptive quiz flow (branching based on early answers)

---

## 10 · Testing Artifacts

- `/app/backend/tests/test_trust_pass.py` — 13 assertions
- `/app/backend/tests/test_retention_pass.py` — 9 assertions
- `/app/backend/tests/test_viral_hooks_pass.py` — 12 assertions
- **Total backend regression suite: 34 assertions, all passing as of iteration 5**
- Run command: `export REACT_APP_BACKEND_URL=<frontend_env_value> && pytest backend/tests/ --asyncio-mode=auto`
- Test reports: `/app/test_reports/iteration_1.json` through `iteration_5.json`
- Test credentials: `/app/memory/test_credentials.md`

---

## 11 · Product Documentation

- **PRD:** `/app/memory/PRD.md` — full chronological build log with every feature pass
- **This handover doc:** `/app/HANDOVER.md`
- **Test credentials:** `/app/memory/test_credentials.md`

---

## 12 · Sign-off Checklist for Deployment Vendor

Before accepting the handover, the deployment vendor should confirm:

- [ ] Backend environment provisioned (Python 3.11+, MongoDB connection live)
- [ ] Frontend build artefact generated with production `REACT_APP_BACKEND_URL`
- [ ] All 7 backend env vars set (§5)
- [ ] Admin login works against production credentials (NOT defaults)
- [ ] Test lead submission round-trip works end-to-end on production URLs
- [ ] CSV export downloads cleanly
- [ ] Cookie banner appears and accepts/rejects correctly
- [ ] Privacy deletion endpoint works
- [ ] Wrapped 4-slide PNG download works
- [ ] Couple flow works (test with two distinct browsers)
- [ ] MongoDB indexes auto-created (check on app startup logs)
- [ ] Error monitoring sees a synthetic error
- [ ] Backup strategy documented for MongoDB
- [ ] Domain + DNS + TLS configured
- [ ] CDN / WAF in front of frontend
- [ ] Sign-off owner at MishMash confirmed

---

**End of document.** For any clarifying questions during deployment, the active product context lives in `/app/memory/PRD.md` and the test report history in `/app/test_reports/`. The codebase is the source of truth for behavioural details not covered here.
