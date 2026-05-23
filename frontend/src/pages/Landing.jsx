import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, ShieldCheck, TrendingUp, PiggyBank, HeartPulse, Share2, Clock, Sparkles } from "lucide-react";
import Header, { HERO_BG_URL } from "../components/Header";

const fadeUp = {
  initial: { opacity: 0, y: 24 },
  whileInView: { opacity: 1, y: 0 },
  viewport: { once: true, margin: "-50px" },
  transition: { duration: 0.6, ease: "easeOut" },
};

const categories = [
  { icon: HeartPulse, label: "Habits & Discipline", desc: "How you manage day-to-day money — spending, planning, bills and documents." },
  { icon: ShieldCheck, label: "Savings & Preparedness", desc: "Your safety net — emergency funds, debt, insurance, nominees and estate." },
  { icon: TrendingUp, label: "Investing & Wealth", desc: "How your money grows — income sources, goals, portfolio and taxes." },
  { icon: PiggyBank, label: "Mindset & Wellbeing", desc: "How you think and feel about money — knowledge, confidence, risk and growth." },
];

const steps = [
  { n: "01", title: "Answer 32 questions", desc: "Takes 5–7 minutes. No jargon, no judgement." },
  { n: "02", title: "Get your fitness score", desc: "A clear 0–100 number with a 4-section breakdown." },
  { n: "03", title: "Share & take action", desc: "Personalised tips and a shareable scorecard." },
];

