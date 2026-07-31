/**
 * V3 · lightweight product analytics client.
 *
 * Deterministic, PII-free. No third-party trackers. All events go to the
 * V3 backend at /api/v3/analytics/event. Session id is a per-tab random
 * token stored in sessionStorage — cleared automatically when the tab
 * closes.
 */
import { v3api } from "./v3api";

const SESSION_STORAGE_KEY = "v3_session_id";
const RETURN_VISIT_STORAGE_KEY = "v3_last_visit_iso";

function _randomId() {
  if (typeof crypto !== "undefined" && crypto.getRandomValues) {
    const buf = new Uint8Array(16);
    crypto.getRandomValues(buf);
    return Array.from(buf).map((b) => b.toString(16).padStart(2, "0")).join("");
  }
  return Math.random().toString(36).slice(2) + Math.random().toString(36).slice(2);
}

export function getSessionId() {
  if (typeof window === "undefined") return "server_ssr_no_session";
  try {
    let id = window.sessionStorage.getItem(SESSION_STORAGE_KEY);
    if (!id) {
      id = _randomId();
      window.sessionStorage.setItem(SESSION_STORAGE_KEY, id);
    }
    return id;
  } catch (_e) {
    return _randomId();
  }
}

/** Fire-and-forget event emit. Never throws; never blocks UI. */
export async function trackEvent(eventName, opts = {}) {
  try {
    const payload = {
      event_name: eventName,
      session_id: getSessionId(),
      assessment_id: opts.assessmentId ?? null,
      meta: opts.meta ?? {},
    };
    await v3api.post("/analytics/event", payload);
  } catch (_e) {
    // Swallow — analytics never gates user flow.
  }
}

/**
 * Fire a return_visit event if the user has been away more than 30 minutes.
 * Deterministic: uses localStorage timestamp; no cross-device linkage.
 */
export function markVisitAndDetectReturn(assessmentId = null) {
  try {
    const nowIso = new Date().toISOString();
    const prev = window.localStorage.getItem(RETURN_VISIT_STORAGE_KEY);
    window.localStorage.setItem(RETURN_VISIT_STORAGE_KEY, nowIso);
    if (!prev) return false;
    const gapMs = Date.now() - Date.parse(prev);
    if (gapMs > 30 * 60 * 1000) {
      trackEvent("return_visit", {
        assessmentId,
        meta: { gap_minutes: Math.round(gapMs / 60000) },
      });
      return true;
    }
  } catch (_e) {
    // ignore
  }
  return false;
}
