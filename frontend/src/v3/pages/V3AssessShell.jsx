import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, HelpCircle } from "lucide-react";
import { v3api } from "../lib/v3api";
import { emitV3Trace } from "../lib/v3trace";
import { getRememberedAssessmentId, getRememberedTraceId, forgetAssessment } from "../lib/v3session";

/**
 * V3 Assessment Shell — Sprint 2 config-driven renderer.
 *
 * Server is the only authority on question identity, ordering, and scoring.
 * Frontend receives a STRIPPED client view (option_id + label only); it never
 * learns the score-to-option mapping. Selection round-trip uses opaque
 * option_ids that the server resolves on save.
 *
 * Strict rules honoured:
 *   - One question at a time
 *   - Back / Next via server render endpoints (no client-side question array)
 *   - Auto-save on selection (append-only DCP-039 via server)
 *   - Resume from server snapshot
 *   - Percent-based progress only (never "X of N")
 *   - No score, no diagnosis, no derived insight client-side
 *   - N/A available on every question (server stores excluded_from_scoring)
 */
export default function V3AssessShell() {
  const navigate = useNavigate();
  const [view, setView] = useState(null);           // current stripped question view
  const [eligibleCount, setEligibleCount] = useState(null);
  const [answeredCount, setAnsweredCount] = useState(0);
  const [progressPct, setProgressPct] = useState(0);
  const [selected, setSelected] = useState(null);   // opt_id selected for current view (resets per question)
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState("");
  const [showNaConfirm, setShowNaConfirm] = useState(false);

  const assessmentId = getRememberedAssessmentId();
  const traceId = getRememberedTraceId();

  // Initial load — fetch the current question (server decides which).
  useEffect(() => {
    if (!assessmentId) {
      navigate("/v3/assess", { replace: true });
      return;
    }
    loadCurrent();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function loadCurrent() {
    try {
      const r = await v3api.get(`/assessments/${assessmentId}/render`);
      hydrate(r.data);
      if (r.data.is_complete) {
        await completeAndExit();
      } else {
        emitV3Trace(assessmentId, traceId, "question_rendered", {
          question_id: r.data.question?.question_id,
        });
      }
    } catch (e) {
      setErr("Could not load the next question. Please refresh and try again.");
    }
  }

  async function loadByOrder(order) {
    try {
      const r = await v3api.get(`/assessments/${assessmentId}/render/${order}`);
      hydrate(r.data);
    } catch {
      // Out-of-range — silent no-op (stays on current view).
    }
  }

  function hydrate(data) {
    setView(data.question);
    setEligibleCount(data.eligible_count);
    setAnsweredCount(data.answered_count);
    setProgressPct(data.progress_pct);
    setSelected(null);
    setShowNaConfirm(false);
  }

  async function pickOption(optionId) {
    if (!view || busy) return;
    setBusy(true);
    setSelected(optionId);
    try {
      const r = await v3api.post(`/assessments/${assessmentId}/responses`, {
        question_id: view.question_id,
        option_id: optionId,
        is_na: false,
      });
      if (!r.data.accepted) {
        setErr("Your selection couldn't be recorded. Please try again.");
        return;
      }
      // brief beat for visual feedback, then advance
      setTimeout(loadCurrent, 220);
    } catch (e) {
      setErr("Could not save your answer. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function pickNa() {
    if (!view || busy) return;
    setBusy(true);
    try {
      const r = await v3api.post(`/assessments/${assessmentId}/responses`, {
        question_id: view.question_id,
        option_id: null,
        is_na: true,
      });
      if (!r.data.accepted) {
        setErr("Your selection couldn't be recorded. Please try again.");
        return;
      }
      setTimeout(loadCurrent, 220);
    } catch (e) {
      setErr("Could not save your answer. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function goBack() {
    if (!view || view.display_order <= 1 || busy) return;
    await loadByOrder(view.display_order - 1);
  }

  async function completeAndExit() {
    try { await v3api.post(`/assessments/${assessmentId}/complete`); } catch { /* best-effort */ }
    forgetAssessment();
    navigate("/v3/done", { replace: true });
  }

  if (err) {
    return (
      <div className="min-h-screen bg-[#F9F8F6] flex items-center justify-center px-6" data-testid="v3-shell-error">
        <div className="max-w-md text-center">
          <h2 className="font-display text-2xl font-bold text-[#0F1E47]">Something didn&apos;t load</h2>
          <p className="mt-3 text-[#606D71]">{err}</p>
          <button
            onClick={() => navigate("/v3/assess", { replace: true })}
            className="mt-6 rounded-full bg-[#0F1E47] text-[#C6A052] border-2 border-[#C6A052] px-6 py-3 font-bold"
          >
            Start again
          </button>
        </div>
      </div>
    );
  }

  if (!view) {
    return (
      <div className="min-h-screen bg-[#F9F8F6] flex items-center justify-center" data-testid="v3-shell-loading">
        <div className="text-sm uppercase tracking-[0.24em] font-bold text-[#A1A39D]">Preparing your reflection…</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6] flex flex-col" data-testid="v3-assess-shell">
      {/* Progress strip — percent-based only, never "X of N" */}
      <div className="px-5 sm:px-6 md:px-12 pt-6">
        <div className="max-w-3xl mx-auto">
          <div className="flex items-center justify-between text-[10px] uppercase tracking-[0.2em] font-bold text-[#A1A39D]">
            <span data-testid="v3-progress-label">Reflection in progress</span>
            <span data-testid="v3-progress-pct">{progressPct}%</span>
          </div>
          <div className="mt-2 h-1 rounded-full bg-[#EFECE5] overflow-hidden">
            <div
              className="h-full bg-[#C6A052] transition-all duration-500 ease-out"
              style={{ width: `${progressPct}%` }}
              data-testid="v3-progress-bar"
            />
          </div>
        </div>
      </div>

      <main className="flex-1 px-5 sm:px-6 md:px-12 py-10 md:py-14">
        <div className="max-w-3xl mx-auto">
          {/* Pillar eyebrow */}
          <div className="text-[10px] uppercase tracking-[0.28em] font-bold text-[#C6A052]" data-testid="v3-pillar-label">
            {view.pillar_display || view.pillar}
          </div>

          {/* Question */}
          <h2
            className="mt-4 font-display font-bold text-[#0F1E47] leading-[1.18]"
            style={{ fontSize: "clamp(1.4rem, 3.6vw, 2.2rem)" }}
            data-testid="v3-question-text"
          >
            {view.question_text}
          </h2>

          {view.explanation && (
            <p className="mt-3 text-sm md:text-base text-[#606D71] leading-relaxed" data-testid="v3-explanation">
              {view.explanation}
            </p>
          )}

          {/* Options — opaque IDs, server resolves score */}
          <div className="mt-7 md:mt-8 space-y-2.5" data-testid="v3-options">
            {view.response_options.map((opt) => {
              const active = selected === opt.option_id;
              return (
                <button
                  key={opt.option_id}
                  onClick={() => pickOption(opt.option_id)}
                  disabled={busy}
                  data-testid={`v3-option-${opt.option_id}`}
                  className={`w-full text-left rounded-2xl border-2 px-5 py-4 md:px-6 md:py-4 transition-all duration-200 ${
                    active
                      ? "bg-[#0F1E47] text-[#F9F8F6] border-[#C6A052]"
                      : "bg-[#F9F8F6] text-[#0F1E47] border-[#D8D6D0] hover:border-[#0F1E47]"
                  }`}
                >
                  <span className="text-sm md:text-base leading-relaxed">{opt.label}</span>
                </button>
              );
            })}
          </div>

          {/* Footer: Back · N/A */}
          <div className="mt-8 flex items-center justify-between">
            <button
              onClick={goBack}
              disabled={view.display_order === 1 || busy}
              data-testid="v3-nav-back"
              className="inline-flex items-center gap-2 text-sm font-bold text-[#606D71] hover:text-[#0F1E47] disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <ArrowLeft className="h-4 w-4" /> Back
            </button>

            {!showNaConfirm ? (
              <button
                onClick={() => setShowNaConfirm(true)}
                disabled={busy}
                data-testid="v3-nav-na-open"
                className="inline-flex items-center gap-1.5 text-sm font-medium text-[#A1A39D] hover:text-[#0F1E47]"
              >
                <HelpCircle className="h-4 w-4" />
                This doesn&apos;t apply to me
              </button>
            ) : (
              <div className="flex items-center gap-3 text-sm" data-testid="v3-na-confirm">
                <span className="text-[#606D71]">Skip — not applicable?</span>
                <button
                  onClick={pickNa}
                  disabled={busy}
                  data-testid="v3-nav-na-confirm"
                  className="font-bold text-[#0F1E47] hover:text-[#C6A052]"
                >
                  Yes, skip
                </button>
                <button
                  onClick={() => setShowNaConfirm(false)}
                  disabled={busy}
                  className="text-[#A1A39D] hover:text-[#0F1E47]"
                >
                  Cancel
                </button>
              </div>
            )}
          </div>

          {/* Subtle N/A logic hint — only after user opens the N/A pathway */}
          {showNaConfirm && view.na_logic_text && (
            <p className="mt-4 text-xs text-[#A1A39D] leading-relaxed" data-testid="v3-na-hint">
              {view.na_logic_text}
            </p>
          )}
        </div>
      </main>
    </div>
  );
}
