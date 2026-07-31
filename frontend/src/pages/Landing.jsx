import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, ShieldCheck, TrendingUp, PiggyBank, HeartPulse, Share2, Clock, Sparkles, Lock, EyeOff, Ban, Scale, Microscope, BookOpen } from "lucide-react";
import Header, { HERO_BG_URL } from "../components/Header";
import { api } from "../lib/api";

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

// Rotating curiosity gaps — kept short and tension-laden.
// Static pool today; can swap to live aggregates from the leads collection later.
const CURIOSITY_LINES = [
  "High earners often score lower than expected.",
  "Most people overestimate their financial resilience.",
  "Your savings rate matters more than your salary.",
  "The most fragile profiles aren't the lowest earners.",
  "Small blind spots compound silently over a decade.",
  "Two people with identical incomes can be a decade apart in financial age.",
];

export default function Landing() {
  const [stats, setStats] = useState(null);
  const [curiosityIdx, setCuriosityIdx] = useState(0);

  // Live public stats for the social-proof strip
  useEffect(() => {
    let alive = true;
    api.get("/stats/public")
      .then((r) => { if (alive) setStats(r.data); })
      .catch(() => {});
    return () => { alive = false; };
  }, []);

  // Rotate the curiosity line every 4.5s
  useEffect(() => {
    const t = setInterval(() => {
      setCuriosityIdx((i) => (i + 1) % CURIOSITY_LINES.length);
    }, 4500);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="landing-page">
      <Header />

      {/* HERO — luxury navy + gold flowing backdrop with glassmorphic content panel */}
      <section className="relative px-5 sm:px-6 md:px-12 pt-6 sm:pt-8 pb-20 md:pb-32 overflow-hidden">
        {/* Luxury flowing-curves backdrop (CSS-only, no AI image) */}
        <div
          className="absolute inset-0 pointer-events-none"
          aria-hidden
          style={{
            zIndex: 0,
            background:
              "radial-gradient(140% 90% at 85% 15%, rgba(198,160,82,0.18) 0%, transparent 55%), radial-gradient(120% 80% at 5% 85%, rgba(15,30,71,0.12) 0%, transparent 60%), #F9F8F6",
          }}
        />
        <svg
          className="absolute inset-0 w-full h-full opacity-[0.32] pointer-events-none"
          style={{ zIndex: 0 }}
          viewBox="0 0 1440 900"
          preserveAspectRatio="none"
          aria-hidden
        >
          <defs>
            <linearGradient id="ff-gold-flow" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#C6A052" stopOpacity="0" />
              <stop offset="55%" stopColor="#C6A052" stopOpacity="0.55" />
              <stop offset="100%" stopColor="#C6A052" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="ff-navy-flow" x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#0F1E47" stopOpacity="0" />
              <stop offset="55%" stopColor="#0F1E47" stopOpacity="0.35" />
              <stop offset="100%" stopColor="#0F1E47" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path d="M -50 220 C 280 80, 620 360, 980 200 S 1500 420, 1600 280" stroke="url(#ff-gold-flow)" strokeWidth="1.4" fill="none" />
          <path d="M -50 360 C 320 220, 680 520, 1040 340 S 1520 560, 1600 420" stroke="url(#ff-gold-flow)" strokeWidth="1" fill="none" />
          <path d="M -50 560 C 360 420, 720 720, 1080 560 S 1520 760, 1600 620" stroke="url(#ff-navy-flow)" strokeWidth="1.2" fill="none" />
          <path d="M -50 720 C 280 600, 640 880, 1020 720 S 1520 900, 1600 780" stroke="url(#ff-gold-flow)" strokeWidth="0.8" fill="none" />
        </svg>
        <div className="absolute -top-32 -right-32 w-[420px] sm:w-[640px] h-[420px] sm:h-[640px] rounded-full opacity-25 sm:opacity-30 blur-3xl"
             style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} aria-hidden />
        <div className="absolute -bottom-40 -left-32 w-[420px] sm:w-[560px] h-[420px] sm:h-[560px] rounded-full opacity-20 blur-3xl"
             style={{ background: "radial-gradient(circle, #0F1E47 0%, transparent 60%)" }} aria-hidden />
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 md:gap-12 max-w-7xl mx-auto relative z-10">
          <motion.div
            initial={{ opacity: 0, y: 30 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.7, ease: "easeOut" }}
            className="lg:col-span-7"
          >
            {/* HOOK — bigger, brand-led (no personal name in hero) */}
            <h1
              className="font-display font-black tracking-tight text-[#0F1E47] leading-[0.92]"
              style={{ fontSize: "clamp(2.6rem, 8vw, 5.5rem)" }}
              data-testid="hero-heading"
            >
              Your income doesn't determine your financial
              {" "}
              <em
                className="text-[#C6A052] not-italic"
                style={{ fontFamily: "Caveat, cursive", fontWeight: 600, fontSize: "1.12em", lineHeight: 0.9 }}
              >
                fitness
              </em>.
              <br className="hidden sm:block" />
              {" "}Your habits do.
            </h1>
            <p className="font-script text-xl sm:text-2xl text-[#606D71] mt-3 italic">…from financial stress to financial success.</p>

            {/* Curiosity strip — bigger, gold-led, centre-rail layout, taller pill */}
            <div
              className="mt-7 sm:mt-8 max-w-2xl rounded-2xl bg-[#0F1E47] text-[#F9F8F6] px-4 sm:px-5 py-3.5 sm:py-4 flex items-start sm:items-center gap-3 sm:gap-4 overflow-hidden"
              data-testid="curiosity-strip"
              aria-live="polite"
            >
              <span className="hidden sm:inline-block text-[10px] uppercase tracking-[0.22em] font-black text-[#C6A052] shrink-0 self-center">
                Did you know
              </span>
              <span className="sm:hidden inline-block text-[10px] uppercase tracking-[0.22em] font-black text-[#C6A052] shrink-0">
                ★
              </span>
              <span className="hidden sm:block h-6 w-px bg-[#C6A052]/40 self-center" />
              <motion.span
                key={curiosityIdx}
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, ease: "easeOut" }}
                className="text-[15px] sm:text-base md:text-lg font-semibold leading-snug flex-1"
                data-testid="curiosity-line"
              >
                {CURIOSITY_LINES[curiosityIdx]}
              </motion.span>
            </div>

            <p className="mt-6 md:mt-7 text-base md:text-xl text-[#606D71] max-w-xl leading-relaxed">
              The Financial Fitness Quotient is a 6-minute audit of how your money <em className="not-italic font-semibold text-[#0F1E47]">actually behaves</em> — across <span className="text-[#0F1E47] font-semibold">four dimensions</span>. Small blind spots compound silently; knowing yours is the cheapest fix you'll make this year.
            </p>

            <div className="mt-8 md:mt-10 flex flex-col sm:flex-row sm:items-center gap-4">
              <Link
                to="/quiz"
                data-testid="hero-cta-start"
                className="group inline-flex items-center justify-center gap-2 rounded-full bg-[#0F1E47] text-[#C6A052] hover:bg-[#C6A052] hover:text-[#0F1E47] border-2 border-[#C6A052] px-7 md:px-9 py-3.5 md:py-4 font-bold tracking-wide transition-colors"
              >
                Reveal My Score
                <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
              </Link>
              {/* Trust badges — bold + gold-iconed, NOT greyed out */}
              <div className="flex flex-wrap items-center gap-2 sm:gap-2.5" data-testid="hero-trust-badges">
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
                  <Clock className="h-3.5 w-3.5 text-[#C6A052]" strokeWidth={2.2} />
                  6 minutes
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
                  <ShieldCheck className="h-3.5 w-3.5 text-[#C6A052]" strokeWidth={2.2} />
                  No bank access
                </span>
                <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
                  <Lock className="h-3.5 w-3.5 text-[#C6A052]" strokeWidth={2.2} />
                  No credit card
                </span>
              </div>
            </div>

            {/* Live social-proof strip */}
            <div className="mt-10 md:mt-12 inline-flex flex-wrap items-center gap-x-6 sm:gap-x-8 gap-y-3 rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] px-4 sm:px-5 md:px-6 py-4 max-w-full" data-testid="social-proof-strip">
              <div>
                <div className="font-display text-2xl md:text-3xl font-black text-[#0F1E47] leading-none">
                  {stats ? stats.total_assessments.toLocaleString() : "—"}
                  <span className="text-[#C6A052]">+</span>
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] text-[#A1A39D] mt-1">dossiers generated</div>
              </div>
              <div className="h-10 w-px bg-[#D8D6D0]" />
              <div>
                <div className="font-display text-2xl md:text-3xl font-black text-[#0F1E47] leading-none">
                  {stats && stats.average_score != null ? stats.average_score : "—"}<span className="text-[#A1A39D] text-base">/100</span>
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] text-[#A1A39D] mt-1">avg fitness score</div>
              </div>
              <div className="h-10 w-px bg-[#D8D6D0]" />
              <div>
                <div className="font-display text-2xl md:text-3xl font-black text-[#0F1E47] leading-none">
                  <span className="text-[#C6A052]">+</span>{stats ? stats.this_week_count : "—"}
                </div>
                <div className="text-[10px] uppercase tracking-[0.18em] text-[#A1A39D] mt-1">this week</div>
              </div>
            </div>
          </motion.div>

          {/* RIGHT VISUAL — abstract brand panel (no photo background, no nationalist tones) */}
          <motion.div
            initial={{ opacity: 0, scale: 0.95 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.8, delay: 0.2 }}
            className="lg:col-span-5 relative order-first lg:order-last"
          >
            <div
              className="relative rounded-3xl overflow-hidden border border-[#0F1E47]/20 aspect-[5/4] sm:aspect-[4/5] flex items-end p-5 sm:p-6"
              style={{
                background: "radial-gradient(120% 90% at 10% 10%, #1B2E5E 0%, #0F1E47 55%, #0A1430 100%)",
              }}
            >
              {/* Decorative gold rings */}
              <div className="absolute -top-24 -right-24 w-72 h-72 rounded-full border border-[#C6A052]/30" aria-hidden />
              <div className="absolute -top-16 -right-16 w-56 h-56 rounded-full border border-[#C6A052]/20" aria-hidden />
              <div className="absolute -bottom-20 -left-20 w-48 h-48 rounded-full opacity-25"
                   style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} aria-hidden />

              {/* Sample score panel */}
              <div className="relative rounded-2xl bg-[#F9F8F6]/95 backdrop-blur px-5 py-5 border border-[#C6A052]/30 w-full shadow-2xl shadow-[#0A1430]/40">
                <div className="flex items-center gap-1.5">
                  <span className="inline-block h-1.5 w-1.5 rounded-full bg-[#C6A052]" />
                  <div className="text-[10px] uppercase tracking-[0.22em] font-black text-[#C6A052]">Sample score</div>
                </div>
                <div className="flex items-end justify-between mt-3">
                  <div className="font-display text-6xl sm:text-7xl font-black text-[#0F1E47] leading-none">
                    73<span className="text-2xl text-[#A1A39D]">/100</span>
                  </div>
                  <div className="text-right">
                    <div className="text-[10px] uppercase tracking-[0.18em] text-[#0F1E47] font-black">Financially Fit</div>
                    <div className="text-[11px] text-[#C6A052] font-bold mt-1">+12 pts vs avg</div>
                  </div>
                </div>
                <div className="mt-5 grid grid-cols-2 gap-2">
                  {[
                    { label: "Habits", value: 88, tone: "gold" },
                    { label: "Preparedness", value: 75, tone: "navy" },
                    { label: "Investing", value: 84, tone: "gold" },
                    { label: "Mindset", value: 79, tone: "navy" },
                  ].map((t) => (
                    <div
                      key={t.label}
                      className={`rounded-lg px-3 py-2 text-xs flex items-center justify-between font-display font-bold ${
                        t.tone === "gold"
                          ? "bg-[#C6A052] text-[#0F1E47]"
                          : "bg-[#0F1E47] text-[#C6A052]"
                      }`}
                    >
                      <span>{t.label}</span>
                      <span className="text-base">{t.value}</span>
                    </div>
                  ))}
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
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">What we measure</div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight text-[#0F1E47] max-w-2xl">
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
                className="bg-[#F9F8F6] border border-[#D8D6D0] rounded-2xl p-8 md:p-10 hover:-translate-y-1 hover:border-[#0F1E47] transition-all duration-300"
                data-testid={`category-card-${c.label.toLowerCase().replace(/\s+/g, "-")}`}
              >
                <div className="flex items-start gap-5">
                  <div className="h-14 w-14 rounded-2xl bg-[#0F1E47] flex items-center justify-center shrink-0 border border-[#C6A052]/40 shadow-[inset_0_0_0_1px_rgba(198,160,82,0.18)]">
                    <c.icon className="h-7 w-7 text-[#C6A052]" strokeWidth={1.6} />
                  </div>
                  <div>
                    <h3 className="font-display text-2xl font-bold text-[#0F1E47]">{c.label}</h3>
                    <p className="mt-3 text-base text-[#606D71] leading-relaxed">{c.desc}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* HOW YOUR SCORE WORKS — methodology trust signal */}
      <section className="px-6 md:px-12 py-20 md:py-28" data-testid="methodology-section">
        <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-12 items-start">
          <motion.div {...fadeUp} className="lg:col-span-5">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-4 flex items-center gap-2">
              <Microscope className="h-3.5 w-3.5" /> Methodology
            </div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight text-[#0F1E47] leading-tight">
              Built on proven<br />financial principles.
            </h2>
            <p className="mt-8 text-base md:text-lg text-[#606D71] leading-[1.8]">
              Behavioural finance. Emergency-planning frameworks. Long-term wealth resilience. We adapted the rigour of institutional financial planning into a 32-signal personal audit — calibrated for Indian household realities.
            </p>
            <p className="mt-5 text-sm text-[#A1A39D] leading-[1.85]">
              The composite score is computed across four pillars, each weighted at 25%. Within each pillar, 8 questions probe distinct behavioural and structural signals. Every result includes the assumptions, the answer-grounded observations, and the confidence rating behind the number.
            </p>
          </motion.div>
          <motion.div {...fadeUp} className="lg:col-span-7 grid grid-cols-1 sm:grid-cols-2 gap-4">
            {[
              { label: "Habits & Discipline", weight: "25%", desc: "How you manage daily money — cashflow, planning, automation." },
              { label: "Savings & Preparedness", weight: "25%", desc: "Emergency fund, debt load, insurance, nominees, estate." },
              { label: "Investing & Wealth", weight: "25%", desc: "Income sources, asset allocation, goals, tax efficiency." },
              { label: "Mindset & Wellbeing", weight: "25%", desc: "Knowledge, confidence, risk posture, learning curve." },
            ].map((p, i) => (
              <motion.div
                key={p.label}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: i * 0.07 }}
                className="rounded-xl bg-[#EFECE5] border border-[#D8D6D0] px-5 py-4"
                data-testid={`pillar-weight-${i}`}
              >
                <div className="flex items-baseline justify-between gap-2">
                  <div className="text-[10px] uppercase tracking-[0.18em] font-bold text-[#C6A052]">Pillar 0{i + 1}</div>
                  <div className="font-display text-2xl font-black text-[#0F1E47]">{p.weight}</div>
                </div>
                <div className="font-display text-lg font-bold text-[#0F1E47] mt-2 leading-snug">{p.label}</div>
                <p className="text-sm text-[#606D71] mt-1 leading-relaxed">{p.desc}</p>
              </motion.div>
            ))}
          </motion.div>
        </div>
      </section>

      {/* WHAT WE DON'T DO — high-trust card */}
      <section className="px-6 md:px-12 py-20 md:py-28 bg-[#0F1E47] text-[#F9F8F6]" data-testid="what-we-dont-do">
        <div className="max-w-5xl mx-auto">
          <motion.div {...fadeUp}>
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-4 flex items-center gap-2">
              <Scale className="h-3.5 w-3.5" /> What we don't do
            </div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight">
              The trust list.
            </h2>
            <p className="mt-3 text-base md:text-lg text-[#EFECE5]/80 max-w-2xl leading-relaxed">
              Most fintech tools become quietly extractive — your data becomes their product. We're built on the opposite premise.
            </p>
          </motion.div>
          <div className="mt-10 grid grid-cols-1 md:grid-cols-2 gap-4 items-stretch">
            {[
              { icon: Lock,   title: "We don't ask for your bank login",                desc: "Not via Account Aggregator, not via screen-scraping. Period." },
              { icon: EyeOff, title: "We don't sell your data",                          desc: "Not to brokers, not to advertisers, not to insurance lead-gen networks." },
              { icon: Ban,    title: "We don't recommend commission-driven products",   desc: "No affiliate kickbacks, no upsell of policies with shared incentives." },
              { icon: ShieldCheck, title: "We delete on request",                        desc: "Email + name + answers wiped within 30 days under DPDP 2023 / GDPR." },
            ].map((c, i) => (
              <motion.div
                key={c.title}
                initial={{ opacity: 0, y: 16 }}
                whileInView={{ opacity: 1, y: 0 }}
                viewport={{ once: true }}
                transition={{ duration: 0.4, delay: i * 0.07 }}
                className="h-full rounded-xl bg-[#F9F8F6]/[0.06] border border-[#F9F8F6]/15 px-5 py-5 backdrop-blur flex"
                data-testid={`trust-promise-${i}`}
              >
                <div className="flex items-start gap-3.5">
                  <div className="h-10 w-10 rounded-full bg-[#C6A052] text-[#0F1E47] flex items-center justify-center shrink-0">
                    <c.icon className="h-5 w-5" strokeWidth={2} />
                  </div>
                  <div>
                    <div className="font-display text-lg font-bold leading-snug">{c.title}</div>
                    <p className="text-sm text-[#EFECE5]/75 mt-1.5 leading-relaxed">{c.desc}</p>
                  </div>
                </div>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* FOUNDER NOTE — Sharath */}
      <section className="px-6 md:px-12 py-20 md:py-28" data-testid="founder-note">
        <div className="max-w-4xl mx-auto">
          <motion.div {...fadeUp}>
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-4 flex items-center gap-2">
              <BookOpen className="h-3.5 w-3.5" /> A note from the founder
            </div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight text-[#0F1E47]">
              Why I built this.
            </h2>
          </motion.div>
          <motion.div {...fadeUp} className="mt-10 rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6 md:p-10">
            <div className="flex items-start gap-5">
              <div className="h-14 w-14 shrink-0 rounded-full bg-[#0F1E47] text-[#C6A052] flex items-center justify-center font-display text-xl font-black">
                SM
              </div>
              <div className="flex-1 space-y-4 text-[15px] md:text-base text-[#0F1E47] leading-relaxed">
                <p>
                  After two decades helping people in wealth management and financial services, I kept seeing the same pattern: <b>income wasn't the problem</b>. Sharp earners ending up financially fragile. Modest earners quietly building generational stability. The gap was almost always behavioural — and almost always invisible to the people living it.
                </p>
                <p>
                  Most assessment tools out there are either gated behind sales calls or built to feed lead funnels. I wanted to build something genuinely useful — a private, 6-minute audit that gives you a clear picture of where you actually stand. No bank logins. No data sale. No commission games.
                </p>
                <p>
                  This is the first piece of a longer project to make financial fitness a calmer, more measurable, more shareable conversation in Indian households. If even a few people walk away with one clearer next move, it's worth the build.
                </p>
                <p className="font-script text-2xl md:text-3xl text-[#C6A052] mt-6">— Sharath Mascarenhas</p>
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">Founder · MishMash Finserve</div>
              </div>
            </div>
          </motion.div>
        </div>
      </section>

      {/* HOW IT WORKS */}
      <section className="px-6 md:px-12 py-20 md:py-28" data-testid="how-it-works">
        <div className="max-w-7xl mx-auto">
          <motion.div {...fadeUp} className="max-w-2xl">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-4">How it works</div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight text-[#0F1E47]">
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
                className="border-t border-[#0F1E47] pt-6"
              >
                <div className="font-mono-fynfit text-sm text-[#0F1E47]">{s.n}</div>
                <div className="font-display text-2xl font-bold text-[#0F1E47] mt-3">{s.title}</div>
                <p className="mt-3 text-[#606D71]">{s.desc}</p>
              </motion.div>
            ))}
          </div>
        </div>
      </section>

      {/* WHY SHARE */}
      <section className="px-6 md:px-12 py-20 md:py-28 bg-[#0F1E47] text-[#F9F8F6]" data-testid="share-section">
        <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-12 gap-10 items-center">
          <div className="md:col-span-7">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-4">Built to share</div>
            <h2 className="font-display text-3xl md:text-5xl tracking-tight">
              Challenge your friends to beat your score.
            </h2>
            <p className="mt-6 text-lg text-[#EFECE5]/85 max-w-xl">
              Every result generates a beautiful shareable card for WhatsApp, X, LinkedIn, Facebook
              and Instagram. Money conversations shouldn't be taboo — start one.
            </p>
            <Link
              to="/quiz"
              data-testid="share-cta-start"
              className="mt-8 inline-flex items-center gap-2 rounded-full bg-[#C6A052] text-[#0F1E47] px-8 py-4 font-medium hover:bg-[#C6A052]/85 transition-colors"
            >
              <Share2 className="h-4 w-4" strokeWidth={2} />
              Analyze My Financial Fitness
            </Link>
          </div>
          <div className="md:col-span-5">
            <div className="rounded-3xl bg-[#F9F8F6] text-[#0F1E47] p-8 md:p-10">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">FynFit Score</div>
              <div className="font-display text-7xl font-black mt-3">82<span className="text-3xl text-[#A1A39D]">/100</span></div>
              <div className="text-[#0F1E47] font-bold uppercase tracking-wider text-sm mt-2">Peak Financial Fitness</div>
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
      <section className="px-6 md:px-12 py-20 md:py-24" data-testid="final-cta">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="font-display text-4xl md:text-6xl font-black tracking-tight text-[#0F1E47]">
            Ready to find out?
          </h2>
          <p className="mt-5 text-lg text-[#606D71]">
            Six minutes. No credit card. No bank access. Just a clear picture of where you actually stand — and where to go from here.
          </p>
          <Link
            to="/quiz"
            data-testid="final-cta-start"
            className="mt-8 inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-10 py-5 text-lg font-medium hover:bg-[#0F1E47]/90 transition-colors"
          >
            Reveal My Score
            <ArrowRight className="h-5 w-5" />
          </Link>
        </div>
      </section>

      <footer className="px-6 md:px-12 pt-10 pb-8 border-t border-[#D8D6D0] text-sm text-[#A1A39D]" data-testid="site-footer">
        <div className="max-w-7xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div>© {new Date().getFullYear()} The Financial Fitness Quotient · A Sharath Mascarenhas initiative.</div>
          <div className="flex items-center gap-4 md:gap-6">
            <Link to="/privacy" className="hover:text-[#0F1E47]" data-testid="footer-privacy-link">Privacy &amp; DPDP</Link>
            <Link to="/leaderboard" className="hover:text-[#0F1E47]" data-testid="footer-leaderboard-link">Leaderboard</Link>
            <Link to="/admin/login" className="hover:text-[#0F1E47]" data-testid="footer-admin-link">Admin</Link>
          </div>
        </div>
        <div className="max-w-7xl mx-auto mt-6 pt-5 border-t border-[#D8D6D0]/70 text-[11px] tracking-wide text-[#A1A39D]/90 text-center md:text-left" data-testid="footer-amfi-disclaimer">
          MishMash Finserve · An AMFI Registered Mutual Fund Distributor. Mutual fund investments are subject to market risks; please read all scheme-related documents carefully.
        </div>
      </footer>
    </div>
  );
}
