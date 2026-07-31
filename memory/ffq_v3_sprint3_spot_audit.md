# Sprint 3 — Conversion Spot Audit

**Generated:** 2026-06-15T07:59:29Z  
**Generator:** `emergent.ffq.xlsx2json.v1`  
**Status:** 🟡 AWAITING FREEZE APPROVAL

This is the post-generation audit of the deterministic XLSX→JSON conversion executed per `/app/memory/ffq_v3_sprint3_mapping_spec.md`.


## 1. Source provenance (canonical paths preserved)

| Artifact | Path | SHA-256 |
|---|---|---|
| CAD source workbook | `/tmp/cad_v1.xlsx` (`FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx`) | `e38e9e269a336ee3279bc149fa207eab1119c6f738841f656cbc6b2a001099e4` |
| Rules Engine source workbook | `/tmp/re_certified.xlsx` (`FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx`) | `ea6dc15f5a65fb10b160b553142029c3e08f1fd5d0852fd83592f1240d763a2b` |
| `cad.json` (emitted) | `/app/backend/v3/config/cad.json` | `bf75b1393d846561131038d17cc4c898f4d329bebf9858382dc48eda9a5395b5` |
| `rules_engine.json` (emitted) | `/app/backend/v3/config/rules_engine.json` | `0f448e448be50e1b779b9ce38c5bd1a7921198d526844c97e32d9d55ef6e20c3` |
| `ffq_master.json` (existing, unchanged) | `/app/backend/v3/config/ffq_master.json` | `53206f29a3097ea3dc1b5615ec367c8db5cbd66352e46a59ac8ffd5055eb25c7` |


## 2. Record counts vs spec expectations

### CAD
| Section | Expected | Emitted | Status |
|---|---:|---:|---|
| attributes | 45 | 45 | ✅ |
| governance_rules | 5 | 5 | ✅ |
| attribute_categories | 7 | 7 | ✅ |

### Rules Engine
| Section | Expected | Emitted | Status |
|---|---:|---:|---|
| score_bands | 7 | 7 | ✅ |
| scoring_engine | 24 | 24 | ✅ |
| pillar_score_rules | 6 | 6 | ✅ |
| behaviour_attribute_rules | 98 | 98 | ✅ |
| behaviour_engine_rules | 106 | 106 | ✅ |
| contradiction_rules | 98 | 98 | ✅ |
| opportunity_rules | 51 | 51 | ✅ |
| readiness_rules | 5 | 5 | ✅ |
| financial_age_rules | 6 | 6 | ✅ |
| financial_age_bands | 6 | 6 | ✅ |
| lead_qualification_rules | 90 | 90 | ✅ |
| archetype_rules | 8 | 8 | ✅ |
| modular_context_modules | 3 | 3 | ✅ |
| narrative_assembly_rules | 10 | 10 | ✅ |


## 3. Boot invariants (will be enforced by loader)

| # | Invariant | Result |
|---|---|---|
| 1 | CAD attributes count == 45 | ✅ |
| 2 | Rules Engine scoring_engine == 24 | ✅ |
| 3 | Rules Engine pillar_score_rules == 6 | ✅ |
| 4 | Every ATTR_* in RE exists in CAD (no orphans) | ✅ |
| 5 | Every question id in RE exists in FFQ Master | ✅ |
| 6 | Every Scoring pillar appears in pillar_score_rules | ✅ |

**Extraction posture:** ATTR_* and Q-id references are validated by regex extraction (`ATTR_[A-Z0-9_]+`, `Q\d+`) — robust to source-workbook quirks (multi-line content in singular columns, compound triggers like `Q12 + Q14`).

**Source-data observations (recorded, not failures):**

