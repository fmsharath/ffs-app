# RC-1 Production Feedback Log

**Purpose:** the single write-only place where every real-world production observation goes during the launch freeze. Anything logged here is deferred to post-freeze planning — no code changes based on this file until the freeze lifts.

**Freeze policy (2026-07-24):** RC-1 is feature-complete. Do NOT begin RC-2, Financial Age Confidence, FLN, Archetypes, Timeline, CRM integrations, or additional UX enhancements until real production analytics and user feedback are captured HERE.

**How to use this file:**
1. Every incoming request or observation → append to the right section.
2. Never delete an entry — mark it `[deferred]`, `[resolved-post-freeze]`, or `[dismissed]`.
3. At T+48h, count entries per section — that's the input to the next roadmap.

---

## 1. Deploy record

Fill in once, immediately after the T+1h step in `RC1_DEPLOYMENT_RUNBOOK.md`.

```
Tag deployed:          ffq-v3-rc1
Deployed at (UTC):     ____________
Deployer:              ____________
Rollback tag ready:    ____________
Env vars set:          __ / 13
Resend domain:         ____________
SPF verified:          [ ]
DKIM verified:         [ ]
DMARC verified (p=none): [ ]
Post-deploy smoke:     PASS / FAIL (details: ____________)
Reminder deliverability test: PASS / FAIL (details: ____________)
Sentry backend receiving: [ ]
Sentry frontend receiving: [ ]
```

## 2. Daily digest blocks

Paste the digest template from `RC1_48HR_MONITORING.md §4` here twice — at T+24h and T+48h.

### T+24h digest
```
(paste and fill)
```

### T+48h digest
```
(paste and fill)
```

---

## 3. User feedback — verbatim

Every real-user comment (in-product, email, DM, call notes) goes here, VERBATIM. Never paraphrase — future planning depends on the original wording.

| # | UTC | Channel | Persona (owner / advisor / unclear) | Verbatim | Log-status |
|---|---|---|---|---|---|
| 1 |  |  |  |  |  |

---

## 4. Bug reports observed (do NOT patch during freeze unless P0)

P0 = integrity, data-loss, security, deliverability collapse, boot failure, non-determinism.
Anything else → `[deferred]`.

| # | UTC | Severity (P0/P1/P2/P3) | Endpoint / page | Symptom | Reproduce? | Log-status |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |

---

## 5. Feature requests received (all deferred by default)

| # | UTC | Source | Request (verbatim) | Adjacent to roadmap item? | Log-status |
|---|---|---|---|---|---|
| 1 |  |  |  |  | `[deferred]` |

---

## 6. Copy / UX polish observations (defer to post-freeze RC-1.2)

| # | UTC | Where (data-testid / page) | Observation | Effort estimate | Log-status |
|---|---|---|---|---|---|
| 1 |  |  |  |  | `[deferred]` |

---

## 7. Analytics anomalies

Anything from `/api/v3/admin/analytics/summary` that looks off — spike, cliff, zero, unexpected split.

| # | UTC | Metric | Observed value | Expected range | Hypothesis | Log-status |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |

---

## 8. Integrity + deliverability incidents

Any single occurrence of the following → escalate per `RC1_48HR_MONITORING.md §5`:
- `canonical_outputs_integrity_violation > 0`
- Reminder Gmail SPF / DKIM / DMARC fail
- Any 5xx storm > 1%
- Admin surface responding without a valid bearer

| # | UTC | Signal | Value observed | Immediate action | Root cause | Resolution |
|---|---|---|---|---|---|---|
| 1 |  |  |  |  |  |  |

---

## 9. Freeze exit decision (post T+48h)

Once §6 of `RC1_48HR_MONITORING.md` all check green, log the decision here.

```
Exit assessed at (UTC): ____________
All 6 exit conditions met: [ ]
Extend by 24h: [ ]  (reason: ____________)
Freeze status:  ACTIVE / LIFTED
```

## 10. Top-of-queue for post-freeze planning

DO NOT plan RC-2 / Sprint 5 activation / new features until §3-§7 above have real content. This section is written LAST, driven by the data above.

```
Highest-signal feedback (top 3, from §3):
  1. 
  2. 
  3. 

Highest-severity bugs (from §4, non-P0):
  1. 
  2. 

Highest-frequency requests (from §5):
  1. 
  2. 

Copy / UX quick wins (from §6, ≤ 30 min each):
  1. 
  2. 

Recommended next unit of work:
  ____________
```
