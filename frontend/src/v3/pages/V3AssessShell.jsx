import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { v3api } from "../lib/v3api";
import { emitV3Trace } from "../lib/v3trace";
import { getRememberedAssessmentId, getRememberedTraceId, forgetAssessment } from "../lib/v3session";

/**
 * V3 Assessment Shell — placeholder question renderer.
 *
 * Sprint 1 ships PLACEHOLDER questions only. Sprint 2 will replace this set
 * with the real 24 questions loaded from FFQ Master v3.0 — same shell,
 * different config source. No behavioural logic ships here.
 *
 * Strict rules honoured:
 *   - One question at a time
 *   - Back / Next navigation
 *   - Auto-save on selection (append-only, DCP-039)
 *   - Resume from server snapshot
 *   - Percent-based progress only (never "X of N")
 *   - No score, no diagnosis, no derived insight
 */

// Sprint 1 placeholders — intentionally generic, no behavioural truth claim.
// Schema mirrors what Sprint 2 will load from FFQ Master v3.0.
const PLACEHOLDER_QUESTIONS = [
  {
    question_id: "PH_Q1",
    pillar: "placeholder",
    question_text: "When you think about your money, which of these feels closest to true today?",
    options: [
      { id: "a", label: "I feel calm and in rhythm with how I manage it." },
      { id: "b", label: "I have a system but it doesn't always get followed." },
      { id: "c", label: "I'm aware of what I should do but rarely act on it." },
      { id: "d", label: "I don't have a clear picture of where things stand." },
    ],
    allow_na: false,
  },
  {
    question_id: "PH_Q2",
    pillar: "placeholder",
    question_text: "When a financial decision comes up, what's usually true for you?",
    options: [
      { id: "a", label: "I take time to reflect before deciding." },
      { id: "b", label: "I decide quickly when I feel confident." },
      { id: "c", label: "I tend to defer or delay the call." },
      { id: "d", label: "I look for someone else's lead first." },
    ],
    allow_na: false,
  },
  {
    question_id: "PH_Q3",
    pillar: "placeholder",
    question_text: "How would someone who's known you for years describe your relationship with money?",
    options: [
      { id: "a", label: "Steady and intentional." },
      { id: "b", label: "Generous but slightly disorganised." },
      { id: "c", label: "Cautious to a fault." },
      { id: "d", label: "Honestly? They might not be sure." },
    ],
    allow_na: false,
  },
];