- 🟡 33 'singular' canonical_attribute_id cells in BAR/Readiness actually contain multiple newline-separated ATTRs. JSON preserves the raw verbatim string per mapping spec; loader uses regex extraction for reference validation. Affected rows:
  - `behaviour_attribute_rules/14 (canonical_attribute_id=2 ATTRs)`
  - `behaviour_attribute_rules/16 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/17 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/26 (canonical_attribute_id=10 ATTRs)`
  - `behaviour_attribute_rules/27 (canonical_attribute_id=4 ATTRs)`
  - `behaviour_attribute_rules/28 (canonical_attribute_id=6 ATTRs)`
  - `behaviour_attribute_rules/29 (canonical_attribute_id=4 ATTRs)`
  - `behaviour_attribute_rules/40 (canonical_attribute_id=4 ATTRs)`
  - `behaviour_attribute_rules/41 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/42 (canonical_attribute_id=9 ATTRs)`
  - `behaviour_attribute_rules/43 (canonical_attribute_id=2 ATTRs)`
  - `behaviour_attribute_rules/45 (canonical_attribute_id=10 ATTRs)`
  - `behaviour_attribute_rules/46 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/47 (canonical_attribute_id=9 ATTRs)`
  - `behaviour_attribute_rules/48 (canonical_attribute_id=6 ATTRs)`
  - `behaviour_attribute_rules/53 (canonical_attribute_id=5 ATTRs)`
  - `behaviour_attribute_rules/54 (canonical_attribute_id=10 ATTRs)`
  - `behaviour_attribute_rules/56 (canonical_attribute_id=2 ATTRs)`
  - `behaviour_attribute_rules/57 (canonical_attribute_id=6 ATTRs)`
  - `behaviour_attribute_rules/58 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/62 (canonical_attribute_id=4 ATTRs)`
  - `behaviour_attribute_rules/63 (canonical_attribute_id=2 ATTRs)`
  - `behaviour_attribute_rules/64 (canonical_attribute_id=6 ATTRs)`
  - `behaviour_attribute_rules/67 (canonical_attribute_id=10 ATTRs)`
  - `behaviour_attribute_rules/68 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/70 (canonical_attribute_id=10 ATTRs)`
  - `behaviour_attribute_rules/75 (canonical_attribute_id=6 ATTRs)`
  - `behaviour_attribute_rules/76 (canonical_attribute_id=12 ATTRs)`
  - `behaviour_attribute_rules/92 (canonical_attribute_id=6 ATTRs)`
  - `behaviour_attribute_rules/93 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/94 (canonical_attribute_id=4 ATTRs)`
  - `behaviour_attribute_rules/97 (canonical_attribute_id=7 ATTRs)`
  - `behaviour_attribute_rules/99 (canonical_attribute_id=7 ATTRs)`

- 🟡 6 compound question expressions detected (Cross-Question rules). JSON preserves verbatim; Sprint 3 evaluator parses these as 'all-of' conjunctions. Examples:
  - `contradiction_rules/94: 'Q13 + Q14'`
  - `contradiction_rules/95: 'Q15 + Q14'`
  - `contradiction_rules/96: 'Q20 + Q18'`
  - `contradiction_rules/97: 'Q21 + Q22'`
  - `contradiction_rules/98: 'Q12 + Q14'`
  - `contradiction_rules/99: 'Q24 + Q18'`

**Soft warnings (do NOT fail boot, recorded for governance):**

- ✅ Every CAD attribute is referenced at least once by the Rules Engine.
- ✅ Every FFQ Master question is referenced by the Rules Engine.


## 4. Yes/No coercion warnings (CAD cols J, L, N–R)

- ✅ Every Yes/No cell was canonical (`Yes` or `No`). No nulls emitted.


## 5. Other warnings emitted by converter

- ✅ None.


## 6. Spot Audit — representative CAD records

