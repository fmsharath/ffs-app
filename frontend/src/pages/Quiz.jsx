import { useEffect, useMemo, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowLeft, ArrowRight, Mail, User, Phone, CheckSquare, Square, Sparkles, MessageCircle, Lock } from "lucide-react";
import { api, formatApiErrorDetail, logEvent } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

export default function Quiz() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const refCode = (searchParams.get("ref") || "").trim().toUpperCase();
  const coupleParam = (searchParams.get("couple") || "").trim();
  // step: 'name' | 'section_intro' | 'question' | 'teaser' | 'profile' | 'submitting'
  const [step, setStep] = useState("name");
  const [questions, setQuestions] = useState([]);
  const [sections, setSections] = useState([]);
  const [profileOpts, setProfileOpts] = useState({});
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [shownSections, setShownSections] = useState({});
  const [showExplainer, setShowExplainer] = useState(true);

  const [lead, setLead] = useState({
    name: "",
    email: "",
    phone: "",
    age_bracket: "",
    profession: "",
    family_status: "",
    challenges: [],
    webinar_optin: "",
    consent_privacy: false,
    consent_marketing: false,
  });
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api
      .get("/quiz/questions")
      .then((r) => {
        setQuestions(r.data.questions);
        setSections(r.data.sections);
        setProfileOpts(r.data.profile_options);
      })
      .catch((e) =>
        toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Failed to load questions")
      );
  }, []);

  const total = questions.length;
  const current = questions[idx];
  const currentSection = useMemo(
    () => (current ? sections.find((s) => s.id === current.section) : null),
    [current, sections]
  );
  const sectionPosition = useMemo(() => {
    if (!current || !sections.length) return { secNum: 0, secTotal: 0, qInSec: 0, qInSecTotal: 0 };
    const sectionQs = questions.filter((q) => q.section === current.section);
    const secNum = sections.findIndex((s) => s.id === current.section) + 1;
    const qInSec = sectionQs.findIndex((q) => q.id === current.id) + 1;
    return { secNum, secTotal: sections.length, qInSec, qInSecTotal: sectionQs.length };
  }, [current, questions, sections]);

  const overallPct = total ? Math.round(((idx + 1) / total) * 100) : 0;

  function startQuiz(e) {
    e.preventDefault();
    if (!lead.name.trim()) return toast.error("Please enter your name");
    if (!questions.length) return toast.error("Loading questions, please wait…");
    logEvent("quiz_started", { payload: { ref: refCode || null, couple: coupleParam || null } });
    setIdx(0);
    setStep("section_intro");
  }

  function beginSection() {
    if (current) setShownSections((m) => ({ ...m, [current.section]: true }));
    setStep("question");
  }

  const [reaction, setReaction] = useState(null); // {qid, optionId, text}
  const [completedSection, setCompletedSection] = useState(null);

  function selectOption(optionId) {
    if (!current) return;
    const newAnswers = { ...answers, [current.id]: optionId };
    setAnswers(newAnswers);
    const opt = current.options.find((o) => o.id === optionId);
    if (opt?.reaction) setReaction({ qid: current.id, optionId, text: opt.reaction });
    setTimeout(() => {
      setReaction(null);
      const nextIdx = idx + 1;
      const justFinishedSec = sections.find((s) => s.id === current.section);
      if (nextIdx >= total) {
        setCompletedSection(justFinishedSec);
        setStep("section_complete");
        logEvent("section_completed", { payload: { section: justFinishedSec?.id, last_section: true } });
        setTimeout(() => {
          setCompletedSection(null);
          setStep("teaser");
        }, 1700);
        return;
      }
      const nextQ = questions[nextIdx];
      const sectionEnded = nextQ && nextQ.section !== current.section;
      setIdx(nextIdx);
      setShowExplainer(true);
      if (sectionEnded) {
        setCompletedSection(justFinishedSec);
        setStep("section_complete");
        logEvent("section_completed", { payload: { section: justFinishedSec?.id, last_section: false } });
        setTimeout(() => {
          setCompletedSection(null);
          if (!shownSections[nextQ.section]) {
            setStep("section_intro");
          } else {
            setStep("question");
          }
        }, 1700);
      } else if (nextQ && !shownSections[nextQ.section]) {
        setStep("section_intro");
      } else {
        setStep("question");
      }
    }, 900);
  }

  function goBack() {
    if (idx === 0) {
      setStep("name");
      return;
    }
    setIdx((i) => Math.max(0, i - 1));
    setShowExplainer(true);
    setStep("question");
  }

  function toggleChallenge(c) {
    setLead((l) => {
      const has = l.challenges.includes(c);
      return { ...l, challenges: has ? l.challenges.filter((x) => x !== c) : [...l.challenges, c] };
    });
  }

  async function submitAll(e) {
    e?.preventDefault?.();
    if (!lead.email.trim()) return toast.error("Please enter your email");
    if (!lead.consent_privacy) return toast.error("Please accept the privacy policy to receive your results");
    if (Object.keys(answers).length < total) return toast.error("Please answer all questions first");
    if (submitting) return;
    setSubmitting(true);
    setStep("submitting");
    try {
      const { data } = await api.post("/leads", {
        ...lead,
        referred_by: refCode || undefined,
        couple_id: coupleParam || undefined,
        answers: Object.entries(answers).map(([qid, oid]) => ({ question_id: qid, option_id: oid })),
      });
      if (coupleParam) {
        navigate(`/couples/${coupleParam}`, { replace: true });
        return;
      }
      navigate(`/results/${data.result_id}`, { replace: true });
    } catch (e) {
      toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Submission failed");
      setStep("profile");
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="quiz-page">
      <Header minimal />

      {/* Progress (only during quiz proper) */}
      {step === "question" && current && (
        <div className="px-6 md:px-12 max-w-2xl mx-auto" data-testid="quiz-progress-wrap">
          <div className="flex items-center justify-between text-xs uppercase tracking-[0.2em] text-[#A1A39D] font-bold mb-3">
            <span>
              Section {sectionPosition.secNum}/{sectionPosition.secTotal} · {currentSection?.label}
            </span>
            <span>
              {sectionPosition.qInSec}/{sectionPosition.qInSecTotal}
            </span>
          </div>
          <div className="h-1.5 bg-[#EFECE5] rounded-full overflow-hidden" data-testid="progress-bar">
            <motion.div
              className="h-full bg-[#0F1E47]"
              initial={{ width: 0 }}
              animate={{ width: `${overallPct}%` }}
              transition={{ duration: 0.4, ease: "easeOut" }}
            />
          </div>
        </div>
      )}

      <div className="px-6 md:px-12 py-12 md:py-20">
        <AnimatePresence mode="wait">
          {/* STEP 1: Name */}
          {step === "name" && (
            <motion.div
              key="name"
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -24 }}
              transition={{ duration: 0.4 }}
              className="max-w-xl mx-auto"
              data-testid="name-step"
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">
                Let's begin
              </div>
              {refCode && (
                <div className="mb-6 inline-flex items-center gap-2 rounded-full bg-[#C6A052]/10 border border-[#C6A052] px-4 py-2 text-sm text-[#0F1E47] font-medium" data-testid="referral-banner">
                  <Sparkles className="h-3.5 w-3.5" /> A friend challenged you · ref {refCode}
                </div>
              )}
              <h1 className="font-display text-4xl md:text-5xl font-black text-[#0F1E47] tracking-tight">
                First — what should we call you?
              </h1>
              <p className="mt-5 text-[#606D71] text-lg">
                32 honest questions across 4 sections. Should take 5–7 minutes. No right answers — only your truth.
              </p>
              <form onSubmit={startQuiz} className="mt-10 space-y-8">
                <div>
                  <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] flex items-center gap-2">
                    <User className="h-3.5 w-3.5" strokeWidth={1.5} /> Your name
                  </label>
                  <input
                    data-testid="lead-name-input"
                    type="text"
                    required
                    value={lead.name}
                    onChange={(e) => setLead({ ...lead, name: e.target.value })}
                    placeholder="Jane Doe"
                    autoFocus
                    className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#0F1E47] px-0 py-3 text-lg text-[#0F1E47] placeholder-[#D8D6D0] transition-colors"
                  />
                </div>
                <button
                  data-testid="start-quiz-button"
                  type="submit"
                  className="group inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-8 py-4 font-medium hover:bg-[#0F1E47]/90 transition-colors"
                >
                  Reveal My Score
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </button>
              </form>
            </motion.div>
          )}

          {/* SECTION COMPLETE — milestone moment */}
          {step === "section_complete" && completedSection && (
            <motion.div
              key={`complete-${completedSection.id}`}
              initial={{ opacity: 0, scale: 0.92 }}
              animate={{ opacity: 1, scale: 1 }}
              exit={{ opacity: 0, scale: 1.04 }}
              transition={{ duration: 0.55, ease: [0.2, 0.7, 0.2, 1] }}
              className="max-w-xl mx-auto text-center pt-10"
              data-testid={`section-complete-${completedSection.id}`}
            >
              <motion.div
                initial={{ scale: 0, rotate: -90 }}
                animate={{ scale: 1, rotate: 0 }}
                transition={{ delay: 0.1, type: "spring", stiffness: 200, damping: 14 }}
                className="mx-auto h-20 w-20 rounded-full bg-[#C6A052] flex items-center justify-center"
              >
                <CheckSquare className="h-10 w-10 text-[#0F1E47]" strokeWidth={2.5} />
              </motion.div>
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.5, duration: 0.4 }}
                className="mt-7 text-[10px] uppercase tracking-[0.3em] font-bold text-[#C6A052]"
              >
                Milestone unlocked
              </motion.div>
              <motion.h2
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.6, duration: 0.5 }}
                className="font-display text-3xl md:text-5xl font-black text-[#0F1E47] tracking-tight mt-3"
              >
                {completedSection.milestone}
              </motion.h2>
            </motion.div>
          )}

          {/* STEP 2a: Section intro */}
          {step === "section_intro" && currentSection && (
            <motion.div
              key={`sec-${currentSection.id}`}
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -24 }}
              transition={{ duration: 0.45 }}
              className="max-w-xl mx-auto text-center pt-6"
              data-testid={`section-intro-${currentSection.id}`}
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">
                Section {sectionPosition.secNum} of {sectionPosition.secTotal}
              </div>
              <h2 className="font-display text-4xl md:text-5xl font-black text-[#0F1E47] tracking-tight leading-tight">
                {currentSection.label}
              </h2>
              <p className="mt-5 text-[#A1A39D] text-sm uppercase tracking-[0.15em]">
                {currentSection.subtitle}
              </p>
              <p className="mt-8 text-lg text-[#606D71] max-w-md mx-auto">{currentSection.intro}</p>
              <button
                data-testid={`section-intro-begin-${currentSection.id}`}
                onClick={beginSection}
                className="group mt-10 inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-8 py-4 font-medium hover:bg-[#0F1E47]/90 transition-colors"
              >
                Begin section
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
              </button>
            </motion.div>
          )}

          {/* STEP 2b: Question */}
          {step === "question" && current && (
            <motion.div
              key={current.id}
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -30 }}
              transition={{ duration: 0.32 }}
              className="max-w-2xl mx-auto pt-8"
              data-testid={`quiz-question-${current.id}`}
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">
                {currentSection?.label}
              </div>
              <h2 className="font-display text-2xl md:text-4xl font-bold text-[#0F1E47] tracking-tight leading-tight">
                {current.question}
              </h2>

              {/* AI Coach explainer */}
              {current.explainer && showExplainer && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  className="mt-5 rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-4 flex items-start gap-3"
                  data-testid="question-explainer"
                >
                  <MessageCircle className="h-4 w-4 mt-0.5 text-[#0F1E47] shrink-0" strokeWidth={1.8} />
                  <div className="flex-1 text-sm text-[#606D71] leading-relaxed">
                    <span className="text-[#0F1E47] font-bold">Coach: </span>{current.explainer}
                  </div>
                  <button
                    onClick={() => setShowExplainer(false)}
                    className="text-xs text-[#A1A39D] hover:text-[#0F1E47] shrink-0"
                    aria-label="Hide coach note"
                    data-testid="hide-explainer-button"
                  >
                    Hide
                  </button>
                </motion.div>
              )}

              <div className="mt-10 space-y-3">
                {current.options.map((opt) => {
                  const selected = answers[current.id] === opt.id;
                  return (
                    <button
                      key={opt.id}
                      data-testid={`quiz-option-${current.id}-${opt.id}`}
                      onClick={() => selectOption(opt.id)}
                      className={`w-full text-left rounded-2xl border-2 px-5 md:px-6 py-4 md:py-5 text-base md:text-lg transition-all duration-200 hover:-translate-y-0.5 ${
                        selected
                          ? "border-[#C6A052] bg-[#C6A052]/5 text-[#0F1E47]"
                          : "border-[#D8D6D0] bg-[#F9F8F6] text-[#606D71] hover:border-[#0F1E47] hover:text-[#0F1E47]"
                      }`}
                    >
                      <span className="font-medium leading-snug">{opt.label}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-10 flex items-center justify-between">
                <button
                  data-testid="quiz-back-button"
                  onClick={goBack}
                  className="inline-flex items-center gap-2 text-[#606D71] hover:text-[#0F1E47] transition-colors"
                >
                  <ArrowLeft className="h-4 w-4" /> Back
                </button>
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">
                  Click an answer to continue
                </div>
              </div>

              {/* Inline reaction overlay */}
              <AnimatePresence>
                {reaction && reaction.qid === current.id && (
                  <motion.div
                    initial={{ opacity: 0, y: 12, scale: 0.96 }}
                    animate={{ opacity: 1, y: 0, scale: 1 }}
                    exit={{ opacity: 0, y: -8, scale: 0.96 }}
                    transition={{ duration: 0.35, ease: "easeOut" }}
                    className="fixed left-1/2 -translate-x-1/2 bottom-10 z-40 max-w-md w-[92%] rounded-2xl bg-[#0F1E47] text-white shadow-2xl px-5 py-4 flex items-center gap-3"
                    data-testid="quiz-reaction"
                  >
                    <div className="h-8 w-8 rounded-full bg-[#C6A052] text-[#0F1E47] flex items-center justify-center font-display font-black text-sm shrink-0">✓</div>
                    <div className="text-sm font-medium leading-snug">{reaction.text}</div>
                  </motion.div>
                )}
              </AnimatePresence>
            </motion.div>
          )}

          {/* STEP 3: Profile */}
          {step === "profile" && (
            <motion.div
              key="profile"
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -24 }}
              transition={{ duration: 0.4 }}
              className="max-w-2xl mx-auto"
              data-testid="profile-step"
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">
                One last step
              </div>
              <h1 className="font-display text-3xl md:text-5xl font-black text-[#0F1E47] tracking-tight">
                Where should we send your dossier, {lead.name.split(" ")[0]}?
              </h1>
              <p className="mt-4 text-[#606D71]">
                We'll email your full Financial Fitness Dossier — score, archetype, blueprint, and the patterns the data picked up about you. No spam — ever.
              </p>

              <form onSubmit={submitAll} className="mt-10 space-y-8">
                {/* Email */}
                <div>
                  <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] flex items-center gap-2">
                    <Mail className="h-3.5 w-3.5" strokeWidth={1.5} /> Email
                  </label>
                  <input
                    data-testid="lead-email-input"
                    type="email"
                    required
                    value={lead.email}
                    onChange={(e) => setLead({ ...lead, email: e.target.value })}
                    placeholder="jane@example.com"
                    className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#0F1E47] px-0 py-3 text-lg text-[#0F1E47] placeholder-[#D8D6D0] transition-colors"
                  />
                </div>

                {/* Phone */}
                <div>
                  <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] flex items-center gap-2">
                    <Phone className="h-3.5 w-3.5" strokeWidth={1.5} /> Phone <span className="text-[#D8D6D0] normal-case tracking-normal">(you'll never be spammed)</span>
                  </label>
                  <input
                    data-testid="lead-phone-input"
                    type="tel"
                    value={lead.phone}
                    onChange={(e) => setLead({ ...lead, phone: e.target.value })}
                    placeholder="+91 98765 43210"
                    className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#0F1E47] px-0 py-3 text-lg text-[#0F1E47] placeholder-[#D8D6D0] transition-colors"
                  />
                </div>

                {/* Age */}
                <ProfileSelect
                  label="How old are you?"
                  testIdPrefix="age"
                  value={lead.age_bracket}
                  options={profileOpts.age_bracket || []}
                  onChange={(v) => setLead({ ...lead, age_bracket: v })}
                />

                {/* Profession */}
                <ProfileSelect
                  label="At this time I'm a…"
                  testIdPrefix="profession"
                  value={lead.profession}
                  options={profileOpts.profession || []}
                  onChange={(v) => setLead({ ...lead, profession: v })}
                />

                {/* Family */}
                <ProfileSelect
                  label="Family status"
                  testIdPrefix="family"
                  value={lead.family_status}
                  options={profileOpts.family_status || []}
                  onChange={(v) => setLead({ ...lead, family_status: v })}
                />

                {/* Challenges */}
                <div>
                  <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">
                    Your biggest money challenges (pick any)
                  </label>
                  <div className="mt-3 grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {(profileOpts.challenges || []).map((c) => {
                      const sel = lead.challenges.includes(c);
                      return (
                        <button
                          type="button"
                          key={c}
                          data-testid={`challenge-${c.slice(0, 12)}`}
                          onClick={() => toggleChallenge(c)}
                          className={`flex items-start gap-3 text-left rounded-xl border px-4 py-3 text-sm transition-all ${
                            sel
                              ? "border-[#C6A052] bg-[#C6A052]/5 text-[#0F1E47]"
                              : "border-[#D8D6D0] bg-[#F9F8F6] text-[#606D71] hover:border-[#0F1E47]"
                          }`}
                        >
                          {sel ? (
                            <CheckSquare className="h-4 w-4 mt-0.5 text-[#0F1E47] shrink-0" strokeWidth={2} />
                          ) : (
                            <Square className="h-4 w-4 mt-0.5 text-[#A1A39D] shrink-0" strokeWidth={1.5} />
                          )}
                          <span className="leading-snug">{c}</span>
                        </button>
                      );
                    })}
                  </div>
                </div>

                {/* Webinar */}
                <ProfileSelect
                  label="Would you like to be notified about webinars on a fresh perspective to money?"
                  testIdPrefix="webinar"
                  value={lead.webinar_optin}
                  options={profileOpts.webinar_optin || []}
                  onChange={(v) => setLead({ ...lead, webinar_optin: v })}
                />

                {/* Consent (DPDP / GDPR) */}
                <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5 space-y-3" data-testid="consent-block">
                  <label className="flex items-start gap-3 text-sm text-[#606D71] cursor-pointer">
                    <input
                      type="checkbox"
                      required
                      checked={lead.consent_privacy}
                      onChange={(e) => setLead({ ...lead, consent_privacy: e.target.checked })}
                      data-testid="consent-privacy"
                      className="mt-1 accent-[#0F1E47] h-4 w-4"
                    />
                    <span>
                      I consent to my data being processed to generate my score, per the{" "}
                      <a href="/privacy" target="_blank" rel="noopener noreferrer" className="text-[#0F1E47] underline">Privacy Policy</a>
                      {" "}(India DPDP Act, 2023 + EU GDPR). <span className="text-[#0F1E47]">Required.</span>
                    </span>
                  </label>
                  <label className="flex items-start gap-3 text-sm text-[#606D71] cursor-pointer">
                    <input
                      type="checkbox"
                      checked={lead.consent_marketing}
                      onChange={(e) => setLead({ ...lead, consent_marketing: e.target.checked })}
                      data-testid="consent-marketing"
                      className="mt-1 accent-[#0F1E47] h-4 w-4"
                    />
                    <span>
                      I'd like occasional money tips and webinar invites. <span className="text-[#A1A39D]">Optional. Unsubscribe anytime.</span>
                    </span>
                  </label>
                </div>

                <button
                  data-testid="submit-quiz-button"
                  type="submit"
                  disabled={submitting}
                  className="group inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-8 py-4 font-medium hover:bg-[#0F1E47]/90 transition-colors disabled:opacity-60"
                >
                  {submitting ? "Calculating…" : (coupleParam ? "Complete & see comparison" : "Generate My Financial Dossier")}
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </button>
              </form>
            </motion.div>
          )}

          {/* STEP 3.5: Teaser (partial reveal) */}
          {step === "teaser" && (
            <motion.div
              key="teaser"
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -24 }}
              transition={{ duration: 0.5 }}
              className="max-w-xl mx-auto text-center pt-6"
              data-testid="teaser-step"
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">
                Your score is ready
              </div>
              <h1 className="font-display text-4xl md:text-5xl font-black text-[#0F1E47] tracking-tight">
                Hi {lead.name.split(" ")[0]} — we've calculated your Quotient.
              </h1>
              <div className="mt-10 relative rounded-3xl bg-[#0F1E47] text-[#F9F8F6] p-10 overflow-hidden">
                <div className="absolute -top-16 -right-16 w-64 h-64 rounded-full opacity-30 blur-3xl" style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} />
                <div className="relative">
                  <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#EFECE5]/70">Your Financial Fitness Quotient</div>
                  <div className="font-display text-8xl md:text-9xl font-black leading-none mt-3 select-none flex items-end justify-center gap-2">
                    <span className="filter blur-md opacity-90">88</span>
                    <span className="text-3xl text-[#EFECE5]/50 pb-3">/100</span>
                  </div>
                  <div className="mt-6 flex justify-center">
                    <Lock className="h-8 w-8 text-[#0F1E47]" strokeWidth={1.5} />
                  </div>
                </div>
              </div>
              <p className="mt-8 text-[#606D71] text-lg max-w-md mx-auto">
                Tell us where to send your score and you'll unlock your full breakdown, archetype, finance age and a personalised action plan.
              </p>
              <button
                onClick={() => setStep("profile")}
                data-testid="unlock-results-button"
                className="group mt-8 inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-8 py-4 font-medium hover:bg-[#0F1E47]/90 transition-colors"
              >
                Unlock my full results
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
              </button>
              <div className="mt-4 text-xs text-[#A1A39D]">
                Takes 30 seconds. No spam, no calls. <a href="/privacy" target="_blank" rel="noopener noreferrer" className="underline hover:text-[#0F1E47]">Privacy.</a>
              </div>
            </motion.div>
          )}

          {/* STEP 4: Submitting */}
          {step === "submitting" && (
            <motion.div
              key="submit"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="max-w-md mx-auto text-center pt-20"
              data-testid="quiz-submitting"
            >
              <div className="font-display text-3xl font-bold text-[#0F1E47]">
                Calculating your fitness…
              </div>
              <p className="mt-4 text-[#606D71]">Crunching 32 data points across 4 dimensions.</p>
              <div className="mt-10 flex justify-center">
                <div className="h-2 w-48 rounded-full bg-[#EFECE5] overflow-hidden">
                  <motion.div
                    className="h-full bg-[#0F1E47]"
                    initial={{ width: 0 }}
                    animate={{ width: "100%" }}
                    transition={{ duration: 1.5, ease: "easeInOut" }}
                  />
                </div>
              </div>
            </motion.div>
          )}
        </AnimatePresence>
      </div>
    </div>
  );
}

function ProfileSelect({ label, options, value, onChange, testIdPrefix }) {
  return (
    <div>
      <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">{label}</label>
      <div className="mt-3 flex flex-wrap gap-2">
        {options.map((opt) => {
          const sel = value === opt;
          return (
            <button
              type="button"
              key={opt}
              data-testid={`${testIdPrefix}-${opt.slice(0, 12).replace(/\s+/g, "-")}`}
              onClick={() => onChange(opt)}
              className={`rounded-full border px-4 py-2 text-sm transition-all ${
                sel
                  ? "border-[#C6A052] bg-[#C6A052] text-[#0F1E47]"
                  : "border-[#D8D6D0] bg-[#F9F8F6] text-[#606D71] hover:border-[#0F1E47] hover:text-[#0F1E47]"
              }`}
            >
              {opt}
            </button>
          );
        })}
      </div>
    </div>
  );
}
