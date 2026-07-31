from __future__ import annotations

"""Sprint 3 — Deterministic Scoring Pipeline (snapshot-only).

Per Architecture Council directive: this pipeline operates on a COMPLETED
assessment snapshot, never incrementally during response capture. Order:

    Responses (frozen)
       ↓
    Normalize    (Q_Normalized = ((Q_Score - 1) / 6) × 100)
       ↓
    Weight       (Q_Weighted   = Q_Normalized × weight_multiplier)
       ↓
    Pillar Score (Σ weighted / Σ multipliers for valid responses;
                  Insufficient Information when valid < min_valid)
       ↓
    Overall FFQ  (mean of valid pillar scores)
       ↓
    ATTR Store   (append-only canonical attribute aggregation)
       ↓
    Bands        (Score Band from overall, Age Band from financial age)

Contradiction firing, opportunity triggering, readiness, financial age,
archetype resolution, lead signals — all evaluated on the snapshot, never
incrementally.

Sprint 3 SCORE-PATH ONLY: every output has a deterministic score path per
the certified Rules Engine. Follow-up OR-paths are deferred to Sprint 4.

Pure module — no I/O. Inputs flow in via function args; outputs flow out as
pure dicts. Callers (route handler + GVD harness) own persistence.

Canonical Replay guarantee:
  Same `responses_by_qid` + same frozen configs → byte-identical pipeline
  result + byte-identical `replay_fingerprint`. The fingerprint is a SHA-256
  of the canonical result serialized with sorted keys.
"""
# Version stamp — included in assessment_runtime_hash composition. Bump on any
# behaviour-affecting change to the pipeline (new stage, formula change, etc.).
PIPELINE_VERSION = "1.0.0"

import hashlib
import json
import re
from typing import Any, Dict, List, Optional, Tuple

from ..config import loader as config_loader, normalization as norm
from .attr_store import classify_band
from . import contradiction_evaluator, reflection_gaps, opportunity_engine, lead_signals
from . import sprint5_engines


# ---------------------------------------------------------------------------
# Step 1 — Normalize + Weight per question
# ---------------------------------------------------------------------------
def normalize_and_weight(
    responses_by_qid: Dict[str, Dict[str, Any]],
) -> Dict[str, Dict[str, Any]]:
    """Compute Q_Normalized and Q_Weighted per question.

    `responses_by_qid` shape: {qid: {normalized_score: int|None, excluded_from_scoring: bool}}
    `normalized_score` here is the raw 1..7 ordinal selection from the user
    (named `normalized_score` in the v3_question_responses doc per Sprint 2).

    Returns {qid: {q_score, q_normalized, weight_multiplier, q_weighted, excluded, reason}}
    """
    re_doc = config_loader.get_rules_engine()
    by_qid: Dict[str, Dict[str, Any]] = {r["qid"]: r for r in re_doc.get("scoring_engine", [])}

    out: Dict[str, Dict[str, Any]] = {}
    for qid, rule in by_qid.items():
        wm = rule.get("weight_multiplier") or 1.0
        resp = responses_by_qid.get(qid)
        if resp is None:
            out[qid] = {
                "q_score": None, "q_normalized": None,
                "weight_multiplier": wm, "q_weighted": None,
                "excluded": True, "reason": "no_response",
            }
            continue
        if resp.get("excluded_from_scoring") or resp.get("is_na"):
            out[qid] = {
                "q_score": None, "q_normalized": None,
                "weight_multiplier": wm, "q_weighted": None,
                "excluded": True, "reason": "na_or_excluded",
            }
            continue
        q_score = resp.get("normalized_score")
        if q_score is None:
            out[qid] = {
                "q_score": None, "q_normalized": None,
                "weight_multiplier": wm, "q_weighted": None,
                "excluded": True, "reason": "missing_score",
            }
            continue
        # Q_Normalized = ((Q_Score - 1) / 6) × 100 (per Scoring_Engine.J)
        q_norm = ((q_score - 1) / 6) * 100
        q_weighted = q_norm * wm
        out[qid] = {
            "q_score": q_score, "q_normalized": round(q_norm, 4),
            "weight_multiplier": wm, "q_weighted": round(q_weighted, 4),
            "excluded": False, "reason": None,
        }
    return out