```json
[
  {
    "attribute_id": "ATTR_FIN_RESILIENCE",
    "display_name": "Financial Resilience",
    "category": "Financial Behaviour",
    "canonical_definition": "Ability to withstand income disruption, emergencies, or financial shocks without immediate external dependence or major lifestyle disruption.",
    "why_it_matters": "Foundational to financial stability and confidence; weak resilience makes all other planning fragile.",
    "derived_from_questions": [
      "Q1",
      "Q2",
      "Q3",
      "Q4"
    ],
    "derived_from_followups": [
      "Emergency fund source",
      "Protection ownership",
      "Safety-net follow-ups"
    ],
    "primary_engine": "Behaviour Engine",
    "secondary_engines": [
      "Scoring Engine",
      "Financial Age",
      "Opportunity Engine",
      "Narrative Engine"
    ],
    "user_visible": true,
    "stability": "Semi-Stable",
    "pfa_trackable": true,
    "behavioural_influence_weight": "High",
    "used_in_financial_identity": true,
    "used_in_financial_age": true,
    "used_in_readiness": true,
    "used_in_contradictions": true,
    "used_in_opportunities": true,
    "related_attribute_ids": [
      "ATTR_LIQUIDITY_PLANNING",
      "ATTR_PROTECTION_MINDSET",
      "ATTR_PREPAREDNESS"
    ],
    "contradiction_links_text": "High confidence + weak safety net",
    "opportunity_links": [
      "Resilience Friction",
      "Liquidity Friction",
      "Protection Friction"
    ],
    "narrative_keywords": [
      "financial cushion",
      "shock absorption",
      "stability",
      "breathing room"
    ],
    "crm_value": "High",
    "developer_notes": "Do not infer resilience from income or net worth alone; evaluate usable preparedness.",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Canonical_Attributes",
      "row": 2
    }
  },
  {
    "attribute_id": "ATTR_EXECUTION_DISCIPLINE",
    "display_name": "Execution Discipline",
    "category": "Decision & Execution",
    "canonical_definition": "Ability to follow through on important financial decisions and sustain them long enough to create results.",
    "why_it_matters": "Execution is what turns plans into outcomes.",
    "derived_from_questions": [
      "Q18",
      "Q20",
      "Q9"
    ],
    "derived_from_followups": [
      "Follow-through blockers",
      "Accountability sources"
    ],
    "primary_engine": "Behaviour Engine",
    "secondary_engines": [
      "Financial Age",
      "Readiness Engine",
      "PFA Tracking"
    ],
    "user_visible": true,
    "stability": "Dynamic",
    "pfa_trackable": true,
    "behavioural_influence_weight": "High",
    "used_in_financial_identity": true,
    "used_in_financial_age": true,
    "used_in_readiness": true,
    "used_in_contradictions": true,
    "used_in_opportunities": true,
    "related_attribute_ids": [
      "ATTR_ACTION_BIAS",
      "ATTR_ACCOUNTABILITY"
    ],
    "contradiction_links_text": "Strong decisions + weak follow-through",
    "opportunity_links": [
      "Execution Friction",
      "Consistency Friction"
    ],
    "narrative_keywords": [
      "follow-through",
      "completion",
      "consistency",
      "implementation"
    ],
    "crm_value": "High",
    "developer_notes": "Adaptive change is not inconsistency when based on genuine new information.",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Canonical_Attributes",
      "row": 24
    }
  },
  {
    "attribute_id": "ATTR_GROWTH_ORIENTATION",
    "display_name": "Growth Orientation",
    "category": "Meta Construct",
    "canonical_definition": "Orientation toward improvement, learning, and constructive action after receiving financial insight.",
    "why_it_matters": "Growth orientation influences how the user should be guided after the report.",
    "derived_from_questions": [
      "Q18",
      "Q20",
      "Q23",
      "Q24"
    ],
    "derived_from_followups": [
      "Waitlist interest",
      "Action preferences"
    ],
    "primary_engine": "Readiness Engine",
    "secondary_engines": [
      "Narrative Engine",
      "CTA Logic",
      "PFA Tracking"
    ],
    "user_visible": true,
    "stability": "Dynamic",
    "pfa_trackable": true,
    "behavioural_influence_weight": "Medium",
    "used_in_financial_identity": true,
    "used_in_financial_age": true,
    "used_in_readiness": true,
    "used_in_contradictions": true,
    "used_in_opportunities": true,
    "related_attribute_ids": [
      "ATTR_WILLINGNESS",
      "ATTR_OPENNESS"
    ],
    "contradiction_links_text": "Sees opportunities + avoids action",
    "opportunity_links": [
      "Readiness Friction",
      "Action Friction"
    ],
    "narrative_keywords": [
      "growth",
      "improvement",
      "next step",
      "momentum"
    ],
    "crm_value": "Medium",
    "developer_notes": "Useful for CTA personalization and PFA onboarding.",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Canonical_Attributes",
      "row": 46
    }
  }
]
```

CAD `attribute_categories` (all 7):
```json
[
  {
    "category": "Financial Behaviour",
    "description": "Observable patterns in money management, protection, cashflow and resource handling.",
    "primary_use": "Scoring, Behaviour Engine, PFA tracking",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 2
    }
  },
  {
    "category": "Decision & Execution",
    "description": "How the respondent evaluates, decides, acts and follows through.",
    "primary_use": "Behaviour Engine, Contradictions, Readiness",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 3
    }
  },
  {
    "category": "Financial Psychology",
    "description": "Mindsets, confidence sources, trust filters and emotional/cognitive behaviours.",
    "primary_use": "Narrative, Readiness, Financial Identity",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 4
    }
  },
  {
    "category": "Wealth Behaviour",
    "description": "Investment, protection, risk, portfolio and goal-linked wealth creation behaviours.",
    "primary_use": "Financial Age, Opportunity Engine",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 5
    }
  },
  {
    "category": "Stewardship",
    "description": "Family, continuity, legacy, communication and shared decision behaviours.",
    "primary_use": "Financial Stewardship, CRM, PFA",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 6
    }
  },
  {
    "category": "Readiness",
    "description": "Attributes that determine capacity and likelihood of meaningful change.",
    "primary_use": "Readiness Engine, CTA Logic",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 7
    }
  },
  {
    "category": "Meta Construct",
    "description": "Aggregate constructs derived from multiple attributes, not direct question responses.",
    "primary_use": "Financial Age, Identity, UXRB",
    "source": {
      "workbook": "FFQ_DESIGN_V3_Canonical_Attribute_Dictionary_CAD_v1.xlsx",
      "sheet": "Attribute_Categories",
      "row": 8
    }
  }
]
```


