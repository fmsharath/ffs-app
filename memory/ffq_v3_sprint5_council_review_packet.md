# FFQ-DESIGN-V3 Sprint 5 — Architecture Council Review Packet

**Purpose:** Decisions needed to unblock the 5 Sprint 5 engines. One page. Decisions only — see individual spec drafts for full context.

---

## Identity engine (3 decisions)

| # | Decision needed | Proposal | Alternatives | Recommendation | Impact if changed |
|---|---|---|---|---|---|
| **1** | Identity input surface | `Primary FLN id + ATTR bands` | (a) FLN-only · (b) FLN + ATTR + fired contradictions + archetype evidence | **FLN + ATTR bands** (matches DIMM Section 7) | Wider input surface ⇒ rule table grows multiplicatively |
| **2** | Identity confidence derivation | `f(matching-atom strength)` | (a) snapshot evidence-quality (`valid_pillar_ratio`) · (b) hybrid | **Matching-atom strength** | (a) makes confidence orthogonal to Identity content — easier to reason about, harder to tune |
| **3** | Confidence rule location | Inline inside `fln_identity_mapping_v1.json` | Separate `identity_confidence_rule_v1.json` artifact | **Inline** (one artifact, one freeze) | Separating costs 1 extra governance cycle per change |

---

## Primary FLN engine (3 decisions)

| # | Decision needed | Proposal | Alternatives | Recommendation | Impact if changed |
|---|---|---|---|---|---|
| **4** | Reflection-gap matching | **Ordered top-3** (severity-ranked positions matter) | Unordered set (positions ignored) | **Ordered top-3** — preserves the "primary recognition" semantic | Unordered ⇒ same FLN for different gap rankings; weakens recognition |
| **5** | No-reflection-gaps fallback | `executable: false, reason: "no_reflection_gaps_fired"` | Default FLN like `FLN_BASELINE` | **Fail-closed** (no default) | Default FLN means user sees a narrative even when no signal — violates "no inferred outputs" |
| **6** | Internal candidate-confidence | Internal only (debug + Identity-engine input) | Surfaced in `/finalize` | **Internal only** (AC ruling: "user walks away saying 'That's me', not 'maybe I'm one of these three'") | Surfacing breaks the Single Primary FLN principle |

---

## Archetype engine (2 decisions)

| # | Decision needed | Proposal | Alternatives | Recommendation | Impact if changed |
|---|---|---|---|---|---|
| **7** | Identity-vs-Archetype ordering | **Both independent**; render layer dual-displays; Identity wins on display conflict | Sequential (Archetype after Identity, archetype tie-broken by Identity) | **Independent** + Identity-wins documented as constitutional rule | Sequential adds coupling, makes replay-trace harder |
| **8** | Multi-archetype firing resolution | `primary_conditions` AND `secondary_conditions` (conjunction); then `tie_break_policy` | Score-weighted ranking | **Primary AND Secondary, then tie-break** (mirrors archetype_rules sheet structure) | Score-weighting reintroduces probabilistic outputs (banned) |

**Sample atom payload (Decision 8):**
```json
{ "archetype_rule_id": "ARCH_RULE_001",
  "primary_conditions":   { "all_of": [
      {"attr_id":"ATTR_PURPOSE_ORIENTATION","band":"High"},
      {"attr_id":"ATTR_FINANCIAL_AGENCY","band":"High"},
      {"attr_id":"ATTR_EXECUTION_DISCIPLINE","band":{"any_of":["Medium","High"]}}]},
  "secondary_conditions": { "not": {"contradiction_rule_id":"C_Q23_*","fired":true} } }
```

---

## Behavioural Readiness composite (3 decisions)

| # | Decision needed | Proposal | Alternatives | Recommendation | Impact if changed |
|---|---|---|---|---|---|
| **9** | Dimension set | The **4 DIMM-named dims** (Willingness, Capacity, Openness, Accountability) | All 5 dims from `rules_engine.readiness_rules` | **All 5 dims** (rules_engine.readiness_rules is the certified truth; DIMM lists 4 illustratively) | DIMM-only ⇒ one certified rule unused |
| **10** | `READY_004 Exceptional` definition | `dim_count_at_band(High, min=4) AND no dim at Low` | All 5 at High; or weighted | **4-of-5 at High, none at Low** | Stricter ⇒ very few CVCs land Exceptional; looser ⇒ Exceptional loses meaning |
| **11** | `INSUFFICIENT_INFORMATION` dim handling | **Excluded** from counts (dimensional N/A doesn't push down) | Treat as Low; or fail-closed entire composite | **Excluded** with floor: ≥3 valid dims required else composite returns `executable: false` | Treating as Low penalizes partial assessments; fail-closed-all is too strict |

**Sample atom payload (Decision 10):**
```json
{ "state_id": "READY_004", "state_label": "Exceptional",
  "condition": { "all_of": [
      { "dim_count_at_band": { "band": "High", "min": 4 } },
      { "not": { "dim_count_at_band": { "band": "Low", "min": 1 } } }]} }
```

---

## Financial Age confidence (3 decisions)

| # | Decision needed | Proposal | Alternatives | Recommendation | Impact if changed |
|---|---|---|---|---|---|
| **12** | Evidence source for confidence | **Score-path only** | Score-path + follow-up enrichment | **Score-path only** (AC: follow-ups never alter canonical outputs) | Including follow-ups makes confidence enrichment-dependent — violates the canonical/enrichment separation |
| **13** | `AGE_005 Highly Intentional` confidence floor | **Independent** — Age band derives from score; confidence derives from evidence-quality | Force `confidence: High` for AGE_005 | **Independent** — orthogonal axes (Age = where you are, Confidence = how certain) | Coupling makes AGE_005 unreachable under partial assessments |
| **14** | Confidence floor | **Low** is the floor; `confidence: null` not allowed when Age was computable | Allow `null` for very-partial snapshots | **Low is the floor** (matches AINC's `confidence ∈ {high,medium,low}` enum exactly) | Allowing `null` requires AINC payload schema change |

**Sample evidence-metric payload (Decisions 12–14):**
```json
{ "rules": [
    { "confidence": "High",
      "condition": { "all_of": [
          {"evidence_metric":"valid_pillar_ratio","op":">=","value":1.0},
          {"evidence_metric":"all_age_components_present","op":"==","value":true}]}},
    { "confidence": "Medium",
      "condition": { "evidence_metric":"valid_pillar_ratio","op":">=","value":0.83 }},
    { "confidence": "Low", "condition": "default" }],
  "evaluation_order": ["High","Medium","Low"] }
```

---

## Activation workflow (approved by user 2026-06-15)

```
Generator → Spot Audit → Freeze → Manifest → Boot Invariants → Engine Activation → GVD xfail paydown
```
- Engines may be activated **independently**.
- **Every activation PR must**: (a) remove the engine from `EXPECTED_ENGINES_NOT_YET_EXECUTABLE`, (b) remove any newly-passing CVCs from `GVD_AWAITING_SPRINT_4_5` — both in the same PR. Strict-xfail enforces this.

**Suggested first artifact for fastest end-to-end loop validation:** `financial_age_confidence_rule_v1` or `readiness_composite_rule_v1` — both single-table, smallest atom surface, lowest risk.