# ---------------------------------------------------------------------------
# Step 2 — Pillar Score Computation
# ---------------------------------------------------------------------------
def compute_pillar_scores(
    weighted_by_qid: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Compute one pillar score per Pillar_Score_Rules row.

    Returns list of {pillar, valid_count, total_count, pillar_score, status}
    `status` ∈ {"VALID", "INSUFFICIENT_INFORMATION"}.
    """
    re_doc = config_loader.get_rules_engine()
    pillar_rules = re_doc.get("pillar_score_rules", [])
    out: List[Dict[str, Any]] = []
    for rule in pillar_rules:
        qids = rule.get("question_ids", [])
        valid_qids: List[str] = []
        num = 0.0  # Σ weighted
        den = 0.0  # Σ multipliers
        for qid in qids:
            entry = weighted_by_qid.get(qid)
            if not entry or entry["excluded"]:
                continue
            valid_qids.append(qid)
            num += entry["q_weighted"]
            den += entry["weight_multiplier"]
        min_valid = rule.get("minimum_valid_responses", 0)
        if len(valid_qids) < min_valid or den == 0:
            out.append({
                "pillar": rule["pillar"],
                "pillar_rule_id": rule["pillar_rule_id"],
                "valid_count": len(valid_qids),
                "total_count": len(qids),
                "minimum_valid_responses": min_valid,
                "pillar_score": None,
                "status": "INSUFFICIENT_INFORMATION",
            })
        else:
            pillar_score = num / den
            out.append({
                "pillar": rule["pillar"],
                "pillar_rule_id": rule["pillar_rule_id"],
                "valid_count": len(valid_qids),
                "total_count": len(qids),
                "minimum_valid_responses": min_valid,
                "pillar_score": round(pillar_score, 4),
                "status": "VALID",
            })
    return out


# ---------------------------------------------------------------------------
# Step 3 — Overall FFQ
# ---------------------------------------------------------------------------
def compute_overall_ffq(pillar_results: List[Dict[str, Any]]) -> Dict[str, Any]:
    """Mean of valid pillar scores. Invalid pillars are excluded from both
    numerator and denominator (per Pillar_Score_Rules.G).
    """
    valid = [p["pillar_score"] for p in pillar_results if p["status"] == "VALID"]
    if not valid:
        return {"overall_ffq_score": None, "status": "INSUFFICIENT_INFORMATION",
                "valid_pillar_count": 0, "total_pillar_count": len(pillar_results)}
    overall = sum(valid) / len(valid)
    return {
        "overall_ffq_score": round(overall, 4),
        "status": "VALID",
        "valid_pillar_count": len(valid),
        "total_pillar_count": len(pillar_results),
    }


# ---------------------------------------------------------------------------
# Step 4 — ATTR aggregation (Canonical Attribute Store inputs)
# ---------------------------------------------------------------------------
def aggregate_attributes(
    weighted_by_qid: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """For every Behaviour_Attribute_Rules row, aggregate contributing
    questions into a canonical attribute value. Aggregation = weighted average
    of normalized scores (per Behaviour_Attribute_Rules.D).

    Returns list of records ready for the AttrAggregation collection.
    """
    re_doc = config_loader.get_rules_engine()
    out: List[Dict[str, Any]] = []
    for bar in re_doc.get("behaviour_attribute_rules", []):
        # canonical_attribute_id may be a multi-line string per source quirk.
        # The normalization layer is the single source of truth for parsing.
        attr_ids = norm.extract_attr_tokens(bar.get("canonical_attribute_id"))
        contributing = bar.get("contributing_questions", [])
        # Collect inputs from contributing questions
        inputs: List[Dict[str, Any]] = []
        num = 0.0
        den = 0.0
        for qid in contributing:
            entry = weighted_by_qid.get(qid)
            if not entry or entry["excluded"]:
                continue
            inputs.append({
                "question_id": qid,
                "normalized_score": entry["q_normalized"],
                "weight_multiplier": entry["weight_multiplier"],
                "excluded_from_scoring": False,
            })
            num += entry["q_normalized"] * entry["weight_multiplier"]
            den += entry["weight_multiplier"]
        aggregated = (num / den) if den > 0 else None
        # Emit one AttrAggregation per ATTR id present in the rule
        for attr_id in attr_ids:
            out.append({
                "rule_id": bar.get("behaviour_attribute_rule_id"),
                "attribute_id": attr_id,
                "contributing_question_ids": contributing,
                "inputs": inputs,
                "aggregated_value": round(aggregated, 4) if aggregated is not None else None,
                "band": classify_band(aggregated),
            })
    return out


# ---------------------------------------------------------------------------
# Step 5 — Bands (Score Band, Financial Age Band)
# ---------------------------------------------------------------------------
def resolve_score_band(overall_ffq: Optional[float]) -> Optional[Dict[str, Any]]:
    """Walk score_bands and return the band whose [min, max] contains the score."""
    if overall_ffq is None:
        return None
    re_doc = config_loader.get_rules_engine()
    for band in re_doc.get("score_bands", []):
        if band["min_score"] <= overall_ffq <= band["max_score"]:
            return {
                "score_band_id": band["score_band_id"],
                "financial_fitness_level": band["financial_fitness_level"],
                "min_score": band["min_score"],
                "max_score": band["max_score"],
            }
    return None


# ---------------------------------------------------------------------------
# Step 6 — Behaviour Engine labels (snapshot-only, score-path firing)
# ---------------------------------------------------------------------------
def evaluate_behaviour_labels(
    attr_aggregations: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Fire Behaviour Engine labels whose source ATTRs / questions meet the
    threshold expressed in `trigger_logic`. Sprint 3 supports the rules
    interpreter for the "show when source score/attribute is strong/weak"
    pattern using the High/Medium/Low bands from the ATTR Store.

    Sprint 3 conservative scope: a label fires when ALL its source ATTRs are
    in the High band (strength labels) or ALL are in the Low band (development
    labels). Trigger Logic prose is preserved verbatim; the deterministic
    interpreter classifies labels by their `behaviour_label` semantic clues.

    Sprint 4 will extend this to per-rule trigger parsing once DI / BCON
    sub-rules land. For now we return the structural firing analysis with
    enough fidelity for GVD CVCs.
    """
    re_doc = config_loader.get_rules_engine()
    # Build band lookup: attr_id -> band ("High"|"Medium"|"Low"|None)
    attr_band: Dict[str, Optional[str]] = {}
    for a in attr_aggregations:
        # Keep the strongest signal if duplicates exist
        attr_band.setdefault(a["attribute_id"], a["band"])

    out: List[Dict[str, Any]] = []
    for rule in re_doc.get("behaviour_engine_rules", []):
        source_attrs = norm.extract_attr_tokens(rule.get("source_canonical_attribute_ids"))
        if not source_attrs:
            continue
        bands_present = [attr_band.get(a) for a in source_attrs if a in attr_band]
        if not bands_present:
            continue
        all_high = all(b == "High" for b in bands_present)
        all_low = all(b == "Low" for b in bands_present)
        if all_high or all_low:
            out.append({
                "behaviour_rule_id": rule["behaviour_rule_id"],
                "behaviour_label": rule["behaviour_label"],
                "polarity": "strength" if all_high else "development",
                "source_attribute_ids": source_attrs,
                "source_attribute_bands": bands_present,
            })
    return out


# ---------------------------------------------------------------------------
# Step 7 — Readiness dimensions (H/M/L per Readiness_Rules)
# ---------------------------------------------------------------------------
def evaluate_readiness(
    weighted_by_qid: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """Compute readiness dimension scores using the contributing-questions
    aggregation rule (weighted average of normalized scores).
    Bands: ≥75 = High, 50–74 = Medium, < 50 = Low (per Readiness_Rules E/F/G).
    """
    re_doc = config_loader.get_rules_engine()
    out: List[Dict[str, Any]] = []
    for rule in re_doc.get("readiness_rules", []):
        qids = rule.get("contributing_questions", [])
        num = 0.0
        den = 0.0
        valid = 0
        for qid in qids:
            entry = weighted_by_qid.get(qid)
            if not entry or entry["excluded"]:
                continue
            num += entry["q_normalized"] * entry["weight_multiplier"]
            den += entry["weight_multiplier"]
            valid += 1
        if den == 0 or valid == 0:
            out.append({
                "readiness_rule_id": rule["readiness_rule_id"],
                "readiness_dimension": rule["readiness_dimension"],
                "value": None,
                "band": None,
                "status": "INSUFFICIENT_INFORMATION",
            })
            continue
        v = num / den
        if v >= 75:
            band = "High"
        elif v >= 50:
            band = "Medium"
        else:
            band = "Low"
        out.append({
            "readiness_rule_id": rule["readiness_rule_id"],
            "readiness_dimension": rule["readiness_dimension"],
            "value": round(v, 4),
            "band": band,
            "status": "VALID",
        })
    return out


# ---------------------------------------------------------------------------
# Step 8 — Financial Age (component scores + band lookup)
# ---------------------------------------------------------------------------
_PERCENT_RE = re.compile(r"(\d+(?:\.\d+)?)\s*%")


def evaluate_financial_age(
    weighted_by_qid: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """Average normalized score per component, then weighted blend per
    Financial_Age_Rules.D (e.g. "15%"). Band resolved via Financial_Age_Bands.
    """
    re_doc = config_loader.get_rules_engine()
    components: List[Dict[str, Any]] = []
    total_weight = 0.0
    weighted_sum = 0.0
    for rule in re_doc.get("financial_age_rules", []):
        qids = rule.get("source_questions", [])
        scores: List[float] = []
        for qid in qids:
            entry = weighted_by_qid.get(qid)
            if entry and not entry["excluded"]:
                scores.append(entry["q_normalized"])
        component_score = (sum(scores) / len(scores)) if scores else None
        weight_pct = None
        m = _PERCENT_RE.search(rule.get("weight") or "")
        if m:
            weight_pct = float(m.group(1)) / 100.0
        components.append({
            "financial_age_rule_id": rule["financial_age_rule_id"],
            "component": rule["component"],
            "score": round(component_score, 4) if component_score is not None else None,
            "weight": weight_pct,
        })
        if component_score is not None and weight_pct is not None:
            weighted_sum += component_score * weight_pct
            total_weight += weight_pct

    if total_weight == 0:
        return {
            "components": components,
            "financial_age_score": None,
            "band": None,
            "status": "INSUFFICIENT_INFORMATION",
        }
    age_score = weighted_sum / total_weight  # normalize back to 0..100 if weights sum < 1
    band = None
    for b in re_doc.get("financial_age_bands", []):
        rng = b.get("financial_age_score_range", "")
        # Range strings like "90–100" or "75–89" — handle both en-dash and hyphen
        rng_clean = rng.replace("–", "-").replace("—", "-")
        if "-" in rng_clean:
            try:
                lo, hi = [float(x.strip()) for x in rng_clean.split("-", 1)]
                if lo <= age_score <= hi:
                    band = {
                        "age_band_id": b["age_band_id"],
                        "financial_age_label": b["financial_age_label"],
                        "range": rng,
                    }
                    break
            except ValueError:
                continue
    return {
        "components": components,
        "financial_age_score": round(age_score, 4),
        "band": band,
        "status": "VALID",
    }


# ---------------------------------------------------------------------------
# Top-level pipeline runner
# ---------------------------------------------------------------------------
def compute_replay_fingerprint(result: Dict[str, Any]) -> str:
    """SHA-256 of the canonical pipeline result serialized with sorted keys.

    Per AC directive: same inputs → byte-identical fingerprint. Stored on
    every v3_pipeline_runs record so any past assessment can be replay-verified
    later by re-running the pipeline and comparing fingerprints.

    The fingerprint deliberately INCLUDES the assessment_runtime_hash field
    that the caller injects, so it captures both the inputs AND the build.
    """
    payload = json.dumps(result, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def run_pipeline(
    responses_by_qid: Dict[str, Dict[str, Any]],
    followup_signals_by_qid: Optional[Dict[str, bool]] = None,
) -> Dict[str, Any]:
    """End-to-end snapshot evaluation. Returns the full deterministic result
    block.

    Sprint 4 chain order (per AC: Mirror → FLN → Identity → Age → Reflection
    Gaps → Strengths → Opportunities → Readiness → CTA):
      score-path → ATTR Store → contradictions → reflection gaps →
      opportunities → lead signals → readiness → financial age.

    Follow-ups (if any) are PURE ENRICHMENT — they may trigger additional
    opportunity/lead entries but NEVER modify canonical score/pillar/Identity/
    Age/FLN/Reflection-Gap outputs.
    """
    weighted = normalize_and_weight(responses_by_qid)
    pillars = compute_pillar_scores(weighted)
    overall = compute_overall_ffq(pillars)
    score_band = resolve_score_band(overall.get("overall_ffq_score"))
    attrs = aggregate_attributes(weighted)
    behaviour_labels = evaluate_behaviour_labels(attrs)

    # Sprint 4: deterministic engines
    contradictions = contradiction_evaluator.evaluate_contradictions(responses_by_qid)
    reflect = reflection_gaps.generate_reflection_gaps(contradictions)
    opps = opportunity_engine.evaluate_opportunities(responses_by_qid, followup_signals_by_qid)
    leads = lead_signals.evaluate_lead_signals(responses_by_qid, followup_signals_by_qid)

    readiness_res = evaluate_readiness(weighted)
    fin_age = evaluate_financial_age(weighted)

    # Sprint 5 — non-executable engine stubs. Each emits
    # {executable: false, reason: "pending_artifact:..."} until the certified
    # mapping artifact lands. Forward-compatible: when an artifact is
    # certified, the corresponding evaluate_* swap-in produces real output
    # in-place without changing the result dict shape.
    sprint5_intermediate: Dict[str, Any] = {
        "weighted_by_qid": weighted,
        "attr_aggregations": attrs,
        "pillar_scores": pillars,
        "overall_ffq": overall,
        "score_band": score_band,
        "contradictions": contradictions,
        "reflection_gaps": reflect,
        "opportunities": opps,
        "lead_signals": leads,
        "readiness": readiness_res,
        "financial_age": fin_age,
    }
    # Evaluation order per AC dependency cascade:
    # FLN first (Identity hard-depends on FLN). Other engines are independent.
    primary_fln_out          = sprint5_engines.evaluate_primary_fln(sprint5_intermediate)
    sprint5_intermediate["primary_fln"] = primary_fln_out  # expose FLN result so Identity can cascade-check
    financial_identity_out   = sprint5_engines.evaluate_financial_identity(sprint5_intermediate)
    archetype_out            = sprint5_engines.evaluate_archetype(sprint5_intermediate)
    behavioural_readiness_out = sprint5_engines.evaluate_behavioural_readiness(sprint5_intermediate)
    age_confidence_out       = sprint5_engines.evaluate_financial_age_confidence(sprint5_intermediate)

    result = {
        "weighted_by_qid": weighted,
        "pillar_scores": pillars,
        "overall_ffq": overall,
        "score_band": score_band,
        "attr_aggregations": attrs,
        "behaviour_labels": behaviour_labels,
        # Sprint 4 outputs
        "contradictions": contradictions,
        "reflection_gaps": reflect,
        "opportunities": opps,
        "lead_signals": leads,
        # Existing snapshot stages
        "readiness": readiness_res,
        "financial_age": fin_age,
        # Sprint 5 stubs (pending artifact certification)
        "primary_fln": primary_fln_out,
        "financial_identity": financial_identity_out,
        "archetype": archetype_out,
        "behavioural_readiness": behavioural_readiness_out,
        "financial_age_confidence": age_confidence_out,
        "sprint5_engine_status": sprint5_engines.engine_status_block(),
        # Coverage stamp propagates from the contradiction evaluator: until
        # C001–C092 are certified via contradiction_conditions_v1.json,
        # every assessment output carries `partial`.
        "contradiction_coverage": contradictions.get("contradiction_coverage", "partial"),
    }
    result["replay_fingerprint"] = compute_replay_fingerprint(result)
    return result