## 7. Spot Audit — representative Rules Engine records

### score_bands (first + middle row)
```json
[
  {
    "score_band_id": "SCORE_BAND_001",
    "min_score": 90,
    "max_score": 100,
    "financial_fitness_level": "Financial Maestro",
    "user_facing_description": "Your financial life appears intentional, resilient and consistently aligned with the future you are building.",
    "implementation_note": "Highest band; reinforce strengths and stewardship.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Score_Bands",
      "row": 2
    }
  },
  {
    "score_band_id": "SCORE_BAND_004",
    "min_score": 60,
    "max_score": 69,
    "financial_fitness_level": "Drifting Potential",
    "user_facing_description": "You have strengths, but inconsistencies or missed opportunities may be quietly holding you back.",
    "implementation_note": "Encourage structure and consistency.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Score_Bands",
      "row": 5
    }
  }
]
```

### scoring_engine (first + middle row)
```json
[
  {
    "scoring_rule_id": "Q1",
    "qid": "Q1",
    "question_no": 1,
    "pillar": "FINANCIAL RESILIENCE",
    "sub_segment": "Income Replacement",
    "construct": "Financial Runway",
    "canonical_attribute_ids": [
      "ATTR_FIN_RESILIENCE",
      "ATTR_LIQUIDITY_PLANNING",
      "ATTR_PREPAREDNESS",
      "ATTR_AWARENESS",
      "ATTR_FINANCIAL_MATURITY"
    ],
    "weight_classification": "Core",
    "weight_multiplier": 1.0,
    "valid_response_rule": "Valid if Score 1–7 is selected. Invalid only if genuine N/A is triggered.",
    "normalized_score_formula": "Q1_Normalized = ((Q1_Score - 1) / 6) × 100",
    "weighted_score_formula": "Q1_Weighted = Q1_Normalized × Weight Multiplier",
    "na_handling": "If genuine N/A, exclude from numerator and denominator. Do not assign zero.",
    "score_contribution": "Contributes only to Primary Pillar and Overall FFQ via pillar score.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Scoring_Engine",
      "row": 2
    }
  },
  {
    "scoring_rule_id": "Q13",
    "qid": "Q13",
    "question_no": 13,
    "pillar": "FUTURE READINESS",
    "sub_segment": "Retirement & Financial Independence",
    "construct": "Retirement Readiness Confidence",
    "canonical_attribute_ids": [
      "ATTR_PREPAREDNESS",
      "ATTR_RETIREMENT_READINESS",
      "ATTR_PLANNING_ORIENTATION",
      "ATTR_CONFIDENCE_SOURCE",
      "ATTR_REVIEW_DISCIPLINE",
      "ATTR_WILLINGNESS",
      "ATTR_ADAPTABILITY"
    ],
    "weight_classification": "Core",
    "weight_multiplier": 1.0,
    "valid_response_rule": "Valid if Score 1–7 is selected. Invalid only if genuine N/A is triggered.",
    "normalized_score_formula": "Q13_Normalized = ((Q13_Score - 1) / 6) × 100",
    "weighted_score_formula": "Q13_Weighted = Q13_Normalized × Weight Multiplier",
    "na_handling": "If genuine N/A, exclude from numerator and denominator. Do not assign zero.",
    "score_contribution": "Contributes only to Primary Pillar and Overall FFQ via pillar score.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Scoring_Engine",
      "row": 14
    }
  }
]
```

### pillar_score_rules (first + middle row)
```json
[
  {
    "pillar_rule_id": "PILLAR_RULE_001",
    "pillar": "FINANCIAL RESILIENCE",
    "question_ids": [
      "Q1",
      "Q2",
      "Q3",
      "Q4"
    ],
    "question_count": 4,
    "minimum_valid_responses": 3,
    "pillar_score_formula": "SUM(Valid Question Weighted Scores) / SUM(Valid Question Weight Multipliers)",
    "pillar_output_rule": "If valid responses < 3, show 'Insufficient Information'.",
    "notes": "Valid pillars are equally weighted in Overall FFQ Score.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Pillar_Score_Rules",
      "row": 2
    }
  },
  {
    "pillar_rule_id": "PILLAR_RULE_004",
    "pillar": "FUTURE READINESS",
    "question_ids": [
      "Q13",
      "Q14",
      "Q15",
      "Q16"
    ],
    "question_count": 4,
    "minimum_valid_responses": 3,
    "pillar_score_formula": "SUM(Valid Question Weighted Scores) / SUM(Valid Question Weight Multipliers)",
    "pillar_output_rule": "If valid responses < 3, show 'Insufficient Information'.",
    "notes": "Valid pillars are equally weighted in Overall FFQ Score.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Pillar_Score_Rules",
      "row": 5
    }
  }
]
```

