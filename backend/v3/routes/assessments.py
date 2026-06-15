"""Assessment lifecycle routes — Sprint 1 + Sprint 2 surface.

Sprint 1: pure persistence + trace.
Sprint 2 adds:
  GET  /api/v3/assessments/{id}/render           current/next stripped question
  GET  /api/v3/assessments/{id}/render/{order}   render by display_order (Back nav)
  POST /api/v3/assessments/{id}/responses        now: option_id-based, server-side score lookup, N/A handling
"""
import os
import uuid
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

from ..config import loader as config_loader
from ..models import AssessmentSession, QuestionResponse, RuntimeTrace, ConfigVersion
from ..models.base import utcnow_iso
from ..services import question_engine


# ---------------------------------------------------------------------------
# DB handle — V3 collections only (v3_* prefix per master review §3)
# ---------------------------------------------------------------------------
_client = AsyncIOMotorClient(os.environ["MONGO_URL"])
_db = _client[os.environ["DB_NAME"]]

COL_SESSIONS = _db["v3_assessment_sessions"]
COL_RESPONSES = _db["v3_question_responses"]
COL_TRACE = _db["v3_runtime_trace"]
COL_LEDGER = _db["v3_config_versions"]


router = APIRouter()


# ---------------------------------------------------------------------------
# Boot gate — every Sprint 2+ route refuses to serve if the loader didn't
# validate green at startup. This is the DCP-046 fail-closed surface.
# ---------------------------------------------------------------------------
def _require_booted_config():
    if not config_loader.is_booted():
        raise HTTPException(
            status_code=503,
            detail="ffq_v3_config_not_loaded",
        )


# ---------------------------------------------------------------------------
# Trace helper — Sprint 1 fire-and-forget event emitter (backend-side).
# ---------------------------------------------------------------------------
async def _emit(assessment_id: str, trace_id: str, event_type: str, payload: dict | None = None) -> None:
    event = RuntimeTrace(
        assessment_id=assessment_id,
        trace_id=trace_id,
        event_type=event_type,
        payload=payload or {},
        source="backend",
    )
    await COL_TRACE.insert_one(event.to_mongo())


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class CreateAssessmentRequest(BaseModel):
    session_id: Optional[str] = Field(default=None, description="Client-managed browser session id; created if absent.")
    identity_tier: str = Field(default="cookie")
    identity_ref: Optional[str] = Field(default=None)


class CreateAssessmentResponse(BaseModel):
    assessment_id: str
    trace_id: str
    session_id: str
    status: str
    current_index: int
    progress_pct: float
    created_at: str


class SaveResponseRequest(BaseModel):
    question_id: str
    option_id: Optional[str] = Field(default=None, description="Opaque option token, e.g. 'opt_3'. Required unless is_na.")
    is_na: bool = False
    # na_reason is accepted but persisted as-is (DCP F4: flag-only in V1).
    na_reason: Optional[str] = None


class SaveResponseResponse(BaseModel):
    accepted: bool
    version_seq: int
    current_index: int
    progress_pct: float
    rejection_reason: Optional[str] = None


class AssessmentSnapshot(BaseModel):
    assessment_id: str
    trace_id: str
    session_id: str
    status: str
    current_index: int
    progress_pct: float
    created_at: str
    updated_at: str
    responses: List[dict] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# POST /api/v3/assessments — create
# ---------------------------------------------------------------------------
@router.post("/assessments", response_model=CreateAssessmentResponse)
async def create_assessment(body: CreateAssessmentRequest):
    _require_booted_config()
    assessment_id = str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    session_id = body.session_id or str(uuid.uuid4())

    # Sprint 2: eligible question count comes from the loaded config (linear).
    eligible_count = config_loader.get_eligible_question_count() if config_loader.is_booted() else None

    session = AssessmentSession(
        assessment_id=assessment_id,
        trace_id=trace_id,
        session_id=session_id,
        identity_tier=body.identity_tier,
        identity_ref=body.identity_ref,
        eligible_question_count=eligible_count,
    )
    await COL_SESSIONS.insert_one(session.to_mongo())

    # Version Ledger — Sprint 2 freezes ffq_master_version + constitution_version.
    # Other configs land in their own sprints with their own version locks.
    versions = config_loader.get_versions() if config_loader.is_booted() else {}
    ledger = ConfigVersion(
        assessment_id=assessment_id,
        ffq_master_version=versions.get("ffq_master_version"),
        rules_engine_version=versions.get("rules_engine_version"),
        cad_version=versions.get("cad_version"),
        dimm_version=versions.get("dimm_version"),
        ctt_version=versions.get("ctt_version"),
        ainc_version=versions.get("ainc_version"),
        gvd_version=versions.get("gvd_version"),
        constitution_version=versions.get("constitution_version"),
        build_hash=os.environ.get("BUILD_HASH"),
    )
    await COL_LEDGER.insert_one(ledger.to_mongo())

    await _emit(assessment_id, trace_id, "assessment_started", {"identity_tier": body.identity_tier})
    await _emit(assessment_id, trace_id, "session_created", {"session_id": session_id})

    return CreateAssessmentResponse(
        assessment_id=assessment_id,
        trace_id=trace_id,
        session_id=session_id,
        status=session.status,
        current_index=session.current_index,
        progress_pct=session.progress_pct,
        created_at=session.created_at,
    )


