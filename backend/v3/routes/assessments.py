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

from fastapi import APIRouter, Depends, HTTPException
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, Field

from ..config import loader as config_loader
from ..models import AssessmentSession, QuestionResponse, RuntimeTrace, ConfigVersion
from ..models.base import utcnow_iso
from ..security import rate_limit
from ..services import question_engine, attr_store, scoring_pipeline
from ..services import canonical_hash, runtime_hash
from ..services.attr_store import AttrAggregation
from ..services.followup_store import FollowupResponse
from ..services.sprint5_engines import SPRINT5_ENGINE_CATALOGUE


# ---------------------------------------------------------------------------
# DB handle — V3 collections only (v3_* prefix per master review §3)
# ---------------------------------------------------------------------------
_client = AsyncIOMotorClient(os.environ["MONGO_URL"])
_db = _client[os.environ["DB_NAME"]]

COL_SESSIONS = _db["v3_assessment_sessions"]
COL_RESPONSES = _db["v3_question_responses"]
COL_TRACE = _db["v3_runtime_trace"]
COL_LEDGER = _db["v3_config_versions"]
COL_ATTR_STORE = _db["v3_attr_aggregations"]  # Sprint 3: append-only ATTR Store
COL_PIPELINE_RUNS = _db["v3_pipeline_runs"]  # Sprint 3: snapshot evaluation results
COL_FOLLOWUPS = _db["v3_followup_responses"]  # Sprint 4: enrichment-only follow-ups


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
@router.post(
    "/assessments",
    response_model=CreateAssessmentResponse,
    dependencies=[Depends(rate_limit(key="assessments_create", limit=5, window_s=60))],
)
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

    # Version Ledger — Sprint 3 stamps every assessment with full provenance.
    # Per AC directive: manifest_sha + source_shas + assessment_runtime_hash
    # together produce a unique replay fingerprint.
    versions = config_loader.get_versions() if config_loader.is_booted() else {}
    sha_bundle = config_loader.get_sha_bundle() if config_loader.is_booted() else {}
    runtime_hash_legacy = (
        config_loader.compute_assessment_runtime_hash()
        if config_loader.is_booted() else None
    )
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
        manifest_sha=sha_bundle.get("manifest_sha"),
        ffq_master_json_sha=sha_bundle.get("ffq_master_json_sha"),
        ffq_master_source_sha=sha_bundle.get("ffq_master_source_sha"),
        cad_json_sha=sha_bundle.get("cad_json_sha"),
        cad_source_sha=sha_bundle.get("cad_source_sha"),
        rules_engine_json_sha=sha_bundle.get("rules_engine_json_sha"),
        rules_engine_source_sha=sha_bundle.get("rules_engine_source_sha"),
        gvd_json_sha=sha_bundle.get("gvd_json_sha"),
        gvd_source_sha=sha_bundle.get("gvd_source_sha"),
        assessment_runtime_hash=runtime_hash_legacy,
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
@router.post(
    "/assessments/{assessment_id}/responses",
    response_model=SaveResponseResponse,
    dependencies=[Depends(rate_limit(key="responses_save", limit=60, window_s=60))],
)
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


# ---------------------------------------------------------------------------
# POST /api/v3/assessments/{id}/finalize — Sprint 3 deterministic evaluation.
#
# Snapshot-only: refuses to run while the assessment is in_progress unless the
# caller explicitly opts into a snapshot evaluation (force=true). The pipeline
# is the single deterministic entry point — same inputs → identical outputs.
# Results are persisted to v3_attr_aggregations (append-only) + v3_pipeline_runs.
#
# Per Architecture Council: contradictions, opportunities, readiness, identity,
# FLN are evaluated on the SNAPSHOT, not incrementally during answering.
# ---------------------------------------------------------------------------
class FinalizeRequest(BaseModel):
    force: bool = Field(default=False, description="Allow evaluation while in_progress (for partial snapshots / dev).")


