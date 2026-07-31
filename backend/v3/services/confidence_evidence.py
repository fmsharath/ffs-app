"""Confidence-evidence computation (Model A: Follow-Up Enrichment Signal).

Deterministic, pure helpers for the Financial Age Confidence engine.
This module contains NO thresholds, NO catalogue rules, and does NOT
activate the engine. It exists so that (a) the engine can call a single,
well-tested helper once the catalogue is CERTIFIED, and (b) xfailed
certification tests have a stable target to bind against.

Spec: /app/memory/recovery_drafts/confidence_engine_spec_v1.draft.md §2

Governance:
- No prose. No narrative. No AI. No threshold values.
- Fail-closed when the catalogue is SCAFFOLD (or absent) — never emits FEI.
- The eventual `applicable_when` / `completion_predicate` predicate grammar
  is intentionally NOT implemented here. This module defines the interface
  the certified predicates will plug into. Attempting to run FEI on a
  SCAFFOLD-tier catalogue raises `CatalogueNotCertifiedError`.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional


# ---------------------------------------------------------------------------
# Named exception. Keeps callers from treating "not certified" as a runtime
# error (it's an expected, governed state).
# ---------------------------------------------------------------------------
class CatalogueNotCertifiedError(RuntimeError):
    """Raised when FEI computation is attempted against a non-CERTIFIED
    followup catalogue. Callers MUST catch this and fail-closed.
    """


# ---------------------------------------------------------------------------
# Result envelope. Backward-compatible with a future non-null FEI payload.
# ---------------------------------------------------------------------------
def pending_fei(reason: str, missing_artifact: Optional[str] = None) -> Dict[str, Any]:
    """Standard fail-closed record. Never contains a numeric FEI value.

    reason precedence (most-specific wins):
      pending_artifact:followup_catalogue_v1.json  # catalogue not loaded
      catalogue_not_certified                       # catalogue loaded, SCAFFOLD tier
      catalogue_empty                               # CERTIFIED but zero authored followups
      thresholds_missing                            # catalogue OK, threshold table absent
    """
    return {
        "executable": False,
        "followup_enrichment_index": None,
        "eligible_available": None,
        "eligible_completed": None,
        "followup_evidence_gaps": None,
        "reason": reason,
        "missing_artifact": missing_artifact,
    }


# ---------------------------------------------------------------------------
# Applicability + completion — thin shims. Real predicate evaluation lands
# once the catalogue grammar is certified (currently pending under
# `q_band_grammar_spec_v1`). The shim is intentionally strict: any non-
# trivial predicate encountered while catalogue is SCAFFOLD must fail loud.
# ---------------------------------------------------------------------------
_ALLOWED_TRIVIAL = ({}, {"note": ""}, None)


def _is_trivial_predicate(pred: Any) -> bool:
    """A predicate is "trivial" only when it explicitly matches one of the
    known placeholder shapes emitted by the scaffold. Any other value MUST
    fail loud — the scaffold refuses to guess.
    """
    if pred is None:
        return True
    if isinstance(pred, dict):
        if not pred:
            return True
        if set(pred.keys()) == {"note"}:
            return True
    return False


def _evaluate_predicate(pred: Any, ctx: Dict[str, Any]) -> bool:
    """Placeholder evaluator — refuses to guess.

    Raises when asked to evaluate anything other than a trivial placeholder,
    because predicate grammar is not yet certified. Once the certified
    grammar lands, this function becomes the single dispatch point.
    """
    if _is_trivial_predicate(pred):
        # A trivial predicate has no discriminative power; treated as False
        # by convention — a scaffold-tier followup can NEVER count as
        # "applicable" or "completed" until certified.
        return False
    raise CatalogueNotCertifiedError(
        "Cannot evaluate follow-up predicate: catalogue predicate grammar "
        "is not yet certified. This function is only callable when the "
        "catalogue reaches status='CERTIFIED' AND predicate grammar "
        "(q_band_grammar_spec_v1) is authored."
    )


# ---------------------------------------------------------------------------
# FEI (per confidence_engine_spec_v1.draft.md §2.2)
#
#   FEI = eligible_completed / eligible_available
#
# Vacuous-max convention (§3.3): if eligible_available == 0, FEI = 1.0.
# ---------------------------------------------------------------------------
def compute_followup_enrichment_index(
    *,
    catalogue: Optional[Dict[str, Any]],
    catalogue_status: Optional[str],
    primary_responses: List[Dict[str, Any]],
    followup_responses: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """Compute FEI + evidence gaps deterministically.

    Fail-closed contract:
      catalogue is None                     → pending_fei("pending_artifact:followup_catalogue_v1.json", ...)
      catalogue_status != "CERTIFIED"       → pending_fei("catalogue_not_certified")
      catalogue["followups"] is empty       → pending_fei("catalogue_empty")

    Otherwise (once the catalogue is authored + certified), returns:
      {
        "executable": True,
        "followup_enrichment_index": float in [0.0, 1.0],
        "eligible_available": int,
        "eligible_completed": int,
        "followup_evidence_gaps": sorted list[str] of applicable-but-uncompleted qids,
        "reason": None,
      }
    """
    if catalogue is None:
        return pending_fei(
            "pending_artifact:followup_catalogue_v1.json",
            missing_artifact="followup_catalogue_v1.json",
        )
    if catalogue_status != "CERTIFIED":
        return pending_fei("catalogue_not_certified",
                           missing_artifact="followup_catalogue_v1.json")
    followups = catalogue.get("followups") or []
    if not followups:
        return pending_fei("catalogue_empty",
                           missing_artifact="followup_catalogue_v1.json")

    # ── Certified path (reachable only after AC ratification). ─────────
    primary_ctx = {"responses": primary_responses}
    followup_by_qid: Dict[str, Dict[str, Any]] = {}
    for fu in followup_responses or []:
        qid = fu.get("question_id")
        if qid:
            followup_by_qid[qid] = fu

    eligible_available = 0
    eligible_completed = 0
    gaps: List[str] = []

    for entry in followups:
        applicable = _evaluate_predicate(entry.get("applicable_when"), primary_ctx)
        if not applicable:
            continue
        eligible_available += 1
        qid = entry.get("question_id")
        fu_row = followup_by_qid.get(qid, {})
        completed = _evaluate_predicate(
            entry.get("completion_predicate"),
            {"signal_value": fu_row.get("signal_value"),
             "signal_label": fu_row.get("signal_label")},
        )
        if completed:
            eligible_completed += 1
        else:
            gaps.append(entry.get("followup_id") or qid or "?")

    if eligible_available == 0:
        # §3.3 vacuous max — no applicable follow-ups → FEI := 1.0
        fei = 1.0
    else:
        fei = eligible_completed / eligible_available

    return {
        "executable": True,
        "followup_enrichment_index": float(fei),
        "eligible_available": eligible_available,
        "eligible_completed": eligible_completed,
        "followup_evidence_gaps": sorted(gaps),
        "reason": None,
    }