export default function Landing() {
  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="landing-page">
      <Header />

      {/* HERO */}
      <section className="relative px-6 md:px-12 pt-8 pb-24 md:pb-32 overflow-hidden">
        <div className="absolute -top-32 -right-32 w-[640px] h-[640px] rounded-full opacity-30 blur-3xl"
             style={{ background: "radial-gradient(circle, #F5C518 0%, transparent 60%)" }} aria-hidden />
        <div className="grid grid-cols-1 md:grid-cols-12 gap-8 md:gap-12 max-w-7xl mx-auto relative">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: "easeOut" }}
            className="md:col-span-7"
          >
            <div className="inline-flex items-center gap-2 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-4 py-2 mb-8">
              <Sparkles className="h-4 w-4 text-[#0A1A35]" strokeWidth={1.5} />
              <span className="text-xs uppercase tracking-[0.2em] font-bold text-[#606D71]">
                A Sharath Mascarenhas initiative
              </span>
            </div>
            <h1
              className="font-display text-4xl sm:text-5xl md:text-6xl lg:text-7xl font-black tracking-tight text-[#0A1A35] leading-[0.95]"
              data-testid="hero-heading"
            >
              Measure the <em className="text-[#F5C518] not-italic" style={{ fontFamily: "Caveat, cursive", fontWeight: 600, fontSize: "1.15em", lineHeight: 0.9 }}>strength</em>
              <br className="hidden sm:block" /> of your financial life.
            </h1>
            <p className="font-script text-xl md:text-2xl text-[#606D71] mt-3 italic">…from financial stress to financial success.</p>
            <p className="mt-6 md:mt-8 text-base md:text-xl text-[#606D71] max-w-xl leading-relaxed">
              The Financial Fitness Quotient is a 6-minute assessment of your money habits across{" "}
              <span className="text-[#0A1A35] font-semibold">four dimensions</span> — designed to give you a clear, honest baseline and a clear path forward.
            </p>
            <div className="mt-8 md:mt-10 flex flex-col sm:flex-row gap-4">
              <Link
                to="/quiz"
                data-testid="hero-cta-start"
                className="group inline-flex items-center justify-center gap-2 rounded-full bg-[#0A1A35] text-white px-7 md:px-8 py-3.5 md:py-4 font-medium hover:bg-[#0A1A35]/90 transition-colors"
              >
                Start the free test
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
              </Link>
              <div className="inline-flex items-center gap-2 text-sm text-[#A1A39D]">
                <Clock className="h-4 w-4" strokeWidth={1.5} />
                6 minutes · No credit card · Private
              </div>
            </div>

            <div className="mt-12 md:mt-16 flex items-center gap-6 md:gap-8 flex-wrap">
              <div>
                <div className="font-display text-3xl md:text-4xl font-black text-[#0A1A35]">32</div>
                <div className="text-[10px] md:text-xs uppercase tracking-[0.2em] text-[#A1A39D] mt-1">honest questions</div>
              </div>
              <div className="h-12 w-px bg-[#D8D6D0]" />
              <div>
                <div className="font-display text-3xl md:text-4xl font-black text-[#0A1A35]">4</div>
                <div className="text-[10px] md:text-xs uppercase tracking-[0.2em] text-[#A1A39D] mt-1">life dimensions</div>
              </div>
              <div className="h-12 w-px bg-[#D8D6D0]" />
              <div>
                <div className="font-display text-3xl md:text-4xl font-black text-[#0A1A35]">1</div>
                <div className="text-[10px] md:text-xs uppercase tracking-[0.2em] text-[#A1A39D] mt-1">clear plan</div>
              </div>
            </div>
          </motion.div>

          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="md:col-span-5 relative"
          >
            <div className="relative rounded-3xl overflow-hidden border border-[#D8D6D0] bg-[#EFECE5] aspect-[4/5]">
              <img
                src={HERO_BG_URL}
                alt="Organic abstract"
                className="w-full h-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-tr from-[#0A1A35]/40 via-transparent to-transparent" />
              <div className="absolute bottom-6 left-6 right-6 rounded-2xl bg-[#F9F8F6]/95 backdrop-blur px-5 py-4 border border-[#D8D6D0]">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">Sample score</div>
                <div className="flex items-end justify-between mt-2">
                  <div className="font-display text-5xl font-black text-[#0A1A35]">73<span className="text-2xl text-[#A1A39D]">/100</span></div>
                  <div className="text-right">
                    <div className="text-xs uppercase tracking-widest text-[#0A1A35] font-bold">Financially Fit</div>
                    <div className="text-xs text-[#A1A39D] mt-1">+12 pts vs avg</div>
                  </div>
                </div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* CATEGORIES */}
      <section className="px-6 md:px-12 py-20 md:py-28 bg-[#EFECE5]" data-testid="categories-section">
        <div className="max-w-7xl mx-auto">
          <motion.div {...fadeUp}>
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0A1A35] mb-4">What we measure</div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight text-[#0A1A35] max-w-2xl">
              Four pillars of a financially fit life.
            </h2>
          </motion.div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mt-16">
            {categories.map((c, i) => (
              <motion.div
                key={c.label}
                initial={{ opacity: 0, y: 24 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: i * 0.08 }}
                className="bg-[#F9F8F6] border border-[#D8D6D0] rounded-2xl p-8 md:p-10 hover:-translate-y-1 hover:border-[#0A1A35] transition-all duration-300"
                data-testid={`category-card-${c.label.toLowerCase().replace(/\s+/g, "-")}`}
              >
                <div className="flex items-start gap-5">
                  <div className="h-14 w-14 rounded-2xl bg-[#0A1A35] flex items-center justify-center shrink-0">
                    <c.icon className="h-7 w-7 text-[#F9F8F6]" strokeWidth={1.5} />
                  </div>
                  <div>
                    <h3 className="font-display text-2xl font-bold text-[#0A1A35]">{c.label}</h3>
                    <p className="mt-3 text-base text-[#606D71] leading-relaxed">{c.desc}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="px-6 md:px-12 py-20 md:py-28" data-testid="how-it-works">
        <div className="max-w-7xl mx-auto">
          <motion.div {...fadeUp} className="max-w-2xl">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0A1A35] mb-4">How it works</div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight text-[#0A1A35]">
              Three steps to clarity.
            </h2>
          </motion.div>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 mt-16">
            {steps.map((s, i) => (
              <motion.div
                key={s.n}
                initial={{ opacity: 0, y: 24 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.5, delay: i * 0.1 }}
                className="border-t border-[#0A1A35] pt-6"
              >
                <div className="font-mono-fynfit text-sm text-[#0A1A35]">{s.n}</div>
                <div className="font-display text-2xl font-bold text-[#0A1A35] mt-3">{s.title}</div>
                <p className="mt-3 text-[#606D71]">{s.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* WHY SHARE */}
      <section className="px-6 md:px-12 py-20 md:py-28 bg-[#0A1A35] text-[#F9F8F6]" data-testid="share-section">
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-12 gap-10 items-center">
          <div className="md:col-span-7">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0A1A35] mb-4">Built to share</div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight">
              Challenge your friends to beat your score.
            </h2>
            <p className="mt-6 text-lg text-[#EFECE5]/85 max-w-xl">
              Every result generates a beautiful shareable card for WhatsApp, X, LinkedIn, Facebook
              and Instagram. Money conversations shouldn’t be taboo — start one.
            </p>
            <Link
              to="/quiz"
              data-testid="share-cta-start"
              className="mt-8 inline-flex items-center gap-2 rounded-full bg-[#F5C518] text-[#0A1A35] px-8 py-4 font-medium hover:bg-[#F5C518]/85 transition-colors"
            >
              <Share2 className="h-4 w-4" strokeWidth={2} />
              Get your score
            </Link>
          </div>
          <div className="md:col-span-5">
            <div className="rounded-3xl bg-[#F9F8F6] text-[#0A1A35] p-8 md:p-10">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">FynFit Score</div>
              <div className="font-display text-7xl font-black mt-3">82<span className="text-3xl text-[#A1A39D]">/100</span></div>
              <div className="text-[#0A1A35] font-bold uppercase tracking-wider text-sm mt-2">Peak Financial Fitness</div>
              <div className="mt-8 grid grid-cols-2 gap-4">
                {["Habits 88", "Preparedness 75", "Investing 84", "Mindset 79"].map((t) => (
                  <div key={t} className="rounded-xl bg-[#EFECE5] px-4 py-3 text-sm font-mono-fynfit">{t}</div>
                ))}
              </div>
              <div className="mt-6 text-xs text-[#A1A39D]">fynfit.app/results/sample</div>
            </div>
          </div>
        </div>
      </section>

      {/* FAQ / FINAL CTA */}
      <section className="px-6 md:px-12 py-24 md:py-32" data-testid="final-cta">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="font-display text-4xl md:text-6xl font-black tracking-tight text-[#0A1A35]">
            Ready to find out?
          </h2>
          <p className="mt-6 text-lg text-[#606D71]">
            No credit card. No spam. Just a clear picture of where you stand — and where to go next.
          </p>
          <Link
            to="/quiz"
            data-testid="final-cta-start"
            className="mt-10 inline-flex items-center gap-2 rounded-full bg-[#0A1A35] text-white px-10 py-5 text-lg font-medium hover:bg-[#0A1A35]/90 transition-colors"
          >
            Start your free assessment
            <ArrowRight className="h-5 w-5" />
          </Link>
        </div>
      </section>

      <footer className="px-6 md:px-12 py-10 border-t border-[#D8D6D0] flex flex-col md:flex-row items-center justify-between gap-4 text-sm text-[#A1A39D]">
        <div>© {new Date().getFullYear()} The Financial Fitness Quotient · A Sharath Mascarenhas initiative.</div>
        <div className="flex items-center gap-4 md:gap-6">
          <Link to="/privacy" className="hover:text-[#0A1A35]" data-testid="footer-privacy-link">Privacy & DPDP</Link>
          <Link to="/leaderboard" className="hover:text-[#0A1A35]" data-testid="footer-leaderboard-link">Leaderboard</Link>
          <Link to="/admin/login" className="hover:text-[#0A1A35]" data-testid="footer-admin-link">Admin</Link>
        </div>
      </footer>
    </div>
  );
}
