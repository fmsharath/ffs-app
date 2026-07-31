# RC-1 Release Tag

**Tag:** `ffq-v3-rc1`
**Frozen:** 2026-06-16
**Status:** IMMUTABLE — future work branches from this tag rather than mutating it.

## Composition

| Layer | Version |
|---|---|
| AINC engine | `0.1.0-scaffold` |
| Runtime hash version | `1.0.0` |
| Sprint 3 pipeline | `1.0.0` |
| `readiness_composite_rule_v1` artifact | `1.0.0` — SHA `301f66ace5fd657cd658b8884381582dbed99d4ac8ccbf7c4ee897dfbe1d7ff9` |
| Manifest schema | `1.0.0` |
| Constitution | `2.0` |
| GVD | `1.0.0` (50 CVCs) |

## Certified content

- **4 active narrative blocks:** `overall_score`, `financial_age`, `pillar_strengths`, `behavioural_readiness`.
- **4 pending narrative blocks** (governance-blocked, truthful diagnostics): `opening_identity`, `age_confidence`, `primary_fln`, `growth_edges`.
- **Sprint 5 engines active:** `behavioural_readiness` only.
- **Sprint 5 engines stub:** `financial_identity`, `primary_fln`, `archetype`, `financial_age_confidence`.

## Test baseline (locked)

`204 passed / 38 strict xfailed`. Both numbers must remain exact on every RC-1 deployment.

## What is frozen

Every file under:
- `backend/v3/**`
- `frontend/src/v3/**`
- `backend/v3/config/*.json` (manifest + artifacts)
- `memory/readiness_composite_rule_v1.activation_spot_audit.md`
- `scripts/readiness_composite_rule_v1_generate.py`

Post-RC-1 work MUST land on a branch off `ffq-v3-rc1`. Emergency hotfixes ship as `ffq-v3-rc1.1`, `rc1.2`, … with the same immutability rule.

## Branching for RC-2

```
git checkout ffq-v3-rc1
git checkout -b feature/rc2-<engine-name>
# author change → PR → merge → tag ffq-v3-rc2 when Sprint 5 next engine activates
```
