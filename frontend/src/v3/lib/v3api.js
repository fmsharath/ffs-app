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
 * AINC v0.1.0-scaffold: deterministic renderer over persisted
 * canonical_outputs. Blocks whose upstream engines are certified render
 * `prose`; blocks whose engines are still stub return `prose:null` with
 * `pending_reason: "pending_artifact:*.json"`. Consumers MUST render
 * pending states as-is — never substitute prose client-side.
 *
 * Response shape:
 *   { ainc_engine_version, executable, reason,
 *     blocks: [{ block_key, canonical_output_keys, prose, pending_reason }] }
 * - executable: true iff at least one block renders prose.
 * - reason: top-level pending_artifact:narrative_spec when no block renders.
 */
export async function fetchNarrative(assessmentId) {
  const { data } = await v3api.get(`/assessments/${assessmentId}/narrative`);
  return data;
}

// ---------------------------------------------------------------------------
// Post-RC-1 — Advisor Handoff Mode (shareable link).
//
// A share-link is a per-assessment opaque token that grants token-scoped,
// read-only access to the assessment's reflection. Same governance rules
// as the assessment-based endpoints — every response goes through
// `verify_pipeline_run_or_fail` server-side.
// ---------------------------------------------------------------------------

/**
 * Mint a new share-link for an assessment. Fails closed if the assessment
 * has no persisted pipeline_run OR its integrity envelope is invalid.
 *
 * @param {string} assessmentId
 * @param {{mode: "advisor"|"client", expiry_days?: number|null}} opts
 * @returns {{share_token, assessment_id, mode, created_at, expires_at, share_path}}
 */
export async function createShareLink(assessmentId, opts = {}) {
  const body = {
    mode: opts.mode ?? "advisor",
    expiry_days: opts.expiry_days === undefined ? 30 : opts.expiry_days,
  };
  const { data } = await v3api.post(`/assessments/${assessmentId}/share-links`, body);
  return data;
}

/** Non-sensitive metadata (mode, expiry). Never returns assessment_id. */
export async function fetchShareLinkMeta(shareToken) {
  const { data } = await v3api.get(`/share/${shareToken}/meta`);
  return data;
}

/** Token-scoped share-card payload. Same shape as fetchShareCard. */
export async function fetchShareCardByToken(shareToken) {
  const { data } = await v3api.get(`/share/${shareToken}/share-card`);
  return data;
}

/** Token-scoped narrative payload. Same shape as fetchNarrative. */
export async function fetchNarrativeByToken(shareToken) {
  const { data } = await v3api.get(`/share/${shareToken}/narrative`);
  return data;
}

/** Revoke a share-link. Idempotent. */
export async function revokeShareLink(shareToken) {
  const { data } = await v3api.post(`/share/${shareToken}/revoke`);
  return data;
}