class FinalizeResponse(BaseModel):
    assessment_id: str
    pipeline_run_id: str
    assessment_runtime_hash: str
    replay_fingerprint: str
    # New (Sprint 5 prep, Backward Compatible): content-addressable integrity.
    # `canonical_outputs_hash` is SHA-256 over the canonicalized canonical_outputs
    # subobject. `runtime_hash` is the v1.0.0 composition; `runtime_hash_version`
    # identifies the recipe so historical rows can always be re-verified under
    # their original recipe. See /app/memory/ffq_v3_engine_activation_workflow.md
    canonical_outputs_hash: str
    runtime_hash: str
    runtime_hash_version: str
    contradiction_coverage: str
    overall_ffq: Dict[str, Any]
    score_band: Optional[Dict[str, Any]] = None
    pillar_scores: List[Dict[str, Any]]
    reflection_gaps: List[Dict[str, Any]]
    opportunity_stack: Dict[str, List[Dict[str, Any]]]
    lead_signals: List[Dict[str, Any]]  # client-safe subset
    readiness: List[Dict[str, Any]]
    financial_age: Dict[str, Any]
    # Sprint 5 — non-executable until governed artifacts certify
    primary_fln: Dict[str, Any]
    financial_identity: Dict[str, Any]
    archetype: Dict[str, Any]
    behavioural_readiness: Dict[str, Any]
    financial_age_confidence: Dict[str, Any]
    sprint5_engine_status: Dict[str, Dict[str, Any]]
    # Counts
    behaviour_labels_count: int
    attr_aggregations_count: int
    contradictions_fired_count: int
    contradictions_pending_structured_condition_count: int
    derivation_seq: int


class CaptureFollowupRequest(BaseModel):
    question_id: str = Field(...)
    signal_label: Optional[str] = Field(default=None)
    signal_value: Optional[bool] = Field(default=None,
        description="True = follow-up qualifies as a triggering enrichment signal.")
    payload: Dict[str, Optional[str]] = Field(default_factory=dict)


class CaptureFollowupResponse(BaseModel):
    assessment_id: str
    question_id: str
    followup_version_seq: int
    captured_at: str