### behaviour_attribute_rules (first + middle row)
```json
[
  {
    "behaviour_attribute_rule_id": "BAR_001",
    "canonical_attribute_id": "ATTR_ACCOUNTABILITY",
    "behavioural_attribute_label": "Accountability",
    "contributing_questions": [
      "Q17",
      "Q18",
      "Q20",
      "Q24"
    ],
    "aggregation_rule": "Weighted average of normalized scores from contributing questions. Follow-ups add narrative context only.",
    "used_by": [
      "Behaviour Engine",
      "Readiness Engine",
      "Narrative Engine",
      "PFA Tracking"
    ],
    "interpretation_rule": "High = strength; Medium = development area; Low = friction/opportunity depending on attribute.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Behaviour_Attribute_Rules",
      "row": 2
    }
  },
  {
    "behaviour_attribute_rule_id": "BAR_050",
    "canonical_attribute_id": "ATTR_GOAL_ALIGNMENT",
    "behavioural_attribute_label": "Goal Funding Confidence",
    "contributing_questions": [
      "Q15"
    ],
    "aggregation_rule": "Weighted average of normalized scores from contributing questions. Follow-ups add narrative context only.",
    "used_by": [
      "Behaviour Engine",
      "Readiness Engine",
      "Narrative Engine",
      "PFA Tracking"
    ],
    "interpretation_rule": "High = strength; Medium = development area; Low = friction/opportunity depending on attribute.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Behaviour_Attribute_Rules",
      "row": 51
    }
  }
]
```

### behaviour_engine_rules (first + middle row)
```json
[
  {
    "behaviour_rule_id": "BER_001",
    "behaviour_label": "Accountable Leader",
    "source_canonical_attribute_ids": [
      "ATTR_CONFIDENCE_SOURCE",
      "ATTR_DELEGATION_QUALITY",
      "ATTR_FINANCIAL_AGENCY",
      "ATTR_ACCOUNTABILITY",
      "ATTR_AWARENESS",
      "ATTR_WILLINGNESS",
      "ATTR_CAPACITY_FOR_CHANGE",
      "ATTR_BEHAVIOUR_CONSISTENCY",
      "ATTR_FINANCIAL_MATURITY",
      "ATTR_GROWTH_ORIENTATION"
    ],
    "source_questions": [
      "Q24"
    ],
    "trigger_logic": "Show when source score/attribute is strong for positive labels or weak for development labels. Determine polarity from narrative context.",
    "user_facing_use": "Display as two-word behavioural indicator where appropriate.",
    "internal_use": "Feeds archetype, report personalization and CRM notes.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Behaviour_Engine_Rules",
      "row": 2
    }
  },
  {
    "behaviour_rule_id": "BER_054",
    "behaviour_label": "Knowledge Gatekeeper",
    "source_canonical_attribute_ids": [
      "ATTR_PREPAREDNESS",
      "ATTR_CONFIDENCE_SOURCE",
      "ATTR_DELEGATION_QUALITY",
      "ATTR_FINANCIAL_CONTINUITY",
      "ATTR_FAMILY_TRANSPARENCY",
      "ATTR_FINANCIAL_COMMUNICATION",
      "ATTR_LEGACY_AWARENESS"
    ],
    "source_questions": [
      "Q22"
    ],
    "trigger_logic": "Show when source score/attribute is strong for positive labels or weak for development labels. Determine polarity from narrative context.",
    "user_facing_use": "Display as two-word behavioural indicator where appropriate.",
    "internal_use": "Feeds archetype, report personalization and CRM notes.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Behaviour_Engine_Rules",
      "row": 55
    }
  }
]
```

### contradiction_rules (first + middle row)
```json
[
  {
    "contradiction_rule_id": "C001",
    "rule_type": "Question-Level",
    "trigger_questions": [
      "Q1"
    ],
    "condition": "High score + Borrowing or credit as first fallback",
    "contradiction_label": "Perception-Behaviour Gap",
    "canonical_attribute_ids": [
      "ATTR_FIN_RESILIENCE",
      "ATTR_LIQUIDITY_PLANNING",
      "ATTR_PREPAREDNESS",
      "ATTR_AWARENESS",
      "ATTR_FINANCIAL_MATURITY"
    ],
    "severity": "Medium",
    "output_audience": "User + Internal",
    "narrative_template": "Your responses suggest a possible gap between how confident or prepared you feel and the behaviours reflected elsewhere. Exploring this could provide greater clarity.",
    "score_impact": "None",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Contradiction_Rules",
      "row": 2
    }
  },
  {
    "contradiction_rule_id": "C050",
    "rule_type": "Question-Level",
    "trigger_questions": [
      "Q14"
    ],
    "condition": "High future readiness + no timelines",
    "contradiction_label": "Perception-Behaviour Gap",
    "canonical_attribute_ids": [
      "ATTR_GOAL_ALIGNMENT",
      "ATTR_PLANNING_ORIENTATION",
      "ATTR_GOAL_CLARITY",
      "ATTR_PURPOSE_ORIENTATION",
      "ATTR_INTENTIONALITY",
      "ATTR_AWARENESS"
    ],
    "severity": "Medium",
    "output_audience": "User + Internal",
    "narrative_template": "Your responses suggest a possible gap between how confident or prepared you feel and the behaviours reflected elsewhere. Exploring this could provide greater clarity.",
    "score_impact": "None",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Contradiction_Rules",
      "row": 51
    }
  }
]
```

