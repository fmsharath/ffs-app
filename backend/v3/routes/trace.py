"""Runtime Trace ingestion route.

Frontend emits trace events fire-and-forget. Sprint 1 limits accepted
event_types to the Sprint 1 catalog (assessment_started, session_created,
question_viewed, response_saved, assessment_progress_updated, session_resumed).
Unknown events are silently dropped — the same defensive pattern as
/app/backend/events.py in the live build.
"""
import os
from typing import Any, Dict, Optional

from fastapi import APIRouter
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

from ..models import RuntimeTrace
from ..models.trace import SPRINT1_EVENTS


_client = AsyncIOMotorClient(os.environ["MONGO_URL"])
_db = _client[os.environ["DB_NAME"]]
COL_TRACE = _db["v3_runtime_trace"]


router = APIRouter()


class EmitTraceRequest(BaseModel):
    assessment_id: str
    trace_id: str
    event_type: str
    payload: Dict[str, Any] = Field(default_factory=dict)
    source: str = "frontend"


class EmitTraceResponse(BaseModel):
    accepted: bool
    event_type: Optional[str] = None
    reason: Optional[str] = None


# Whitelist of accepted event types at this sprint. Sprints 2+ extend this set.
ACCEPTED_EVENTS = SPRINT1_EVENTS


@router.post("/trace", response_model=EmitTraceResponse)
async def emit_trace(body: EmitTraceRequest):
    if body.event_type not in ACCEPTED_EVENTS:
        # Silent drop matches the live build pattern; honest response shape
        # so the client can log if it wants to.
        return EmitTraceResponse(accepted=False, reason="event_type_not_whitelisted_in_sprint_1")

    event = RuntimeTrace(
        assessment_id=body.assessment_id,
        trace_id=body.trace_id,
        event_type=body.event_type,
        payload=body.payload,
        source=body.source,
    )
    await COL_TRACE.insert_one(event.to_mongo())
    return EmitTraceResponse(accepted=True, event_type=body.event_type)
