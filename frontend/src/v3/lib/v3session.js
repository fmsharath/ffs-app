/**
 * V3 session management.
 *
 * Per DCP-040 the canonical identity priority is:
 *   Authenticated User → Verified Email → Verified Mobile → Cookie / Device
 *
 * Sprint 1 only implements the bottom tier — anonymous cookie/device IDs
 * persisted in localStorage. Sprint 6 will layer email/mobile verification
 * on top. We never collect contact details before value delivery (DCP-035).
 */
const KEY_SESSION = "ffq_v3_session_id";
const KEY_ASSESSMENT = "ffq_v3_assessment_id";
const KEY_TRACE = "ffq_v3_trace_id";

function safeGet(key) {
  try {
    return typeof window !== "undefined" ? window.localStorage.getItem(key) : null;
  } catch {
    return null;
  }
}

function safeSet(key, value) {
  try {
    if (typeof window !== "undefined") window.localStorage.setItem(key, value);
  } catch {
    // Storage blocked (private mode etc.) — assessment will still work,
    // but resume won't survive across reloads. Honest degradation.
  }
}

function safeClear(key) {
  try {
    if (typeof window !== "undefined") window.localStorage.removeItem(key);
  } catch {
    // ignored
  }
}

function newId() {
  if (typeof crypto !== "undefined" && crypto.randomUUID) return crypto.randomUUID();
  return String(Date.now()) + Math.random().toString(36).slice(2);
}

export function getOrCreateSessionId() {
  let id = safeGet(KEY_SESSION);
  if (!id) {
    id = newId();
    safeSet(KEY_SESSION, id);
  }
  return id;
}

export function rememberAssessment(assessmentId, traceId) {
  safeSet(KEY_ASSESSMENT, assessmentId);
  safeSet(KEY_TRACE, traceId);
}

export function getRememberedAssessmentId() {
  return safeGet(KEY_ASSESSMENT);
}

export function getRememberedTraceId() {
  return safeGet(KEY_TRACE);
}

export function forgetAssessment() {
  safeClear(KEY_ASSESSMENT);
  safeClear(KEY_TRACE);
}