### opportunity_rules (first + middle row)
```json
[
  {
    "opportunity_rule_id": "OPP_RULE_001",
    "opportunity_label": "Accountability Friction",
    "canonical_attribute_ids": [
      "ATTR_ACCOUNTABILITY"
    ],
    "source_questions": [
      "Q20",
      "Q24"
    ],
    "trigger_logic": "Trigger when any source question score ≤ 4 or matching follow-up/advisory signal is selected.",
    "priority_logic": "High if triggered by 2+ questions or any related score ≤ 2; Medium if one trigger; Low if contextual only.",
    "user_facing_language": "Accountability Friction suggests an area where focused improvement may create meaningful progress.",
    "internal_use": "Feeds Top 3 Priorities, CRM segmentation and PFA nudges.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Opportunity_Rules",
      "row": 2
    }
  },
  {
    "opportunity_rule_id": "OPP_RULE_026",
    "opportunity_label": "Future Readiness Friction",
    "canonical_attribute_ids": [
      "ATTR_PREPAREDNESS",
      "ATTR_RETIREMENT_READINESS",
      "ATTR_PLANNING_ORIENTATION",
      "ATTR_CONFIDENCE_SOURCE",
      "ATTR_REVIEW_DISCIPLINE",
      "ATTR_WILLINGNESS",
      "ATTR_ADAPTABILITY"
    ],
    "source_questions": [
      "Q13"
    ],
    "trigger_logic": "Trigger when any source question score ≤ 4 or matching follow-up/advisory signal is selected.",
    "priority_logic": "High if triggered by 2+ questions or any related score ≤ 2; Medium if one trigger; Low if contextual only.",
    "user_facing_language": "Future Readiness Friction suggests an area where focused improvement may create meaningful progress.",
    "internal_use": "Feeds Top 3 Priorities, CRM segmentation and PFA nudges.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Opportunity_Rules",
      "row": 27
    }
  }
]
```

### readiness_rules (first + middle row)
```json
[
  {
    "readiness_rule_id": "READY_RULE_001",
    "readiness_dimension": "Awareness",
    "canonical_attribute_id": "ATTR_AWARENESS",
    "contributing_questions": [
      "Q1",
      "Q2",
      "Q3",
      "Q4",
      "Q5",
      "Q6",
      "Q7",
      "Q8",
      "Q9",
      "Q10",
      "Q11",
      "Q12",
      "Q13",
      "Q14",
      "Q15",
      "Q16",
      "Q17",
      "Q18",
      "Q19",
      "Q21",
      "Q22",
      "Q23",
      "Q24"
    ],
    "calculation": "Weighted average of normalized scores from contributing questions. Follow-ups explain cause only.",
    "high_rule": "≥ 75",
    "medium_rule": "50–74",
    "low_rule": "< 50",
    "interpretation": "Awareness describes behavioural readiness for change, not wealth or income.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Readiness_Rules",
      "row": 2
    }
  },
  {
    "readiness_rule_id": "READY_RULE_003",
    "readiness_dimension": "Openness",
    "canonical_attribute_id": "ATTR_OPENNESS",
    "contributing_questions": [
      "Q3",
      "Q4",
      "Q10",
      "Q11",
      "Q12",
      "Q15",
      "Q17",
      "Q19",
      "Q21",
      "Q23"
    ],
    "calculation": "Weighted average of normalized scores from contributing questions. Follow-ups explain cause only.",
    "high_rule": "≥ 75",
    "medium_rule": "50–74",
    "low_rule": "< 50",
    "interpretation": "Openness describes behavioural readiness for change, not wealth or income.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Readiness_Rules",
      "row": 4
    }
  }
]
```

