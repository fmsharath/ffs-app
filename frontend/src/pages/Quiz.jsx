import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion, AnimatePresence } from "framer-motion";
import { ArrowLeft, ArrowRight, Mail, User, Phone } from "lucide-react";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

const CATEGORY_LABELS = {
  savings: "Savings",
  behaviour: "Money Behaviour",
  investments: "Investments",
  insurance: "Insurance",
};

export default function Quiz() {
  const navigate = useNavigate();
  const [step, setStep] = useState("lead"); // 'lead' | 'quiz' | 'submit'
  const [questions, setQuestions] = useState([]);
  const [idx, setIdx] = useState(0);
  const [answers, setAnswers] = useState({});
  const [lead, setLead] = useState({ name: "", email: "", phone: "" });
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api.get("/quiz/questions")
      .then((r) => setQuestions(r.data.questions))
      .catch((e) => toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Failed to load questions"));
  }, []);

  const total = questions.length;
  const current = questions[idx];
  const progressPct = total ? Math.round(((idx + 1) / total) * 100) : 0;

  function selectOption(optionId) {
    if (!current) return;
    setAnswers((prev) => ({ ...prev, [current.id]: optionId }));
    // Auto-advance after small delay
    setTimeout(() => {
      if (idx < total - 1) {
        setIdx((i) => i + 1);
      } else {
        submitQuiz({ ...answers, [current.id]: optionId });
      }
    }, 250);
  }

  async function submitQuiz(finalAnswers) {
    if (submitting) return;
    setSubmitting(true);
    setStep("submit");
    const payload = {
      name: lead.name,
      email: lead.email,
      phone: lead.phone,
      answers: Object.entries(finalAnswers).map(([qid, oid]) => ({ question_id: qid, option_id: oid })),
    };
    try {
      const { data } = await api.post("/leads", payload);
      navigate(`/results/${data.result_id}`, { replace: true });
    } catch (e) {
      toast.error(formatApiErrorDetail(e.response?.data?.detail) || "Submission failed");
      setStep("quiz");
      setSubmitting(false);
    }
  }

  function startQuiz(e) {
    e.preventDefault();
    if (!lead.name.trim() || !lead.email.trim()) {
      toast.error("Please enter your name and email");
      return;
    }
    setStep("quiz");
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="quiz-page">
      <Header minimal />

      {/* Progress */}
      {step === "quiz" && (
        <div className="px-6 md:px-12 max-w-2xl mx-auto" data-testid="quiz-progress-wrap">
          <div className="flex items-center justify-between text-xs uppercase tracking-[0.2em] text-[#A1A39D] font-bold mb-3">
            <span>Question {idx + 1} of {total}</span>
            <span>{current ? CATEGORY_LABELS[current.category] : ""}</span>
          </div>
          <div className="h-1.5 bg-[#EFECE5] rounded-full overflow-hidden" data-testid="progress-bar">
            <motion.div
              className="h-full bg-[#1A3626]"
              initial={{ width: 0 }}
              animate={{ width: `${progressPct}%` }}
              transition={{ duration: 0.4, ease: "easeOut" }}
            />
          </div>
        </div>
      )}

      <div className="px-6 md:px-12 py-12 md:py-20">
        <AnimatePresence mode="wait">
          {/* LEAD CAPTURE */}
          {step === "lead" && (
            <motion.div
              key="lead"
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -24 }}
              transition={{ duration: 0.4 }}
              className="max-w-xl mx-auto"
              data-testid="lead-capture-form"
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C86B53] mb-4">Almost there</div>
              <h1 className="font-display text-4xl md:text-5xl font-black text-[#1A3626] tracking-tight">
                Where should we send your scorecard?
              </h1>
              <p className="mt-5 text-[#4A4D4A] text-lg">
                We’ll email you a copy of your results and category-by-category tips. No spam, ever.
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
                    className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#1A3626] px-0 py-3 text-lg text-[#1A3626] placeholder-[#D8D6D0] transition-colors"
                  />
                </div>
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
                    className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#1A3626] px-0 py-3 text-lg text-[#1A3626] placeholder-[#D8D6D0] transition-colors"
                  />
                </div>
                <div>
                  <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] flex items-center gap-2">
                    <Phone className="h-3.5 w-3.5" strokeWidth={1.5} /> Phone <span className="text-[#D8D6D0] normal-case tracking-normal">(optional)</span>
                  </label>
                  <input
                    data-testid="lead-phone-input"
                    type="tel"
                    value={lead.phone}
                    onChange={(e) => setLead({ ...lead, phone: e.target.value })}
                    placeholder="+91 98765 43210"
                    className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#1A3626] px-0 py-3 text-lg text-[#1A3626] placeholder-[#D8D6D0] transition-colors"
                  />
                </div>
                <button
                  data-testid="start-quiz-button"
                  type="submit"
                  className="group inline-flex items-center gap-2 rounded-full bg-[#1A3626] text-white px-8 py-4 font-medium hover:bg-[#1A3626]/90 transition-colors"
                >
                  Begin the test
                  <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
                </button>
              </form>
            </motion.div>
          )}

          {/* QUIZ */}
          {step === "quiz" && current && (
            <motion.div
              key={current.id}
              initial={{ opacity: 0, x: 30 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -30 }}
              transition={{ duration: 0.35 }}
              className="max-w-2xl mx-auto pt-8"
              data-testid={`quiz-question-${current.id}`}
            >
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C86B53] mb-4">
                {CATEGORY_LABELS[current.category]}
              </div>
              <h2 className="font-display text-3xl md:text-4xl font-bold text-[#1A3626] tracking-tight leading-tight">
                {current.question}
              </h2>

              <div className="mt-10 space-y-3">
                {current.options.map((opt) => {
                  const selected = answers[current.id] === opt.id;
                  return (
                    <button
                      key={opt.id}
                      data-testid={`quiz-option-${current.id}-${opt.id}`}
                      onClick={() => selectOption(opt.id)}
                      className={`w-full text-left rounded-2xl border-2 px-6 py-5 text-lg transition-all duration-200 hover:-translate-y-0.5 ${
                        selected
                          ? "border-[#C86B53] bg-[#C86B53]/5 text-[#1A3626]"
                          : "border-[#D8D6D0] bg-[#F9F8F6] text-[#4A4D4A] hover:border-[#1A3626] hover:text-[#1A3626]"
                      }`}
                    >
                      <span className="font-medium">{opt.label}</span>
                    </button>
                  );
                })}
              </div>

              <div className="mt-10 flex items-center justify-between">
                <button
                  data-testid="quiz-back-button"
                  onClick={() => setIdx((i) => Math.max(0, i - 1))}
                  disabled={idx === 0}
                  className="inline-flex items-center gap-2 text-[#4A4D4A] hover:text-[#1A3626] disabled:opacity-30 transition-colors"
                >
                  <ArrowLeft className="h-4 w-4" /> Back
                </button>
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">
                  Click an answer to continue
                </div>
              </div>
            </motion.div>
          )}

          {/* SUBMITTING */}
          {step === "submit" && (
            <motion.div
              key="submit"
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="max-w-md mx-auto text-center pt-20"
              data-testid="quiz-submitting"
            >
              <div className="font-display text-3xl font-bold text-[#1A3626]">Calculating your fitness…</div>
              <p className="mt-4 text-[#4A4D4A]">Crunching 16 data points across 4 dimensions.</p>
              <div className="mt-10 flex justify-center">
                <div className="h-2 w-48 rounded-full bg-[#EFECE5] overflow-hidden">
                  <motion.div
                    className="h-full bg-[#1A3626]"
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
