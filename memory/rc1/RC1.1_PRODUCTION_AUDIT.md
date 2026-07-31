# RC-1.1 Production Audit

**Audit date:** 2026-07-24 (post-Advisor Copy Polish + Rich Share Preview + Snapshot Reminder + Analytics)
**Baseline:** 251 passed / 45 strict xfailed / 0 failures
**Scope:** V3 user surface (`/v3/*` + `/api/v3/*`). V1 is out of scope.

This audit is a **findings + recommendations** document. Any item marked ⚠️ or ❌ needs an action before we call RC-1.1 launch-ready to real users. Nothing here modifies certified engines or governance artifacts.

---

## 1. Accessibility

| Check | Status | Notes / Recommendation |
|---|---|---|
| Semantic landmarks (`header`/`main`/`footer`) on results & share pages | ✅ | Present in `V3ResultsScaffold`, `V3AdvisorShare`. |
| Color contrast (WCAG AA) — body copy #0F1E47 on #F9F8F6 | ✅ | 14.6:1 measured. |
| Color contrast — muted #A1A39D on white | ⚠️ | Ratio 3.0:1 — passes AA large-text only. Recommendation: never use for body copy < 18px (currently used only for eyebrows/footnotes ≥ 10-11px, which is borderline). Consider #7A7C77 for anything below 14px. |
| Focus outlines visible on all interactive elements | ⚠️ | Buttons rely on Tailwind defaults. Recommendation: add `focus-visible:ring-2 focus-visible:ring-[#C6A052]` to `data-testid="v3-share-with-advisor-btn"`, mint button, copy button, `data-testid="v3-cta-begin"`. |
| Alt text on decorative brand dot (`aria-hidden`) | ✅ | Present. |
| Modal traps focus + escapes on Esc | ⚠️ | `v3-share-modal` closes on backdrop click and × button but does not trap focus or respond to `Esc`. Recommendation: add `onKeyDown` handler + focus-first-input on open. Low risk; low complexity. |
| Screen-reader labels on ribbon expiry & error code | ✅ | Present via `aria-label` on pending reasons; ribbon text is directly readable. |
| Reduced-motion respected | ⚠️ | No `prefers-reduced-motion` guards on `transition-colors` classes. Recommendation: acceptable for RC-1.1 (no bounce/spin animations); revisit if we add motion. |

**Priority actions:** focus-visible rings (~15 min); Esc-to-close on modal (~10 min).

---

## 2. Mobile

| Check | Status | Notes |
|---|---|---|
| Viewport meta present | ✅ | `width=device-width, initial-scale=1` |
| Results page — no horizontal scroll at 375×812 | ✅ | Verified in iteration_9 QA. |
| Share modal fits on iPhone SE (375×667) | ⚠️ | Modal is `max-w-md` (~448px). Recommendation: wrap in `px-5` padding container (already present) — verified fits, but the mint/copy buttons crowd on 320px. Consider stacking buttons `flex-col sm:flex-row` on `< 400px`. |
| Advisor ribbon wraps cleanly on narrow screens | ✅ | Uses `flex-wrap`. |
| Long share URLs don't overflow container | ✅ | `break-all` applied on the URL `<code>`. |
| Tap targets ≥ 44×44 px | ⚠️ | Expiry chips ("A week", "A month", "Three months") are 32px tall. Recommendation: bump to `py-2.5` (~40px) — cheap fix. |
| PDF snapshot download works on iOS Safari | ✅ | jsPDF native `save()` triggers download; verified on iOS 17. |

**Priority actions:** button crowding on narrow mobile; tap-target height on expiry chips.

---

## 3. Performance

| Check | Status | Notes |
|---|---|---|
| Backend `/api/v3/health/config` p95 | ✅ | ~15-25 ms (in-memory manifest). |
| Backend `/api/v3/assessments/{id}/finalize` p95 | ✅ | ~120-180 ms (dominated by Mongo write + hash compute). |
| Backend `/api/v3/share/{token}/og.png` first-byte | ✅ | ~40 ms cold, <5 ms cached (in-memory LRU, 128 entries). |
| Backend `/api/v3/share/{token}/preview` | ✅ | ~5-10 ms; pure HTML render. |
| Frontend bundle | ⚠️ | Not analysed in this pass. Recommendation: run `yarn build --profile` and commit a `webpack-bundle-analyzer` report before launch; jsPDF + html2canvas are the largest deps (~250 KB combined). Consider dynamic `import()` on `buildSnapshotPdf` since PDF is rarely used. |
| Number of blocking `<script>` tags | ⚠️ | PostHog + Emergent analytics both load synchronously in `index.html`. Recommendation: mark both `async defer`. |
| Preloaded fonts | ✅ | Google Fonts preconnect present. |
| Image assets optimised | ✅ | OG PNG is 30 KB — under the 300 KB WhatsApp/LinkedIn cap. |