### financial_age_rules (first + middle row)
```json
[
  {
    "financial_age_rule_id": "AGE_RULE_001",
    "component": "Resilience Maturity",
    "canonical_attribute_ids": [
      "ATTR_FIN_RESILIENCE"
    ],
    "source_questions": [
      "Q1",
      "Q2",
      "Q3",
      "Q4"
    ],
    "weight": "15%",
    "calculation_rule": "Average normalized score of source questions",
    "behavioural_meaning": "Ability to absorb shocks and protect household stability.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Financial_Age_Rules",
      "row": 2
    }
  },
  {
    "financial_age_rule_id": "AGE_RULE_004",
    "component": "Future Readiness Maturity",
    "canonical_attribute_ids": [
      "ATTR_FINANCIAL_MATURITY"
    ],
    "source_questions": [
      "Q13",
      "Q14",
      "Q15",
      "Q16"
    ],
    "weight": "20%",
    "calculation_rule": "Average normalized score of source questions",
    "behavioural_meaning": "Goal clarity, preparedness and continuity for future needs.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Financial_Age_Rules",
      "row": 5
    }
  }
]
```

### financial_age_bands (first + middle row)
```json
[
  {
    "age_band_id": "AGE_BAND_001",
    "financial_age_score_range": "90–100",
    "financial_age_label": "Legacy Ready",
    "description": "Behaviours reflect advanced maturity, continuity and intentional stewardship.",
    "shareability_note": "Strong share-card candidate.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Financial_Age_Bands",
      "row": 2
    }
  },
  {
    "age_band_id": "AGE_BAND_004",
    "financial_age_score_range": "45–59",
    "financial_age_label": "Foundation Builder",
    "description": "Important basics exist, but several behaviours need structure.",
    "shareability_note": "Use encouraging tone.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Financial_Age_Bands",
      "row": 5
    }
  }
]
```

### lead_qualification_rules (first + middle row)
```json
[
  {
    "lead_rule_id": "LEAD_RULE_001",
    "lead_signal": "Accountability Coaching",
    "canonical_attribute_ids": [
      "ATTR_ACCOUNTABILITY"
    ],
    "source_questions": [
      "Q24"
    ],
    "trigger_logic": "Trigger if related question score ≤ 4 or matching follow-up/advisory signal is selected.",
    "severity_rule": "Medium",
    "crm_tag": "ACCOUNTABILITY_COACHING",
    "why_it_matters": "Indicates a potential advisory, coaching or education opportunity that should be understood before outreach.",
    "suggested_internal_action": "Use in CRM segmentation and conversation preparation. Do not show raw CRM tags to user unless softened in narrative.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Lead_Qualification_Rules",
      "row": 2
    }
  },
  {
    "lead_rule_id": "LEAD_RULE_046",
    "lead_signal": "Financial Roadmap Need",
    "canonical_attribute_ids": [
      "ATTR_GOAL_ALIGNMENT",
      "ATTR_PLANNING_ORIENTATION",
      "ATTR_GOAL_CLARITY",
      "ATTR_PURPOSE_ORIENTATION",
      "ATTR_INTENTIONALITY",
      "ATTR_AWARENESS"
    ],
    "source_questions": [
      "Q14"
    ],
    "trigger_logic": "Trigger if related question score ≤ 4 or matching follow-up/advisory signal is selected.",
    "severity_rule": "Medium",
    "crm_tag": "FINANCIAL_ROADMAP_NEED",
    "why_it_matters": "Indicates a potential advisory, coaching or education opportunity that should be understood before outreach.",
    "suggested_internal_action": "Use in CRM segmentation and conversation preparation. Do not show raw CRM tags to user unless softened in narrative.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Lead_Qualification_Rules",
      "row": 47
    }
  }
]
```

### archetype_rules (first + middle row)
```json
[
  {
    "archetype_rule_id": "ARCH_RULE_001",
    "archetype": "Intentional Builder",
    "canonical_attribute_ids": [
      "ATTR_PURPOSE_ORIENTATION",
      "ATTR_FINANCIAL_AGENCY",
      "ATTR_EXECUTION_DISCIPLINE",
      "ATTR_ACCOUNTABILITY"
    ],
    "primary_conditions": "High Purpose + High Agency + Medium/High Execution",
    "secondary_conditions": "No major contradiction in Q23/Q24",
    "narrative_direction": "Uses money consciously and accepts responsibility for future outcomes.",
    "crm_use": "Strong coaching/advisory fit.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Archetype_Rules",
      "row": 2
    }
  },
  {
    "archetype_rule_id": "ARCH_RULE_005",
    "archetype": "Overwhelmed Optimist",
    "canonical_attribute_ids": [
      "ATTR_FINANCIAL_CONFIDENCE",
      "ATTR_EXECUTION_DISCIPLINE",
      "ATTR_FINANCIAL_AGENCY",
      "ATTR_CAPACITY_FOR_CHANGE"
    ],
    "primary_conditions": "Medium confidence + Low execution or agency",
    "secondary_conditions": "Several cause-discovery barriers selected",
    "narrative_direction": "Wants progress but needs structure and accountability.",
    "crm_use": "Coaching-first fit.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Archetype_Rules",
      "row": 6
    }
  }
]
```

