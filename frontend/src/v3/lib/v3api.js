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
