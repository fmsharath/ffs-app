/**
 * V3 axios client. Sprint 1 ships only the assessment + trace surface.
 * Backend base mounts at /api/v3 — see /app/backend/v3/routes/__init__.py.
 *
 * Per DCP-042 (config auto-loads server-side) and DCP-045 (every assessment
 * is an immutable historical document), client never holds behavioural truth.
 */
import axios from "axios";

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;
export const V3_API = `${BACKEND_URL}/api/v3`;

export const v3api = axios.create({
  baseURL: V3_API,
  withCredentials: true,
});

/**
 * Sprint 7 — Replay endpoint consumer.
 *
 * Returns the latest pipeline_run snapshot. Per governance, the response
 * includes canonical_outputs_hash + runtime_hash + runtime_hash_version so
 * consumers can independently re-verify integrity.
 *
 * Throws on:
 * - 404: no pipeline_run for assessment
 * - 409: pre_hash_infrastructure_row (legacy row predating hash infra)
 * - 500: canonical_outputs_integrity_violation OR runtime_hash_version_unsupported
 *
 * Client MUST treat 4xx/5xx as fail-closed — surface the error, NEVER
 * substitute placeholder content.
 */
export async function fetchReplay(assessmentId) {
  const { data } = await v3api.get(`/assessments/${assessmentId}/replay`);
  return data;
}

/**
 * Sprint 6 — Share-card payload consumer.
 *
 * Returns the identity-first layout with N slots. Each slot has:
 *   { key, label, value, pending_reason }
 * - value !== null → renderable canonical output
 * - value === null && pending_reason !== null → engine fail-closed; UI
 *   MUST render a "Coming soon" / pending state, NEVER fabricate content
 */
export async function fetchShareCard(assessmentId) {
  const { data } = await v3api.get(`/assessments/${assessmentId}/share-card`);
  return data;
}

/**
 * Sprint 6 — AINC narrative consumer.
 *
 * Returns the narrative block taxonomy. Until AINC activates, every
 * block.prose is null and block.pending_reason carries the diagnostic.
 * UI MUST treat null prose as "narrative pending" — never substitute.
 *
 * Response shape:
 *   { ainc_engine_version, executable, reason, blocks: [...] }
 * - executable: false (current) → the entire narrative layer is pending
 */
export async function fetchNarrative(assessmentId) {
  const { data } = await v3api.get(`/assessments/${assessmentId}/narrative`);
  return data;
}