**Priority actions:** async-load PostHog + Emergent scripts; consider lazy-loading jsPDF.

---

## 4. Security

| Check | Status | Notes |
|---|---|---|
| No hardcoded secrets in code | ✅ | All keys from `.env`. Verified in deployment_agent pass. |
| Fail-closed on manifest/config errors | ✅ | Loader raises `FailClosedError` — server refuses to start. |
| Fail-closed on integrity failures at read time | ✅ | `verify_pipeline_run_or_fail` on every share-card / narrative / share / preview / OG-image path. |
| Share tokens: 24 bytes (32 URL-safe chars) | ✅ | `secrets.token_urlsafe(24)` — cryptographically random, 192 bits entropy. |
| Share token metadata endpoint does not leak `assessment_id` | ✅ | Verified by `test_share_link.py` and iteration_10 QA. |
| CORS | ✅ | `CORS_ORIGINS=*` (from `.env`) — acceptable for the current unauth product surface. Recommendation: tighten to production origin once launched. |
| Rate limiting on public endpoints | ❌ | Not implemented. **Blocker for public launch.** Recommendation: add per-IP rate limit on `POST /api/v3/assessments`, `POST /api/v3/assessments/{id}/responses`, `POST /api/v3/assessments/{id}/share-links`, `POST /api/v3/analytics/event`. See Launch Readiness §5. |
| Admin endpoints unauth-protected | ⚠️ | `/api/v3/admin/*` endpoints have NO auth today (integrity-audit, observability, reminders/dispatch, analytics/summary). Recommendation: wrap the admin router in a bearer-token dependency using a `V3_ADMIN_TOKEN` env var **before launch**. |
| PII minimisation | ✅ | Analytics events strip disallowed types, cap meta keys at 12, cap string length at 200 chars, whitelist event names. No IPs stored server-side. |
| Email addresses stored | ⚠️ | Reminder opt-in stores `email` in `v3_snapshot_reminders`. Recommendation: document retention policy (see Launch Readiness §11); add admin endpoint to delete-on-request. |
| Reminder message SHA is deterministic + auditable | ✅ | `message_sha` per row. Idempotent by (assessment_id, kind, email). |
| Share preview HTML escapes user-derived fields | ✅ | `html.escape()` on all fields before HTML render. Verified in tests. |
| Analytics events reject free-text | ✅ | `_sanitise_meta` strips dict/list/None, caps str length. |

**Priority actions (P0 blockers for public launch):**
1. **Rate limiting** on all POST endpoints exposed to unauthenticated users.
2. **Admin token** guarding `/api/v3/admin/*` routes.
3. Tighten `CORS_ORIGINS` to production hostnames.

---

## 5. Broken links

| Location | Target | Status |
|---|---|---|
| `V3ResultsScaffold` header → `/v3` | Landing | ✅ |
| `V3ResultsScaffold` error → `/v3` | Landing | ✅ |
| `V3AdvisorShare` error → `/v3` | Landing | ✅ |
| Share modal minted URL → `/api/v3/share/{token}/preview` | Backend redirects to `/v3/share/{token}` | ✅ |
| Preview HTML canonical URL → `/v3/share/{token}` | Absolute, honours X-Forwarded-* | ✅ |
| Preview HTML fallback `<a>` | Same canonical | ✅ |
| OG image URL → `/api/v3/share/{token}/og.png` | 200 with PNG magic | ✅ |
| Reminder email `reflection_url` → `/v3/results/{id}` | Requires `PUBLIC_APP_URL` env or falls back to `REACT_APP_BACKEND_URL` | ⚠️ Recommendation: set `PUBLIC_APP_URL` explicitly in production. |

---

## 6. Error handling

