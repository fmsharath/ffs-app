import { Link } from "react-router-dom";
import { ArrowRight, Lock, ShieldCheck, RotateCcw } from "lucide-react";

/**
 * V3 Landing — behavioural-clarity positioning.
 *
 * Frozen copy (user-approved, Sprint 1):
 *   Headline:   Understand how you actually relate to money
 *   Sub:        A behavioural financial assessment that helps uncover
 *               the patterns shaping your financial decisions.
 *   Trust:      Private. Secure. Resumable. No bank connections required.
 *
 * Constraints honoured (DCP-aligned):
 *   - No question count
 *   - No score language
 *   - No diagnosis language
 *   - No investment / product language
 *   - Objective: curiosity, trust, recognition
 *
 * Brand: Luxury Navy (#0F1E47) + Antique Gold (#C6A052) — confirmed by user.
 */
export default function V3Landing() {
  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="v3-landing">
      {/* Minimal header — no nav, no leaderboard, no admin links surfaced */}
      <header className="px-5 sm:px-6 md:px-12 py-5 md:py-6 flex items-center justify-between">
        <Link to="/v3" className="flex items-center gap-2.5" data-testid="v3-logo-link">
          <span
            className="inline-block h-8 w-8 rounded-full shrink-0"
            style={{ backgroundColor: "#0F1E47" }}
            aria-hidden
          />
          <span className="font-display text-base sm:text-lg md:text-xl font-bold text-[#0F1E47] tracking-tight leading-none">
            The Financial Fitness Quotient<span className="text-[#0F1E47]">.</span>
          </span>
        </Link>
      </header>

      {/* HERO */}
      <section className="relative px-5 sm:px-6 md:px-12 pt-6 sm:pt-10 pb-20 md:pb-28 overflow-hidden">
        {/* Luxury navy + gold flowing-curves backdrop, CSS-only */}
        <div
          className="absolute inset-0 pointer-events-none"
          aria-hidden
          style={{
            zIndex: 0,
            background:
              "radial-gradient(140% 90% at 85% 10%, rgba(198,160,82,0.18) 0%, transparent 55%), radial-gradient(120% 80% at 5% 90%, rgba(15,30,71,0.10) 0%, transparent 60%), #F9F8F6",
          }}
        />
        <svg
          className="absolute inset-0 w-full h-full opacity-[0.30] pointer-events-none"
          style={{ zIndex: 0 }}
          viewBox="0 0 1440 900"
          preserveAspectRatio="none"
          aria-hidden
        >
          <defs>
            <linearGradient id="v3-gold-flow" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#C6A052" stopOpacity="0" />
              <stop offset="55%" stopColor="#C6A052" stopOpacity="0.55" />
              <stop offset="100%" stopColor="#C6A052" stopOpacity="0" />
            </linearGradient>
            <linearGradient id="v3-navy-flow" x1="0%" y1="100%" x2="100%" y2="0%">
              <stop offset="0%" stopColor="#0F1E47" stopOpacity="0" />
              <stop offset="55%" stopColor="#0F1E47" stopOpacity="0.30" />
              <stop offset="100%" stopColor="#0F1E47" stopOpacity="0" />
            </linearGradient>
          </defs>
          <path d="M -50 220 C 280 80, 620 360, 980 200 S 1500 420, 1600 280" stroke="url(#v3-gold-flow)" strokeWidth="1.4" fill="none" />
          <path d="M -50 360 C 320 220, 680 520, 1040 340 S 1520 560, 1600 420" stroke="url(#v3-gold-flow)" strokeWidth="1" fill="none" />
          <path d="M -50 560 C 360 420, 720 720, 1080 560 S 1520 760, 1600 620" stroke="url(#v3-navy-flow)" strokeWidth="1.2" fill="none" />
          <path d="M -50 720 C 280 600, 640 880, 1020 720 S 1520 900, 1600 780" stroke="url(#v3-gold-flow)" strokeWidth="0.8" fill="none" />
        </svg>

        <div className="relative z-10 max-w-3xl mx-auto text-left md:text-center pt-6 md:pt-14">
          <div className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-5" data-testid="v3-eyebrow">
            A behavioural mirror
          </div>

          <h1
            className="font-display font-black tracking-tight text-[#0F1E47] leading-[0.96]"
            style={{ fontSize: "clamp(2.2rem, 6.4vw, 4.6rem)" }}
            data-testid="v3-hero-heading"
          >
            Understand how you{" "}
            <em
              className="text-[#C6A052] not-italic"
              style={{ fontFamily: "Caveat, cursive", fontWeight: 600, fontSize: "1.08em", lineHeight: 0.9 }}
            >
              actually
            </em>{" "}
            relate to money.
          </h1>

          <p
            className="mt-7 md:mt-8 text-lg md:text-xl text-[#606D71] leading-relaxed mx-auto"
            style={{ maxWidth: "44rem" }}
            data-testid="v3-hero-sub"
          >
            A behavioural financial assessment that helps uncover the patterns shaping your financial decisions.
          </p>

          <div className="mt-10 md:mt-12 flex flex-col sm:flex-row items-start sm:items-center md:justify-center gap-5">
            <Link
              to="/v3/assess"
              data-testid="v3-cta-start"
              className="group inline-flex items-center justify-center gap-2 rounded-full bg-[#0F1E47] text-[#C6A052] hover:bg-[#C6A052] hover:text-[#0F1E47] border-2 border-[#C6A052] px-8 md:px-10 py-4 md:py-4 font-bold tracking-wide transition-colors"
            >
              Begin the assessment
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-1" />
            </Link>
          </div>

          {/* Trust strip — no question count, no scores, no diagnoses */}
          <div className="mt-10 md:mt-14 flex flex-wrap items-center md:justify-center gap-2 sm:gap-2.5" data-testid="v3-trust-badges">
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
              <Lock className="h-3.5 w-3.5 text-[#C6A052]" strokeWidth={2.2} />
              Private
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
              <ShieldCheck className="h-3.5 w-3.5 text-[#C6A052]" strokeWidth={2.2} />
              Secure
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
              <RotateCcw className="h-3.5 w-3.5 text-[#C6A052]" strokeWidth={2.2} />
              Resumable
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-3 py-1.5 text-[11px] sm:text-xs font-bold text-[#0F1E47]">
              <span className="h-1.5 w-1.5 rounded-full bg-[#C6A052]" aria-hidden />
              No bank connections required
            </span>
          </div>
        </div>
      </section>

      <footer className="px-6 md:px-12 pt-8 pb-10 border-t border-[#D8D6D0] text-xs text-[#A1A39D]" data-testid="v3-footer">
        <div className="max-w-5xl mx-auto text-center">
          © {new Date().getFullYear()} The Financial Fitness Quotient · A Sharath Mascarenhas initiative.
        </div>
      </footer>
    </div>
  );
}