@router.post(
    "/assessments/{assessment_id}/finalize",
    response_model=FinalizeResponse,
    dependencies=[Depends(rate_limit(key="assessments_finalize", limit=3, window_s=60))],
)
async def finalize_assessment(assessment_id: str, body: FinalizeRequest):
    _require_booted_config()
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")
    session = AssessmentSession.from_mongo(session_doc)

    if session.status != "completed" and not body.force:
        raise HTTPException(
            status_code=409,
            detail="assessment_not_completed_snapshot_required",
        )

    # Materialize the latest response per qid (server-side scores preserved).
    pipeline = [
        {"$match": {"assessment_id": assessment_id}},
        {"$sort": {"version_seq": -1}},
        {"$group": {"_id": "$question_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
    ]
    docs = await COL_RESPONSES.aggregate(pipeline).to_list(length=500)
    responses_by_qid = {d["question_id"]: d for d in docs}

    # Sprint 4: load latest follow-up signal per qid (enrichment only).
    fu_pipeline = [
        {"$match": {"assessment_id": assessment_id}},
        {"$sort": {"followup_version_seq": -1}},
        {"$group": {"_id": "$question_id", "doc": {"$first": "$$ROOT"}}},
        {"$replaceRoot": {"newRoot": "$doc"}},
    ]
    fu_docs = await COL_FOLLOWUPS.aggregate(fu_pipeline).to_list(length=500)
    followup_signals_by_qid: Dict[str, bool] = {
        d["question_id"]: bool(d.get("signal_value"))
        for d in fu_docs
        if d.get("signal_value") is True
    }

    # Run the snapshot pipeline (pure, deterministic).
    with observability.time_block("v3.finalize.pipeline_ms",
                                  assessment_id=assessment_id) as obs_pipe:
        result = scoring_pipeline.run_pipeline(responses_by_qid, followup_signals_by_qid)
        obs_pipe["attr_count"] = len(result.get("attr_aggregations", []))

    # Extract canonical_outputs (pure key-selection, no recomputation) and
    # compute the content-addressable hash. NO behavioural truth is derived
    # here — only existing deterministic outputs are hashed.
    with observability.time_block("v3.finalize.hash_ms",
                                  assessment_id=assessment_id):
        canonical_outputs = canonical_hash.extract_canonical_outputs(result)
        canonical_outputs_hash_value = canonical_hash.hash_canonical(canonical_outputs)

    # Compose v1.0.0 runtime hash from (manifest_sha + artifact_shas +
    # engine_versions + canonical_outputs_hash). The recipe is implemented
    # in services.runtime_hash and is versioned via runtime_hash_version
    # so future-version rows verify under their stored recipe.
    sha_bundle_for_hash = config_loader.get_sha_bundle()
    artifact_shas_for_hash = [
        v for k, v in sha_bundle_for_hash.items()
        if k.endswith("_json_sha") and v
    ]
    # Sprint 5 engines remain stubs at this PR (no engine activation). Their
    # versions are recorded as "0.0.0-stub" so the hash will change when any
    # engine activates. PIPELINE_VERSION captures scoring-pipeline behaviour.
    engine_versions_for_hash: List[tuple[str, str]] = [
        ("scoring_pipeline", scoring_pipeline.PIPELINE_VERSION),
    ] + [
        (engine_key, "0.0.0-stub") for engine_key in sorted(SPRINT5_ENGINE_CATALOGUE.keys())
    ]
    runtime_hash_value = runtime_hash.compute(
        manifest_sha=sha_bundle_for_hash.get("manifest_sha") or "",
        artifact_shas=artifact_shas_for_hash,
        engine_versions=engine_versions_for_hash,
        canonical_outputs_hash=canonical_outputs_hash_value,
    )

    # Persist ATTR aggregations — append-only.
    runtime_hash_legacy = config_loader.compute_assessment_runtime_hash()
    versions = config_loader.get_versions()
    # Next derivation_seq across all attribute_ids for this assessment.
    last = await COL_ATTR_STORE.find_one(
        {"assessment_id": assessment_id},
        sort=[("derivation_seq", -1)],
    )
    next_seq = (last["derivation_seq"] + 1) if last else 1

    if result["attr_aggregations"]:
        records = []
        for agg in result["attr_aggregations"]:
            rec = AttrAggregation(
                assessment_id=assessment_id,
                attribute_id=agg["attribute_id"],
                derivation_seq=next_seq,
                contributing_question_ids=agg["contributing_question_ids"],
                inputs=agg["inputs"],
                aggregated_value=agg["aggregated_value"],
                band=agg["band"],
                assessment_runtime_hash=runtime_hash_legacy,
                rules_engine_version=versions.get("rules_engine_version"),
                cad_version=versions.get("cad_version"),
            )
            records.append(rec.to_mongo())
        await COL_ATTR_STORE.insert_many(records)

    # Persist a single pipeline_runs record summarizing the whole snapshot.
    pipeline_run_id = str(uuid.uuid4())
    await COL_PIPELINE_RUNS.insert_one({
        "pipeline_run_id": pipeline_run_id,
        "assessment_id": assessment_id,
        "trace_id": session.trace_id,
        "assessment_runtime_hash": runtime_hash_legacy,
        "replay_fingerprint": result["replay_fingerprint"],
        # Sprint 5 prep — Backward Compatible additive fields.
        # `canonical_outputs` is a first-class subobject (write-once;
        # governance: never recomputed for this derivation_seq).
        # `canonical_outputs_hash` is the content-addressable integrity hash.
        # `runtime_hash` + `runtime_hash_version` carry the v1.0.0 composition
        # so this row can always be re-verified under its original recipe.
        "canonical_outputs": canonical_outputs,
        "canonical_outputs_hash": canonical_outputs_hash_value,
        "runtime_hash": runtime_hash_value,
        "runtime_hash_version": runtime_hash.RUNTIME_HASH_VERSION_CURRENT,
        "contradiction_coverage": result["contradiction_coverage"],
        "derivation_seq": next_seq,
        "overall_ffq": result["overall_ffq"],
        "score_band": result["score_band"],
        "pillar_scores": result["pillar_scores"],
        "behaviour_labels": result["behaviour_labels"],
        "readiness": result["readiness"],
        "financial_age": result["financial_age"],
        # Sprint 4 outputs (server-side store; keep full lead_signals_internal
        # for CRM/advisor flows. The /finalize response uses the client subset.)
        "contradictions": result["contradictions"],
        "reflection_gaps": result["reflection_gaps"]["reflection_gaps"],
        "opportunity_stack": result["opportunities"]["opportunity_stack"],
        "opportunities_full": result["opportunities"]["triggered"],
        "lead_signals_internal": result["lead_signals"]["lead_signals_internal"],
        # Sprint 5 stubs (executable: false until certified)
        "primary_fln": result["primary_fln"],
        "financial_identity": result["financial_identity"],
        "archetype": result["archetype"],
        "behavioural_readiness": result["behavioural_readiness"],
        "financial_age_confidence": result["financial_age_confidence"],
        "sprint5_engine_status": result["sprint5_engine_status"],
        "created_at": utcnow_iso(),
    })

    await _emit(assessment_id, session.trace_id, "metadata_warning", {
        "event": "pipeline_evaluated",
        "derivation_seq": next_seq,
        "overall_ffq_status": result["overall_ffq"]["status"],
        "behaviour_labels_count": len(result["behaviour_labels"]),
        "attr_count": len(result["attr_aggregations"]),
    })

    observability.increment("v3.finalize.served")
    observability.emit_event(
        "v3.finalize.completed",
        assessment_id=assessment_id,
        derivation_seq=next_seq,
        canonical_outputs_hash=canonical_outputs_hash_value,
    )

    return FinalizeResponse(
        assessment_id=assessment_id,
        pipeline_run_id=pipeline_run_id,
        assessment_runtime_hash=runtime_hash_legacy,
        replay_fingerprint=result["replay_fingerprint"],
        canonical_outputs_hash=canonical_outputs_hash_value,
        runtime_hash=runtime_hash_value,
        runtime_hash_version=runtime_hash.RUNTIME_HASH_VERSION_CURRENT,
        contradiction_coverage=result["contradiction_coverage"],
        overall_ffq=result["overall_ffq"],
        score_band=result["score_band"],
        pillar_scores=result["pillar_scores"],
        reflection_gaps=result["reflection_gaps"]["reflection_gaps"],
        opportunity_stack=result["opportunities"]["opportunity_stack"],
        lead_signals=result["lead_signals"]["lead_signals_client"],
        readiness=result["readiness"],
        financial_age=result["financial_age"],
        # Sprint 5 stubs
        primary_fln=result["primary_fln"],
        financial_identity=result["financial_identity"],
        archetype=result["archetype"],
        behavioural_readiness=result["behavioural_readiness"],
        financial_age_confidence=result["financial_age_confidence"],
        sprint5_engine_status=result["sprint5_engine_status"],
        # Counts
        behaviour_labels_count=len(result["behaviour_labels"]),
        attr_aggregations_count=len(result["attr_aggregations"]),
        contradictions_fired_count=result["contradictions"]["fired_count"],
        contradictions_pending_structured_condition_count=result["contradictions"]["pending_structured_condition_count"],
        derivation_seq=next_seq,
    )


# ---------------------------------------------------------------------------
# POST /api/v3/assessments/{id}/followups — Sprint 4 enrichment-only capture.
# Follow-up signals are ADDITIVE and NEVER mutate canonical outputs. They
# influence Opportunity / Lead trigger evaluation (additive) but do not
# change Identity / Age / FLN / Reflection Gaps / Score / ATTR Store.
# Append-only collection (followup_version_seq increments per qid).
# ---------------------------------------------------------------------------
@router.post(
    "/assessments/{assessment_id}/followups",
    response_model=CaptureFollowupResponse,
)
async def capture_followup(assessment_id: str, body: CaptureFollowupRequest):
    _require_booted_config()
    session_doc = await COL_SESSIONS.find_one({"assessment_id": assessment_id})
    if not session_doc:
        raise HTTPException(status_code=404, detail="Assessment not found")

    last = await COL_FOLLOWUPS.find_one(
        {"assessment_id": assessment_id, "question_id": body.question_id},
        sort=[("followup_version_seq", -1)],
    )
    next_seq = (last["followup_version_seq"] + 1) if last else 1

    rec = FollowupResponse(
        assessment_id=assessment_id,
        question_id=body.question_id,
        followup_version_seq=next_seq,
        signal_label=body.signal_label,
        signal_value=body.signal_value,
        payload=body.payload or {},
    )
    await COL_FOLLOWUPS.insert_one(rec.to_mongo())

    return CaptureFollowupResponse(
        assessment_id=assessment_id,
        question_id=body.question_id,
        followup_version_seq=next_seq,
        captured_at=rec.captured_at,
    )