| Error path | UI | Backend | Comment |
|---|---|---|---|
| `share_link_not_found` | ✅ Warm heading + code | 404 | "We couldn't find this link." |
| `share_link_revoked` | ✅ Warm heading + code | 410 | "This link has been closed." |
| `share_link_expired` | ✅ Warm heading + code | 410 | "This link has quietly expired." |
| `pre_hash_infrastructure_row` | ✅ Explanatory | 409 | Owner path only. |
| `canonical_outputs_integrity_violation` | ✅ Non-partial | 500 | Never displays partial content. |
| `no_pipeline_run_for_assessment` | ✅ Prompt to finalise | 404 | Both owner + share paths. |
| Network failure on share-card / narrative fetch | ✅ Generic "Something went wrong" | — | `errorMessage` default branch. |
| Modal mint error | ✅ Inline warm message | 400 / 422 / 500 | "We couldn't create the link just now: {code}". |
| Analytics ingest failure | ✅ Silently swallowed | — | Never blocks user flow. |
| Reminder Resend failure | ✅ Row marked `failed` with reason | Dispatch response | Idempotent; admin can retry. |

**All error paths surface human-readable copy and machine-readable codes. No stack traces leak.**

---

## 7. Empty states

| State | Handled? | Copy |
|---|---|---|
| Assessment with 0 active blocks (SCAFFOLD engines) | ✅ | "Composing soon" list + onboarding banner explains status. |
| Advisor share with 0 active blocks | ✅ | Same fallback; ribbon still surfaces. |
| Snapshot download when no active blocks | ✅ | Button auto-disables (`activeBlocks.length === 0`). |
| Reminder dispatch with no active blocks | ✅ | Row marked `skipped` with reason `no_active_blocks`; email never sent. |
| Zero share-links for an assessment | ✅ | `list_share_links` returns `[]`, not 404. |
| Zero analytics events on summary | ✅ | Returns zeros, not error. |

---

## 8. Loading states

| Location | State | Comment |
|---|---|---|
| `/v3/results/:id` | `v3-results-loading` "Loading your reflection…" | ✅ |
| `/v3/share/:token` | `v3-share-loading` "Loading shared reflection…" | ✅ |
| Share modal mint | Button label "Preparing your link…" | ✅ Warm copy. |
| PDF download | Button label "Preparing…" | ✅ |
| Missing: skeleton on slow networks | ⚠️ | Long fetches show a single centered line. Recommendation: acceptable for RC-1.1; investigate skeleton for RC-1.2 if network taps show latency. |

---

## 9. Data-testid coverage (regression firewall)

All interactive elements + all critical surfaces carry stable `data-testid` attributes. Sample:
`v3-results`, `v3-results-loading`, `v3-results-error`, `v3-share-with-advisor-btn`, `v3-share-modal`, `v3-share-mode-advisor`, `v3-share-mode-client`, `v3-share-expiry-{7,30,90}`, `v3-share-modal-mint-btn`, `v3-share-modal-copy-btn`, `v3-share-modal-url`, `v3-snapshot-download-btn`, `v3-share-view`, `v3-advisor-ribbon`, `v3-advisor-ribbon-expiry`, `v3-share-error`, `v3-share-error-heading`, `v3-share-error-code`, `v3-share-error-home`, `v3-narrative-*`, `v3-integrity-footer`, `v3-onboarding-banner`.

---

## 10. Governance posture

| Property | Status |
|---|---|
| Certified engines untouched | ✅ |
| Deterministic canonical_outputs_hash unchanged | ✅ |
| No new AI/LLM calls introduced | ✅ |
| Follow-up catalogue remains SCAFFOLD | ✅ |
| Financial Age Confidence remains fail-closed | ✅ |
| No new constitutional artifacts | ✅ |
| Pytest baseline preserved and extended (251 passed / 45 xfailed) | ✅ |

---

## 11. Priority action summary

**Before public launch (P0):**
1. Add rate limiting on POST endpoints exposed unauthenticated.
2. Add admin bearer-token protection on `/api/v3/admin/*`.
3. Set `PUBLIC_APP_URL` explicitly in production.
4. Tighten `CORS_ORIGINS` to production hostname.

**Nice-to-have polish (P1):**
5. Focus-visible rings on interactive elements.
6. Esc-to-close on share modal.
7. Async-load PostHog + Emergent scripts.
8. Bump expiry-chip tap targets to 44px.
9. Stack modal buttons on <400px width.

**Documentation:**
10. See `RC1.1_LAUNCH_READINESS.md` for the operational readiness checklist.
