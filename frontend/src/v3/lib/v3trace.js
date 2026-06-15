/**
 * V3 Runtime Trace emitter — fire-and-forget.
 *
 * Sprint 1 catalog (must match backend SPRINT1_EVENTS):
 *   assessment_started, session_created, question_viewed,
 *   response_saved, assessment_progress_updated, session_resumed
 *
 * The backend silently drops unknown event types, so the client is never
 * blocked by trace failures. Telemetry must never alarm the user.
 */
import { v3api } from "./v3api";

export function emitV3Trace(assessmentId, traceId, eventType, payload = {}) {
  if (!assessmentId || !traceId || !eventType) return;
  v3api
    .post("/trace", {
      assessment_id: assessmentId,
      trace_id: traceId,
      event_type: eventType,
      payload,
      source: "frontend",
    })
    .catch(() => {
      // Intentional: analytics is fire-and-forget. Failures (offline,
      // blocked, ad-blocker, whitelist miss) must never bubble.
    });
}
