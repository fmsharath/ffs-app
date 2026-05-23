# FynFit — Financial Fitness Lead Magnet

## Problem
Lead-magnet quiz: 32 questions across 4 sections (Habits & Discipline, Savings & Preparedness, Investing & Wealth, Mindset & Wellbeing). Score 0-100, gamified results with archetype, risk profile, top-3 actions, percentile, viral share, referral leaderboard.

## Stack
FastAPI + React (CRA) + MongoDB. Resend for lead-notification emails. JWT cookie auth for admin. jsPDF + html2canvas for downloadable artifacts.

## Implemented (Dec 2025)
- Landing (/) — hero, 4 pillars, how-it-works, share section, final CTA
- Quiz (/quiz) — name → 4 section intros → 32 questions → profile form → submit. Accepts `?ref=CODE` for referral tracking
- Results (/results/:id):
  - Score card (square) with score/verdict/archetype + 4 mini-stats + "Top X%" badge
  - Archetype card (1 of 6 derived from scores) + Risk profile gauge (Conservative/Balanced/Aggressive)
  - **Radar chart** of 4 section scores + radial gauges per section
  - **Top 3 improvements** with prescriptive actions per question (32-entry action map)
  - Download buttons: **Card PNG**, **Story PNG (9:16 for Instagram)**, **PDF report** (multi-page with cover, score, archetype, risk, breakdown, top-3)
  - Share buttons: WhatsApp, X/Twitter, LinkedIn, Facebook, Instagram (triggers Story download), Copy link
  - Referral link with unique 8-char code + invite count + friend comparison list
- Leaderboard (/leaderboard) — Top 20 by score + Top inviters by referral count, anonymised
- Admin (/admin/login + /admin/leads) — JWT cookie auth, leads table with profile fields, search, stats
- Backend endpoints:
  - GET /api/quiz/questions, POST /api/leads (returns referral code), GET /api/results/:id (with percentile + friends)
  - GET /api/leaderboard
  - POST /api/auth/login, /logout, /me, GET /api/admin/leads, /stats

## Scoring rules
- Each section weighted **equally** (overall = avg of 4 section %)
- Section % = sum(chosen) / sum(max) per section
- Max scores variable (5 or 6 per Q) preserved exactly as user's Google Sheet

## Config / Credentials
- Admin: admin@fynfit.com / FynFit@2025 (env-driven, seeded on startup)
- Resend: env vars RESEND_API_KEY, SENDER_EMAIL, LEAD_NOTIFICATION_EMAIL (empty by default → emails skipped without error)
- MongoDB collections: `leads` (id, name, email, phone, age_bracket, profession, family_status, challenges, webinar_optin, referral_code, referred_by, answers, result, created_at), `users` (admin)

## Backlog
- P1: Resend API key + verified sender domain to enable lead emails
- P1: Replace placeholder logo + colors with your brand
- P2: Friend comparison view on `/results/:id` could show "your score vs friend's per category"
- P2: Email lead with their PDF attached on submission
- P2: Limit leaderboard to ages/professions filter
- P2: Weekly leaderboard reset / season system