### modular_context_modules (first + middle row)
```json
[
  {
    "module_rule_id": "MODULE_RULE_001",
    "module": "Advisor Context Module",
    "trigger": "Any selected option mentions advisor, financial advisor, trusted professional or professional guidance.",
    "question": "Which of the following best describes how your financial advisor currently supports you?",
    "type": "Multi Select",
    "options_raw": "1. Helps me make investment decisions\n2. Reviews my overall financial plan regularly\n3. Helps me stay calm during market volatility\n4. Reviews my insurance and protection needs\n5. Helps me plan for retirement or financial independence\n6. Keeps me accountable and ensures follow-through\n7. Helps coordinate money decisions with spouse/family\n8. Assists with tax planning or cash-flow management\n9. Reviews my portfolio periodically but I make final decisions\n10. I mainly rely on them for execution rather than advice\n11. I do not actively use them anymore\n12. Other",
    "captured_fields": [
      "Advisor_Involved",
      "Advisor_Role",
      "Advisor_Dependency_Risk",
      "Advisor_Engagement_Level"
    ],
    "used_by": [
      "Narrative Engine",
      "Lead Qualification",
      "Contradiction Engine"
    ],
    "score_impact": "None",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Modular_Context_Modules",
      "row": 2
    }
  },
  {
    "module_rule_id": "MODULE_RULE_002",
    "module": "Confidence Source Module",
    "trigger": "Any question has Confidence Source Required = Yes or user selects confidence source options.",
    "question": "What gives you confidence in your current financial approach?",
    "type": "Multi Select",
    "options_raw": "1. Personal knowledge\n2. Past experience\n3. Structured financial plan\n4. Professional guidance\n5. Spouse/family involvement\n6. Employer support\n7. Automation/systems\n8. I am not actually confident",
    "captured_fields": [
      "Confidence_Source",
      "Confidence_Quality",
      "Assumption_Risk"
    ],
    "used_by": [
      "Contradiction Engine",
      "Narrative Engine",
      "Readiness Engine"
    ],
    "score_impact": "None",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Modular_Context_Modules",
      "row": 3
    }
  }
]
```

### narrative_assembly_rules (first + middle row)
```json
[
  {
    "narrative_rule_id": "NAR_RULE_001",
    "report_section": "One Sentence Mirror",
    "input_source": "Top strength + top friction + key contradiction",
    "canonical_dependency_attribute_ids": [
      "BEHAVIOUR_ENGINE_Rules",
      "Opportunity_Rules",
      "Contradiction_Rules",
      "CRP_MIRROR_THEME"
    ],
    "assembly_rule": "Generate one concise, compassionate sentence summarizing the dominant pattern.",
    "user_or_internal": "User",
    "notes": "AI writes wording; deterministic logic selects inputs.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Narrative_Assembly_Rules",
      "row": 2
    }
  },
  {
    "narrative_rule_id": "NAR_RULE_006",
    "report_section": "Contradiction Insights",
    "input_source": "Contradiction_Rules",
    "canonical_dependency_attribute_ids": [
      "Contradiction_Rules",
      "RG_TOP_3"
    ],
    "assembly_rule": "Show only highest-value 1–3 contradictions in user report.",
    "user_or_internal": "User + Internal",
    "notes": "Frame as reflection, not criticism.",
    "source": {
      "workbook": "FFQ_Rules_Engine_v3_0_Certified_Frozen.xlsx",
      "sheet": "Narrative_Assembly_Rules",
      "row": 7
    }
  }
]
```


## 8. Server-side-only fields (must never leak to client)

Per mapping spec §B.13 the following Lead_Qualification_Rules fields are internal:
- `severity_rule`
- `crm_tag`
- `why_it_matters`
- `suggested_internal_action`

These remain present in `rules_engine.json` server-side. The Sprint 3 API layer (forthcoming) MUST strip them before any client serialization. The boot loader will enforce this in a stripper test once the API surface is implemented.


## 9. Version compatibility matrix (recorded in manifest)

- `ffq_master@3.0.0` ↔ `rules_engine@3.0.0` ↔ `cad@1.0.0`
- `rules_engine@3.0.0` requires `cad@1.0.0` and `ffq_master@3.0.0`
- Boot loader will fail closed on any mismatch.


## 10. Decision: freeze or remediate?

✅ **READY TO FREEZE** — all boot invariants pass, all expected row counts match, no orphan references. Awaiting user/ChatGPT explicit `FREEZE` before Sprint 3 implementation work begins.