export default function V3AssessShell() {
  const navigate = useNavigate();
  const [snapshot, setSnapshot] = useState(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const [localIdx, setLocalIdx] = useState(0);
  const [selectedByQid, setSelectedByQid] = useState({});

  const assessmentId = getRememberedAssessmentId();
  const traceId = getRememberedTraceId();

  // Resume snapshot — hydrate selected answers + position from server.
  useEffect(() => {
    if (!assessmentId) {
      navigate("/v3/assess", { replace: true });
      return;
    }
    v3api
      .get(`/assessments/${assessmentId}`)
      .then((r) => {
        setSnapshot(r.data);
        // Materialize latest answer per question into the local UI state.
        const byQ = {};
        (r.data.responses || []).forEach((rsp) => {
          if (rsp.question_id && rsp.raw_value !== undefined) byQ[rsp.question_id] = rsp.raw_value;
        });
        setSelectedByQid(byQ);
        // Position the user at their next unanswered placeholder question.
        const idx = PLACEHOLDER_QUESTIONS.findIndex((q) => !(q.question_id in byQ));
        setLocalIdx(idx === -1 ? PLACEHOLDER_QUESTIONS.length - 1 : idx);
      })
      .catch(() => {
        setErr("Could not resume your assessment. Please start a new one.");
      });
  }, [assessmentId, navigate]);

  const total = PLACEHOLDER_QUESTIONS.length;
  const current = PLACEHOLDER_QUESTIONS[localIdx];
  const answeredCount = useMemo(
    () => PLACEHOLDER_QUESTIONS.filter((q) => q.question_id in selectedByQid).length,
    [selectedByQid]
  );
  const progressPct = Math.round((answeredCount / total) * 100);

  // Emit question_viewed every time the user lands on a new question.
  useEffect(() => {
    if (!current || !assessmentId || !traceId) return;
    emitV3Trace(assessmentId, traceId, "question_viewed", {
      question_id: current.question_id,
      local_index: localIdx,
    });
  }, [current, assessmentId, traceId, localIdx]);

  async function pickOption(optionId) {
    if (!current || !assessmentId || busy) return;
    setBusy(true);
    setSelectedByQid((s) => ({ ...s, [current.question_id]: optionId }));
    try {
      await v3api.post(`/assessments/${assessmentId}/responses`, {
        question_id: current.question_id,
        raw_value: optionId,
        is_na: false,
      });
      // Brief delay to let the selected state read visually; then advance.
      setTimeout(() => {
        if (localIdx < total - 1) setLocalIdx(localIdx + 1);
        else completeAndExit();
      }, 220);
    } catch (e) {
      setErr("Could not save your answer. Please try again.");
    } finally {
      setBusy(false);
    }
  }

  async function completeAndExit() {
    try {
      await v3api.post(`/assessments/${assessmentId}/complete`);
    } catch {
      // Sprint 1 — best-effort completion. Sprint 3+ will gate this with
      // Rules Engine validation and won't accept incomplete CRP construction.
    }
    forgetAssessment();
    navigate("/v3/done", { replace: true });
  }

  function goBack() {
    if (localIdx > 0) setLocalIdx(localIdx - 1);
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

  if (!snapshot || !current) {
    return (
      <div className="min-h-screen bg-[#F9F8F6] flex items-center justify-center" data-testid="v3-shell-loading">
        <div className="text-sm uppercase tracking-[0.24em] font-bold text-[#A1A39D]">Preparing your reflection…</div>
      </div>
    );
  }

  const selectedHere = selectedByQid[current.question_id];

  return (
    <div className="min-h-screen bg-[#F9F8F6] flex flex-col" data-testid="v3-assess-shell">
      {/* Progress strip — percent-based only, no "X of N" */}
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

      <main className="flex-1 px-5 sm:px-6 md:px-12 py-10 md:py-16">
        <div className="max-w-3xl mx-auto">
          <h2
            className="font-display font-bold text-[#0F1E47] leading-tight"
            style={{ fontSize: "clamp(1.6rem, 4.4vw, 2.6rem)" }}
            data-testid="v3-question-text"
          >
            {current.question_text}
          </h2>

          <div className="mt-8 md:mt-10 space-y-3" data-testid="v3-options">
            {current.options.map((opt) => {
              const active = selectedHere === opt.id;
              return (
                <button
                  key={opt.id}
                  onClick={() => pickOption(opt.id)}
                  disabled={busy}
                  data-testid={`v3-option-${opt.id}`}
                  className={`w-full text-left rounded-2xl border-2 px-5 py-4 md:px-6 md:py-5 transition-all duration-200 ${
                    active
                      ? "bg-[#0F1E47] text-[#F9F8F6] border-[#C6A052]"
                      : "bg-[#F9F8F6] text-[#0F1E47] border-[#D8D6D0] hover:border-[#0F1E47]"
                  }`}
                >
                  <span className="text-base md:text-lg leading-relaxed">{opt.label}</span>
                </button>
              );
            })}
          </div>

          <div className="mt-10 flex items-center justify-between">
            <button
              onClick={goBack}
              disabled={localIdx === 0 || busy}
              data-testid="v3-nav-back"
              className="inline-flex items-center gap-2 text-sm font-bold text-[#606D71] hover:text-[#0F1E47] disabled:opacity-40 disabled:cursor-not-allowed"
            >
              <ArrowLeft className="h-4 w-4" /> Back
            </button>
            {selectedHere && localIdx < total - 1 && (
              <button
                onClick={() => setLocalIdx(localIdx + 1)}
                disabled={busy}
                data-testid="v3-nav-next"
                className="inline-flex items-center gap-2 text-sm font-bold text-[#0F1E47] hover:text-[#C6A052]"
              >
                Continue <ArrowRight className="h-4 w-4" />
              </button>
            )}
            {selectedHere && localIdx === total - 1 && (
              <button
                onClick={completeAndExit}
                disabled={busy}
                data-testid="v3-nav-finish"
                className="inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-[#C6A052] border-2 border-[#C6A052] px-5 py-2.5 text-sm font-bold hover:bg-[#C6A052] hover:text-[#0F1E47] transition-colors"
              >
                Finish reflection <ArrowRight className="h-4 w-4" />
              </button>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
