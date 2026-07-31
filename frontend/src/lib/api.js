import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
// Versioned namespace — /api/v1 is a transparent alias of /api today.
// Lets us evolve a public/B2B Score API surface later without rewriting clients.
export const API = `${BACKEND_URL}/api/v1`;

export const api = axios.create({
  baseURL: API,
  withCredentials: true,
});

export function formatApiErrorDetail(detail) {
  if (detail == null) return "Something went wrong. Please try again.";
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail))
    return detail
      .map((e) => (e && typeof e.msg === "string" ? e.msg : JSON.stringify(e)))
      .filter(Boolean)
      .join(" ");
  if (detail && typeof detail.msg === "string") return detail.msg;
  return String(detail);
}

// ---- Lightweight client-side event log -----------------------------------
// Fire-and-forget. Server whitelists allowed event_types; unknown ones are
// silently dropped. Never throws, never blocks UI.
function getSessionId() {
  try {
    let s = sessionStorage.getItem("ffq_sid");
    if (!s) {
      s = (crypto.randomUUID ? crypto.randomUUID() : String(Date.now()) + Math.random().toString(36).slice(2));
      sessionStorage.setItem("ffq_sid", s);
    }
    return s;
  } catch {
    return null;
  }
}

export function logEvent(eventType, { resultId = null, payload = {} } = {}) {
  try {
    api
      .post("/events", {
        event_type: eventType,
        result_id: resultId,
        session_id: getSessionId(),
        payload,
      })
      .catch(() => {
        // Intentional: analytics is fire-and-forget. Failures (network, blocked
        // by ad-blocker, whitelist miss) must never bubble or alarm the user.
      });
  } catch {
    // never throw from analytics
  }
}
