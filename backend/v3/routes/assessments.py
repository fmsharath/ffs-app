"""Assessment lifecycle routes — Sprint 1 surface.

POST /api/v3/assessments                       create assessment + session + trace
GET  /api/v3/assessments/{assessment_id}       resume snapshot
POST /api/v3/assessments/{assessment_id}/responses    save one answer (append-only)
POST /api/v3/assessments/{assessment_id}/complete     mark complete (placeholder)

Sprint 1 ships these with zero behavioural logic — pure persistence + trace.
Sprint 2 will overload /responses with N/A handling + progress recalculation
against the real eligible-question count.
"""
import os
import uuid
from typing import List, Optional

from fastapi import APIRouter, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

from ..models import AssessmentSession, QuestionResponse, RuntimeTrace, ConfigVersion
from ..models.base import utcnow_iso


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
    raw_value: Optional[str] = None
    is_na: bool = False
    na_reason: Optional[str] = None  # Per DCP-aligned F4: flag-only in V1 — accepted but not surfaced in UI.


class SaveResponseResponse(BaseModel):
    accepted: bool
    version_seq: int
    current_index: int
    progress_pct: float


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
    assessment_id = str(uuid.uuid4())
    trace_id = str(uuid.uuid4())
    session_id = body.session_id or str(uuid.uuid4())

    session = AssessmentSession(
        assessment_id=assessment_id,
        trace_id=trace_id,
        session_id=session_id,
        identity_tier=body.identity_tier,
        identity_ref=body.identity_ref,
    )
    await COL_SESSIONS.insert_one(session.to_mongo())

    # Version Ledger record — Sprint 1 leaves config versions null per spec.
    ledger = ConfigVersion(
        assessment_id=assessment_id,
        build_hash=os.environ.get("BUILD_HASH"),
    )
    await COL_LEDGER.insert_one(ledger.to_mongo())

    # Emit the foundational events for this lifecycle.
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
        {"$project": {"_id": 0}},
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
# POST /api/v3/assessments/{id}/responses — append a response (DCP-039)
# ---------------------------------------------------------------------------
@router.post("/assessments/{assessment_id}/responses", response_model=SaveResponseResponse)
async def save_response(assessment_id: str, body: SaveResponseRequest):
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")
    session = AssessmentSession.from_mongo(session_doc)

    # Determine next version_seq for this (assessment, question) — append-only.
    last = await COL_RESPONSES.find_one(
        {"assessment_id": assessment_id, "question_id": body.question_id},
        sort=[("version_seq", -1)],
    )
    next_seq = (last["version_seq"] + 1) if last else 1

    response = QuestionResponse(
        assessment_id=assessment_id,
        trace_id=session.trace_id,
        question_id=body.question_id,
        version_seq=next_seq,
        raw_value=body.raw_value,
        is_na=body.is_na,
        excluded_from_scoring=body.is_na,
        na_reason=body.na_reason,
    )
    await COL_RESPONSES.insert_one(response.to_mongo())

    # Sprint 1: progress is just answered-questions / known-total. Real eligible
    # progress lands in Sprint 2 with the Question Engine. We never display
    # "X of N"; we surface percent only (per Sprint 2 rule, enforced from day 1).
    answered_q_ids = await COL_RESPONSES.distinct(
        "question_id", {"assessment_id": assessment_id}
    )
    new_index = max(session.current_index, len(answered_q_ids))
    # Sprint 1 has no real eligible count — keep progress at 0 until Sprint 2
    # populates eligible_question_count. We still emit the event so the trace
    # is honest about progress mechanics being in placeholder state.
    new_pct = session.progress_pct
    if session.eligible_question_count:
        new_pct = round(min(100.0, (len(answered_q_ids) / session.eligible_question_count) * 100), 1)

    await COL_SESSIONS.update_one(
        {"assessment_id": assessment_id},
        {"$set": {
            "current_index": new_index,
            "progress_pct": new_pct,
            "updated_at": utcnow_iso(),
        }},
    )

    await _emit(assessment_id, session.trace_id, "response_saved", {
        "question_id": body.question_id,
        "version_seq": next_seq,
        "is_na": body.is_na,
    })
    await _emit(assessment_id, session.trace_id, "assessment_progress_updated", {
        "current_index": new_index,
        "progress_pct": new_pct,
    })

    return SaveResponseResponse(
        accepted=True,
        version_seq=next_seq,
        current_index=new_index,
        progress_pct=new_pct,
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
