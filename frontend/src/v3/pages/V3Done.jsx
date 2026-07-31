import { useEffect } from "react";
import { Link } from "react-router-dom";
import { trackEvent } from "../lib/v3analytics";
import { getRememberedAssessmentId } from "../lib/v3session";

/**
 * V3 Done — placeholder completion screen.
 *
 * Sprint 1 deliberately ships NO score, NO identity, NO age, NO insight.
 * Sprint 6 will replace this entire screen with the 9-section Results page
 * driven by the Canonical Render Payload + AINC narrative.
 *
 * The single job here: acknowledge the reflection without inventing truth.
 */
export default function V3Done() {
  useEffect(() => {
    const aid = getRememberedAssessmentId();
    trackEvent("questionnaire_completed", { assessmentId: aid });
  }, []);
  return (
    <div className="min-h-screen bg-[#F9F8F6] flex flex-col" data-testid="v3-done">
      <header className="px-5 sm:px-6 md:px-12 py-5">
        <span
          className="inline-block h-8 w-8 rounded-full"
          style={{ backgroundColor: "#0F1E47" }}
          aria-hidden
        />
      </header>

      <main className="flex-1 px-5 sm:px-6 md:px-12 flex items-center">
        <div className="max-w-2xl mx-auto w-full text-left md:text-center">
          <div className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-5" data-testid="v3-done-eyebrow">
            Reflection captured
          </div>
          <h1 className="font-display font-black tracking-tight text-[#0F1E47] leading-tight"
              style={{ fontSize: "clamp(1.9rem, 5.4vw, 3.4rem)" }}
              data-testid="v3-done-heading">
            Thank you for being honest.
          </h1>
          <p className="mt-6 text-base md:text-lg text-[#606D71] leading-relaxed" data-testid="v3-done-body">
            Your responses are saved. The full reflection — your behavioural mirror — is being prepared.
          </p>
          <p className="mt-3 text-sm md:text-base text-[#A1A39D] leading-relaxed">
            We&apos;ll let you know the moment it&apos;s ready.
          </p>

          <div className="mt-12">
            <Link
              to="/v3"
              data-testid="v3-done-home"
              className="inline-flex items-center justify-center rounded-full border-2 border-[#0F1E47] text-[#0F1E47] px-8 py-3 font-bold tracking-wide hover:bg-[#0F1E47] hover:text-[#F9F8F6] transition-colors"
            >
              Back home
            </Link>
          </div>
        </div>
      </main>

      <footer className="px-6 md:px-12 pt-8 pb-10 border-t border-[#D8D6D0] text-xs text-[#A1A39D]">
        <div className="max-w-5xl mx-auto text-center">
          © {new Date().getFullYear()} The Financial Fitness Quotient · A Sharath Mascarenhas initiative.
        </div>
      </footer>
    </div>
  );
}
