import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowRight } from "lucide-react";
import { v3api } from "../lib/v3api";
import {
  getOrCreateSessionId,
  getRememberedAssessmentId,
  rememberAssessment,
} from "../lib/v3session";
import { trackEvent } from "../lib/v3analytics";

/**
 * V3 Assess Start — consent + begin.
 *
 * If the user has a remembered in-progress assessment, we offer resume.
 * Otherwise we create a fresh one and route to the shell.
 *
 * Sprint 1: zero behavioural logic. We never reveal question count, scores,
 * diagnoses, or product language.
 */
export default function V3AssessStart() {
  const navigate = useNavigate();
  const [resumeId, setResumeId] = useState(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    const remembered = getRememberedAssessmentId();
    if (!remembered) return;
    // Confirm the remembered assessment still exists and isn't completed.
    v3api
      .get(`/assessments/${remembered}`)
      .then((r) => {
        if (r.data?.status === "in_progress") {
          setResumeId(remembered);
        }
      })
      .catch(() => {
        // Forget silently — likely cleared server-side.
      });
  }, []);

  async function startFresh() {
    setBusy(true);
    setErr("");
    try {
      const session_id = getOrCreateSessionId();
      const r = await v3api.post("/assessments", { session_id, identity_tier: "cookie" });
      rememberAssessment(r.data.assessment_id, r.data.trace_id);
      trackEvent("questionnaire_started", { assessmentId: r.data.assessment_id });
      navigate("/v3/assess/q", { replace: true });
    } catch (e) {
      setErr("Could not start the assessment. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  function resume() {
    navigate("/v3/assess/q", { replace: true });
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6] flex flex-col" data-testid="v3-assess-start">
      <header className="px-5 sm:px-6 md:px-12 py-5">
        <span
          className="inline-block h-8 w-8 rounded-full"
          style={{ backgroundColor: "#0F1E47" }}
          aria-hidden
        />
      </header>

      <main className="flex-1 px-5 sm:px-6 md:px-12 flex items-center">
        <div className="max-w-2xl mx-auto w-full text-left md:text-center">
          <div className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-5" data-testid="v3-start-eyebrow">
            Before we begin
          </div>
          <h1 className="font-display font-black tracking-tight text-[#0F1E47] leading-tight"
              style={{ fontSize: "clamp(1.9rem, 5.4vw, 3.4rem)" }}>
            This is a reflection, not a test.
          </h1>
          <p className="mt-6 text-base md:text-lg text-[#606D71] leading-relaxed">
            Answer honestly — there are no right answers. The more truthful you are, the more your reflection will resemble you.
          </p>
          <p className="mt-3 text-base md:text-lg text-[#606D71] leading-relaxed">
            You can pause at any point and pick up where you left off.
          </p>

          {err && (
            <div className="mt-6 inline-block rounded-lg bg-[#FBEFEF] border border-[#E5C9C9] text-[#7A3A3A] text-sm px-4 py-3" data-testid="v3-start-error">
              {err}
            </div>
          )}

          <div className="mt-10 flex flex-col sm:flex-row md:justify-center items-stretch sm:items-center gap-3">
            {resumeId ? (
              <>
                <button
                  onClick={resume}
                  data-testid="v3-cta-resume"
                  className="inline-flex items-center justify-center gap-2 rounded-full bg-[#0F1E47] text-[#C6A052] border-2 border-[#C6A052] px-8 py-4 font-bold tracking-wide hover:bg-[#C6A052] hover:text-[#0F1E47] transition-colors"
                >
                  Resume where I left off
                  <ArrowRight className="h-4 w-4" />
                </button>
                <button
                  onClick={startFresh}
                  disabled={busy}
                  data-testid="v3-cta-start-fresh"
                  className="inline-flex items-center justify-center gap-2 rounded-full border-2 border-[#0F1E47] text-[#0F1E47] px-8 py-4 font-bold tracking-wide hover:bg-[#0F1E47] hover:text-[#F9F8F6] transition-colors"
                >
                  Start a new one
                </button>
              </>
            ) : (
              <button
                onClick={startFresh}
                disabled={busy}
                data-testid="v3-cta-begin"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-[#0F1E47] text-[#C6A052] border-2 border-[#C6A052] px-8 py-4 font-bold tracking-wide hover:bg-[#C6A052] hover:text-[#0F1E47] transition-colors disabled:opacity-60"
              >
                {busy ? "Preparing…" : "Begin"}
                {!busy && <ArrowRight className="h-4 w-4" />}
              </button>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
