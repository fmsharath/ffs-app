# RC-1 · 48-Hour Post-Launch Monitoring Runbook

**Purpose:** the two-day window immediately after RC-1 goes live. Watch, don't build. Every observation feeds `RC1_FEEDBACK_LOG.md`; nothing on this list justifies new feature work until the window closes.

**Prerequisite:** `RC1_DEPLOYMENT_RUNBOOK.md` completed cleanly, including the T+5m smoke gates.

**Scope discipline (per user directive · 2026-07-24):**
> No RC-2. No Financial Age Confidence. No FLN. No Archetypes. No Timeline. No CRM integrations. No UX enhancements. Real analytics and user feedback FIRST, then decide.

---

## 1. What "healthy" looks like (24h + 48h checkpoints)

Sample these once at T+24h and once at T+48h. Record numbers in `RC1_FEEDBACK_LOG.md`.

```bash
API=https://<production-domain>
ADMIN=<V3_ADMIN_TOKEN>
AUTH="Authorization: Bearer $ADMIN"

# --- Boot + integrity ---
curl -sf "$API/api/v3/health/config" | jq -r '.status,.constitution_version'
#   healthy: ok, 2.0.0-v3

curl -sf -H "$AUTH" "$API/api/v3/admin/integrity-audit" | jq '.counts'
#   healthy: canonical_outputs_integrity_violation == 0

# --- Traffic pulse (analytics summary) ---
curl -sf -H "$AUTH" "$API/api/v3/admin/analytics/summary?since_days=2" | jq
#   watch: counts.questionnaire_started, counts.questionnaire_completed,
#          completions (finished), device_split, avg_completion_seconds

# --- Reminder queue health ---
curl -sf -H "$AUTH" "$API/api/v3/admin/reminders/pending" | jq
#   healthy: counts.sent grows, counts.failed stays near zero
```

---

## 2. Alarm thresholds (set these in Sentry / your alerting)

| Signal | Warn | Page |
|---|---|---|
| `canonical_outputs_integrity_violation` count | **any > 0** | **any > 0** |
| Backend 5xx rate (5-min window) | > 0.5% | > 1% |
| Frontend uncaught errors (Sentry, 5-min window) | > 10 events / 100 sessions | > 30 events / 100 sessions |
| Reminder `failed` rate (per dispatch run) | > 5% | > 10% |
| Rate-limit 429 rate on `POST /api/v3/assessments` | > 2% of all requests | > 5% |
| Rate-limit 429 rate on `POST /api/v3/assessments/{id}/responses` | > 0.5% | > 2% |
| Median assessment completion time | drops below 90s (spam?) OR climbs above 15 min (drop-off?) | — |
| Question abandonment rate (analytics summary) | > 40% of started | > 60% |

**Any "page" trigger → escalate immediately.** For integrity_violation, invoke `RC1_ROLLBACK_GUIDE.md`.

---

## 3. Hourly checks (both days)

- [ ] Backend log tail: no `INVARIANT_FAILED:` / `ENV_VALIDATION_FAILED:` / stack traces.
- [ ] Frontend Sentry inbox: triage new issues. Do NOT ship fixes during the freeze — record and defer.
- [ ] Resend dashboard: bounce rate < 2%, complaint rate < 0.1%.
- [ ] `/api/v3/admin/observability` counter deltas: no counter stuck at 0 when traffic is present.

## 4. Daily digest (T+24h and T+48h)

Copy this block into `RC1_FEEDBACK_LOG.md` twice — once at each checkpoint.

```markdown
### RC-1 daily digest · YYYY-MM-DD HH:MM UTC
Traffic
- questionnaire_started:   ___
- questionnaire_completed: ___
- completion rate:         ___% (completed / started)
- avg_completion_seconds:  ___
- device split:            mobile ___ / desktop ___ / tablet ___
- return_visit:            ___

Advisor Handoff
- advisor_link_created:    ___
- advisor_link_opened:     ___
- open rate:               ___% (opened / created)

Downloads + reminders
- pdf_downloaded:          ___
- reminders scheduled:     ___
- reminders sent:          ___
- reminders skipped:       ___ (breakdown: resend_not_configured=__ dry_run=__ no_active_blocks=__)
- reminders failed:        ___

Errors
- backend 5xx count:       ___
- frontend Sentry events:  ___
- integrity_violation:     ___ (MUST be 0)
- rate-limit 429 total:    ___

Deliverability
- Gmail SPF/DKIM/DMARC:    all pass? ___
- bounce rate:             ___%
- complaint rate:          ___%
```

---

## 5. Freeze enforcement checklist

Anything below fires? DON'T change code. Record and defer to post-freeze planning.

- [ ] User asks for a copy tweak → log in feedback file; batch for post-freeze.
- [ ] Someone spots a visual bug → screenshot, log, defer unless it's an integrity/security issue.
- [ ] A pending block gets requested → resist. Confirm scaffold is intact; do NOT activate.
- [ ] CRM / advisor onboarding request lands → log; RC-1 is feature-frozen.
- [ ] "Wouldn't it be nice if…" from any stakeholder → log; wait for real analytics.

**Only these justify an emergency patch during the freeze:**
- Integrity envelope violation (`canonical_outputs_integrity_violation > 0`)
- Data-loss risk (Mongo corruption, backup failure)
- Security regression (admin surface exposed, share tokens leaking)
- Deliverability collapse (bounce rate > 10%)
- Boot invariant failing under real traffic
- Certified engine behaving non-deterministically

Anything else waits.

---

## 6. Exit conditions (declaring the window closed)

At T+48h, the window closes if:

- [ ] Zero integrity violations across the two days.
- [ ] Backend 5xx rate stayed under warn threshold.
- [ ] Frontend Sentry noise stayed under warn threshold.
- [ ] Reminder deliverability stayed clean (SPF/DKIM/DMARC pass on every sample).
- [ ] At least one full lifecycle (start → finalize → share → open → PDF → reminder) observed in real traffic.
- [ ] Both daily digest blocks are complete in `RC1_FEEDBACK_LOG.md`.

Once these six are checked, the RC-1 launch is "landed." Post-freeze planning begins with the data from `RC1_FEEDBACK_LOG.md`, not with a pre-written roadmap.

If any exit condition is unmet, extend the window by 24h and re-check.
