import React from "react";
import ReactDOM from "react-dom/client";
import * as Sentry from "@sentry/react";
import "@/index.css";
import App from "@/App";

// FFQ-DESIGN-V3 · RC-1 Stabilization · env-gated Sentry init.
// If REACT_APP_SENTRY_DSN is unset we do nothing — no third-party network
// activity, no privacy footprint. Production-safe defaults: no session
// replay, no default PII, no user metadata.
const SENTRY_DSN = process.env.REACT_APP_SENTRY_DSN;
if (SENTRY_DSN) {
  Sentry.init({
    dsn: SENTRY_DSN,
    environment: process.env.REACT_APP_ENV || "preview",
    release: process.env.REACT_APP_SENTRY_RELEASE || "ffq-v3-rc1",
    tracesSampleRate: Number(process.env.REACT_APP_SENTRY_TRACES_SAMPLE_RATE || "0"),
    // Do NOT enable replay or PII by default.
    sendDefaultPii: false,
    beforeSend(event) {
      // Never leak request bodies (assessment responses) or URL query strings.
      if (event.request) {
        delete event.request.data;
        delete event.request.query_string;
        delete event.request.cookies;
      }
      return event;
    },
  });
}

const root = ReactDOM.createRoot(document.getElementById("root"));
root.render(
  <React.StrictMode>
    <Sentry.ErrorBoundary fallback={<div style={{padding:24}}>Something went wrong. Please refresh.</div>}>
      <App />
    </Sentry.ErrorBoundary>
  </React.StrictMode>,
);
