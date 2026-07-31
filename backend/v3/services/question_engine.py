"""Question Engine — server-side only orchestration.

Consumes the loaded ffq_master config (via config.loader) and the persisted
session/response state (via mongo collections). Produces:
  - The next question to render (as a STRIPPED client view)
  - The progress signal (% based on eligible questions, never X-of-N)
  - Normalized score per saved response (server-side only)

Per DCP-046 + the score-isolation contract:
  - Frontend NEVER receives `score`, `primary_attr_id`, `primary_di_id`,
    coach copy, lead signals, or any governance text.
  - Selection round-trip uses opaque `option_id` (e.g. "opt_5").
  - Server resolves option_id → score via config.loader.resolve_option_score.

Sprint 2: linear traversal only (routing metadata absent — logged at boot).
Sprint 3+ will introduce routing evaluation here.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from ..config import loader as config_loader


def get_next_client_view(latest_responses_by_qid: Dict[str, Dict[str, Any]]) -> Optional[Dict[str, Any]]:
    """Return the stripped client view of the next question to render, or
    None if the assessment is complete.

    latest_responses_by_qid : { question_id -> latest QuestionResponse dict }
    """
    total = config_loader.get_question_count()
    # Find the first display_order not yet answered (in linear flow).
    for order in range(1, total + 1):
        q = config_loader.get_question_by_display_order(order)
        if q is None:
            continue
        qid = q["question_id"]
        if qid not in latest_responses_by_qid:
            return config_loader.get_client_view(qid)
    return None


def get_client_view_by_display_order(display_order: int) -> Optional[Dict[str, Any]]:
    """For Back-navigation: render a specific question by display_order."""
    q = config_loader.get_question_by_display_order(display_order)
    if not q:
        return None
    return config_loader.get_client_view(q["question_id"])


def compute_progress(
    latest_responses_by_qid: Dict[str, Dict[str, Any]]
) -> Tuple[int, float]:
    """Returns (current_display_order, progress_pct).

    current_display_order = the display_order of the next unanswered question,
                            or total+1 when assessment is complete.
    progress_pct           = answered / eligible × 100, 1-decimal rounded.
    """
    total = config_loader.get_question_count()
    answered = sum(1 for q in latest_responses_by_qid.values() if q is not None)
    # Next unanswered position
    next_order = total + 1
    for order in range(1, total + 1):
        q = config_loader.get_question_by_display_order(order)
        if q and q["question_id"] not in latest_responses_by_qid:
            next_order = order
            break
    pct = round(min(100.0, (answered / total) * 100), 1) if total else 0.0
    return next_order, pct


def normalize_response(
    question_id: str,
    option_id: Optional[str],
    is_na: bool,
) -> Dict[str, Any]:
    """Convert a raw client selection into the canonical normalized form.

    Returns a dict with: score (int|None), excluded_from_scoring (bool),
    rejection_reason (str|None). If option_id is unknown for a non-N/A
    selection, returns rejection_reason set — caller must NOT persist a
    response and should surface the rejection to the client.
    """
    if is_na:
        return {
            "score": None,
            "excluded_from_scoring": True,
            "rejection_reason": None,
        }
    if option_id is None:
        return {
            "score": None,
            "excluded_from_scoring": False,
            "rejection_reason": "option_id_required_when_not_na",
        }
    score = config_loader.resolve_option_score(question_id, option_id)
    if score is None:
        return {
            "score": None,
            "excluded_from_scoring": False,
            "rejection_reason": "unknown_option_id_for_question",
        }
    return {
        "score": score,
        "excluded_from_scoring": False,
        "rejection_reason": None,
    }


def get_follow_up_trigger_status(question_id: str, score: Optional[int]) -> List[Dict[str, Any]]:
    """Evaluate which follow-up slots should fire given a saved score.

    Sprint 2 is shell-only: we evaluate trigger strings literally to detect
    which slot is 'Always' (always fires) vs score-conditional like
    'Score 5 to 7' / 'Score 1 to 4' / 'Score 4 or below'. The actual
    *capture* of follow-up responses lands in Sprint 3+ — for now, we emit
    the trace event for auditability.
    """
    q = config_loader.get_question_by_id(question_id)
    if not q:
        return []
    out = []
    for fu in q.get("follow_ups", []):
        trig = (fu.get("trigger") or "").strip()
        if not trig:
            continue
        fires = False
        reason = ""
        if trig.lower() == "always":
            fires = True
            reason = "always"
        elif score is None:
            fires = False
            reason = "no_score_yet"
        else:
            tl = trig.lower()
            if "5 to 7" in tl and 5 <= score <= 7:
                fires = True
                reason = "in_range_5_to_7"
            elif "1 to 4" in tl and 1 <= score <= 4:
                fires = True
                reason = "in_range_1_to_4"
            elif "4 or below" in tl and score <= 4:
                fires = True
                reason = "le_4"
            else:
                fires = False
                reason = "trigger_not_matched"
        out.append({
            "slot": fu["slot"],
            "trigger": trig,
            "fires": fires,
            "reason": reason,
        })
    return out
