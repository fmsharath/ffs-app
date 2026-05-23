# FynFit — Financial Fitness Lead Magnet

## Problem
Lead-magnet quiz: 32 questions across 4 sections (Habits & Discipline, Savings & Preparedness, Investing & Wealth, Mindset & Wellbeing). Score 0-100, sub-scores per section, personalised tips, viral social share, admin leads dashboard.

## Stack
FastAPI + React (CRA) + MongoDB. Resend for lead-notification emails. JWT cookie auth for admin.

## Implemented (Dec 2025)
- Landing page (/) — hero, 4 pillars, how-it-works, share section, final CTA, footer
- Quiz flow (/quiz): name → 4 section intros → 32 questions (auto-advance) → profile form (email, phone, age, profession, family status, multi-select challenges, webinar opt-in) → submit
- Results (/results/:id): shareable score card with overall %, verdict, 4 radial sub-score charts with tips, share buttons (WhatsApp/X/LinkedIn/Facebook), copy link, downloadable PNG card via html2canvas
- Admin (/admin/login + /admin/leads): JWT cookie auth, leads table, search, total + avg-score stats
- Backend: GET /api/quiz/questions, POST /api/leads, GET /api/results/:id, POST /api/auth/login, /logout, /me, GET /api/admin/leads, /stats
- Questions and scoring sourced verbatim from user's Google Sheet (32 Qs, variable max scores 5/6, some neg/zero outliers preserved)

## Config / Credentials
- Admin: admin@fynfit.com / FynFit@2025 (env-driven, seeded on startup)
- Resend: env vars RESEND_API_KEY, SENDER_EMAIL, LEAD_NOTIFICATION_EMAIL (empty by default → emails skipped without error)
- MongoDB: leads, users collections

## Backlog
- P1: Provide real Resend API key + verified sender domain to enable lead emails
- P1: Replace placeholder logo with brand logo, swap colors if brand differs
- P2: Open-graph image generation per result for richer social previews
- P2: CSV export of leads from admin dashboard
- P2: Lead nurture email sequence (post-quiz drip)
- P2: A/B test landing hero copy