# ---------------------------------------------------------------------------
# GET /api/v3/assessments/{id} — resume snapshot
# ---------------------------------------------------------------------------
@router.get("/assessments/{assessment_id}", response_model=AssessmentSnapshot)
async def get_assessment(assessment_id: str):
    doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Assessment not found")
    session = AssessmentSession.from_mongo(doc)

    # Surface only the latest response per question (materialized current state).
    pipeline = [
        {"$match": {"assessment_id": assessment_id}},
        {"$sort": {"version_seq": -1}},
        {"$group": {"_id": "$question_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
        # CRITICAL: strip server-side fields (e.g. normalized_score) before
        # returning to the client. Score isolation contract.
        {"$project": {"_id": 0, "normalized_score": 0}},
    ]
    responses = await COL_RESPONSES.aggregate(pipeline).to_list(length=200)

    await _emit(assessment_id, session.trace_id, "session_resumed", {"current_index": session.current_index})

    return AssessmentSnapshot(
        assessment_id=session.assessment_id,
        trace_id=session.trace_id,
        session_id=session.session_id,
        status=session.status,
        current_index=session.current_index,
        progress_pct=session.progress_pct,
        created_at=session.created_at,
        updated_at=session.updated_at,
        responses=responses,
    )


# ---------------------------------------------------------------------------
# Internal helper: latest-response-per-qid materializer (append-history aware)
# ---------------------------------------------------------------------------
async def _latest_responses_by_qid(assessment_id: str) -> Dict[str, Dict[str, Any]]:
    pipeline = [
        {"$match": {"assessment_id": assessment_id}},
        {"$sort": {"version_seq": -1}},
        {"$group": {"_id": "$question_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
        {"$project": {"_id": 0}},
    ]
    docs = await COL_RESPONSES.aggregate(pipeline).to_list(length=500)
    return {d["question_id"]: d for d in docs}


# ---------------------------------------------------------------------------
# POST /api/v3/assessments/{id}/responses — Sprint 2: option_id-driven save.
# ---------------------------------------------------------------------------
@router.post("/assessments/{assessment_id}/responses", response_model=SaveResponseResponse)
async def save_response(assessment_id: str, body: SaveResponseRequest):
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")
    session = AssessmentSession.from_mongo(session_doc)

    # Validate question exists in loaded config — never accept a question the engine doesn't know.
    if not config_loader.get_question_by_id(body.question_id):
        raise HTTPException(status_code=400, detail="unknown_question_id")

    # Normalize the selection using the Question Engine (server-side score lookup).
    norm = question_engine.normalize_response(
        question_id=body.question_id,
        option_id=body.option_id,
        is_na=body.is_na,
    )
    if norm["rejection_reason"]:
        # Trace the rejection and refuse the save.
        await _emit(assessment_id, session.trace_id, "metadata_warning", {
            "rejection_reason": norm["rejection_reason"],
            "question_id": body.question_id,
        })
        return SaveResponseResponse(
            accepted=False, version_seq=0, current_index=session.current_index,
            progress_pct=session.progress_pct, rejection_reason=norm["rejection_reason"],
        )

    # Append-history per DCP-039.
    last = await COL_RESPONSES.find_one(
        {"assessment_id": assessment_id, "question_id": body.question_id},
        sort=[("version_seq", -1)],
    )
    next_seq = (last["version_seq"] + 1) if last else 1

    # Persist the response. raw_value stores the opaque option_id (server-side dict
    # also gets the normalized score; the score is NEVER sent to clients).
    response = QuestionResponse(
        assessment_id=assessment_id,
        trace_id=session.trace_id,
        question_id=body.question_id,
        version_seq=next_seq,
        raw_value=body.option_id if not body.is_na else None,
        is_na=body.is_na,
        excluded_from_scoring=norm["excluded_from_scoring"],
        na_reason=body.na_reason,
    )
    doc = response.to_mongo()
    doc["normalized_score"] = norm["score"]  # server-side only column, never serialized
    await COL_RESPONSES.insert_one(doc)

    # Trace the lifecycle.
    if body.is_na:
        await _emit(assessment_id, session.trace_id, "n_a_selected", {
            "question_id": body.question_id, "version_seq": next_seq,
        })
    await _emit(assessment_id, session.trace_id, "response_recorded", {
        "question_id": body.question_id, "version_seq": next_seq, "is_na": body.is_na,
    })
    await _emit(assessment_id, session.trace_id, "response_normalized", {
        "question_id": body.question_id, "excluded_from_scoring": norm["excluded_from_scoring"],
    })

    # Follow-up trigger evaluation (Sprint 2: trace only).
    triggers = question_engine.get_follow_up_trigger_status(body.question_id, norm["score"])
    await _emit(assessment_id, session.trace_id, "follow_up_trigger_checked", {
        "question_id": body.question_id, "triggers": triggers,
    })

    # Route evaluation (Sprint 2: linear).
    await _emit(assessment_id, session.trace_id, "route_evaluated", {
        "policy": config_loader.get_routing_policy(),
    })

    # Progress recompute against eligible count from loaded config.
    latest = await _latest_responses_by_qid(assessment_id)
    next_order, pct = question_engine.compute_progress(latest)
    await COL_SESSIONS.update_one(
        {"assessment_id": assessment_id},
        {"$set": {"current_index": next_order - 1, "progress_pct": pct, "updated_at": utcnow_iso()}},
    )
    await _emit(assessment_id, session.trace_id, "progress_updated", {
        "current_display_order": next_order, "progress_pct": pct,
    })

    return SaveResponseResponse(
        accepted=True, version_seq=next_seq,
        current_index=next_order - 1, progress_pct=pct,
    )


# ---------------------------------------------------------------------------
# GET /api/v3/assessments/{id}/render — stripped client view of next question
# ---------------------------------------------------------------------------
class RenderResponse(BaseModel):
    assessment_id: str
    progress_pct: float
    eligible_count: int
    answered_count: int
    is_complete: bool
    question: Optional[Dict[str, Any]] = None  # stripped client view; null when complete


@router.get("/assessments/{assessment_id}/render", response_model=RenderResponse)
async def render_current(assessment_id: str):
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")
    session = AssessmentSession.from_mongo(session_doc)

    latest = await _latest_responses_by_qid(assessment_id)
    client_view = question_engine.get_next_client_view(latest)
    next_order, pct = question_engine.compute_progress(latest)
    total = config_loader.get_eligible_question_count()

    if client_view:
        await _emit(assessment_id, session.trace_id, "question_rendered", {
            "question_id": client_view["question_id"],
            "display_order": client_view["display_order"],
        })

    return RenderResponse(
        assessment_id=assessment_id, progress_pct=pct,
        eligible_count=total, answered_count=len(latest),
        is_complete=(client_view is None),
        question=client_view,
    )


@router.get("/assessments/{assessment_id}/render/{display_order}", response_model=RenderResponse)
async def render_by_order(assessment_id: str, display_order: int):
    """Back-navigation: render a specific question by its display_order."""
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")
    session = AssessmentSession.from_mongo(session_doc)

    client_view = question_engine.get_client_view_by_display_order(display_order)
    if not client_view:
        raise HTTPException(status_code=404, detail="display_order out of range")

    latest = await _latest_responses_by_qid(assessment_id)
    _, pct = question_engine.compute_progress(latest)
    total = config_loader.get_eligible_question_count()

    await _emit(assessment_id, session.trace_id, "question_rendered", {
        "question_id": client_view["question_id"],
        "display_order": display_order,
        "via": "back_nav",
    })

    return RenderResponse(
        assessment_id=assessment_id, progress_pct=pct,
        eligible_count=total, answered_count=len(latest),
        is_complete=False, question=client_view,
    )


# ---------------------------------------------------------------------------
# POST /api/v3/assessments/{id}/complete — placeholder (Sprint 1 only)
# Sprint 3+ will gate this on Rules Engine validation; for now it just flips
# status so the Done screen has something honest to read.
# ---------------------------------------------------------------------------
class CompleteResponse(BaseModel):
    assessment_id: str
    status: str
    completed_at: str


@router.post("/assessments/{assessment_id}/complete", response_model=CompleteResponse)
async def complete_assessment(assessment_id: str):
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")

    now = utcnow_iso()
    await COL_SESSIONS.update_one(
        {"assessment_id": assessment_id},
        {"$set": {"status": "completed", "completed_at": now, "updated_at": now}},
    )
    return CompleteResponse(assessment_id=assessment_id, status="completed", completed_at=now)
