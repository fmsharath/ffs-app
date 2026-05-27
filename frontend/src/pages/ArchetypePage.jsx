import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { ArrowRight, ArrowLeft, Users, Award, Sparkles, Compass, TrendingUp, ShieldCheck } from "lucide-react";
import Header from "../components/Header";
import { api, formatApiErrorDetail } from "../lib/api";
import { toast } from "sonner";

export default function ArchetypePage() {
  const { slug } = useParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState(null);

  useEffect(() => {
    let alive = true;
    api.get(`/archetypes/${slug}`)
      .then((r) => { if (alive) setData(r.data); })
      .catch((e) => {
        if (!alive) return;
        const msg = formatApiErrorDetail(e.response?.data?.detail) || "Archetype not found";
        setErr(msg);
        toast.error(msg);
      });
    return () => { alive = false; };
  }, [slug]);

  // Minimal SEO — set document title + meta description per archetype.
  useEffect(() => {
    if (!data) return;
    const prevTitle = document.title;
    document.title = `${data.label} — Money Archetype | The Financial Fitness Quotient`;
    return () => { document.title = prevTitle; };
  }, [data]);

  if (err) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="archetype-page-error">
        <Header />
        <div className="max-w-3xl mx-auto px-6 py-24 text-center">
          <h1 className="font-display text-3xl font-black text-[#0F1E47]">Archetype not found</h1>
          <p className="mt-4 text-[#606D71]">The path <code className="font-mono-fynfit text-sm">{slug}</code> doesn't match a known archetype.</p>
          <Link to="/quiz" className="mt-8 inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-6 py-3" data-testid="back-to-quiz">
            <ArrowLeft className="h-4 w-4" /> Take the test
          </Link>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="archetype-page-loading">
        <Header />
        <div className="px-6 py-32 text-center text-[#606D71]">Loading archetype…</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="archetype-page" data-archetype={data.id}>
      <Header />

      {/* HERO */}
      <section className="px-6 md:px-12 pt-8 pb-16 md:pb-24 relative overflow-hidden">
        <div className="absolute -top-32 -right-32 w-[640px] h-[640px] rounded-full opacity-25 blur-3xl"
             style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} aria-hidden />
        <div className="max-w-5xl mx-auto relative">
          <Link to="/" className="inline-flex items-center gap-1.5 text-xs uppercase tracking-[0.18em] text-[#606D71] hover:text-[#0F1E47] mb-8" data-testid="back-link">
            <ArrowLeft className="h-3.5 w-3.5" /> Archetypes
          </Link>
          <div className="inline-flex items-center gap-2 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-4 py-2 mb-6">
            <Sparkles className="h-3.5 w-3.5 text-[#0F1E47]" strokeWidth={1.5} />
            <span className="text-[10px] uppercase tracking-[0.2em] font-bold text-[#606D71]">Money archetype</span>
          </div>
          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="font-display text-5xl sm:text-6xl md:text-7xl font-black tracking-tight text-[#0F1E47] leading-[0.95]"
            data-testid="archetype-hero-title"
          >
            {data.label}.
          </motion.h1>
          {data.tagline && (
            <p className="font-script text-2xl md:text-3xl text-[#606D71] italic mt-3">"{data.tagline}"</p>
          )}
          <p className="mt-8 text-base md:text-lg text-[#606D71] leading-relaxed max-w-3xl">
            {data.long_description || data.description}
          </p>

          {/* Aggregate stats */}
          <div className="mt-10 inline-flex flex-wrap items-center gap-x-8 gap-y-3 rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] px-5 md:px-6 py-4" data-testid="archetype-stats">
            <div>
              <div className="font-display text-2xl md:text-3xl font-black text-[#0F1E47] leading-none">
                {data.stats?.population_pct ?? 0}%
              </div>
              <div className="text-[10px] uppercase tracking-[0.18em] text-[#A1A39D] mt-1">of users are {data.label}</div>
            </div>
            <div className="h-10 w-px bg-[#D8D6D0]" />
            <div>
              <div className="font-display text-2xl md:text-3xl font-black text-[#0F1E47] leading-none">
                {data.stats?.avg_score ?? "—"}<span className="text-[#A1A39D] text-base">/100</span>
              </div>
              <div className="text-[10px] uppercase tracking-[0.18em] text-[#A1A39D] mt-1">avg score</div>
            </div>
            <div className="h-10 w-px bg-[#D8D6D0]" />
            <div>
              <div className="font-display text-2xl md:text-3xl font-black text-[#0F1E47] leading-none">
                {data.stats?.count ?? 0}
              </div>
              <div className="text-[10px] uppercase tracking-[0.18em] text-[#A1A39D] mt-1">profiles like this</div>
            </div>
          </div>
        </div>
      </section>

      {/* TRAITS */}
      {data.famous_traits && data.famous_traits.length > 0 && (
        <section className="px-6 md:px-12 py-16 md:py-20 bg-[#EFECE5]" data-testid="archetype-traits">
          <div className="max-w-5xl mx-auto">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] flex items-center gap-2 mb-4">
              <Users className="h-3.5 w-3.5" /> Famous traits
            </div>
            <h2 className="font-display text-3xl md:text-4xl tracking-tight text-[#0F1E47]">
              What makes you {data.label}.
            </h2>
            <div className="mt-8 grid grid-cols-1 md:grid-cols-3 gap-4">
              {data.famous_traits.map((t, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, y: 16 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.4, delay: i * 0.08 }}
                  className="rounded-xl bg-[#F9F8F6] border border-[#D8D6D0] p-5"
                  data-testid={`trait-${i}`}
                >
                  <div className="text-[10px] uppercase tracking-[0.18em] font-bold text-[#A1A39D]">Trait {String(i + 1).padStart(2, "0")}</div>
                  <div className="text-base font-semibold text-[#0F1E47] mt-1.5">{t}</div>
                </motion.div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* HABITS */}
      {data.common_habits && data.common_habits.length > 0 && (
        <section className="px-6 md:px-12 py-16 md:py-20" data-testid="archetype-habits">
          <div className="max-w-5xl mx-auto">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] flex items-center gap-2 mb-4">
              <Compass className="h-3.5 w-3.5" /> Common habits
            </div>
            <h2 className="font-display text-3xl md:text-4xl tracking-tight text-[#0F1E47]">
              How {data.label} typically operates.
            </h2>
            <div className="mt-8 space-y-3">
              {data.common_habits.map((h, i) => (
                <motion.div
                  key={i}
                  initial={{ opacity: 0, x: -10 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true }}
                  transition={{ duration: 0.4, delay: i * 0.06 }}
                  className="flex items-start gap-4 border-l-2 border-[#C6A052] pl-4 py-1"
                >
                  <div className="font-display text-xl font-bold text-[#C6A052] w-6 shrink-0">{String(i + 1).padStart(2, "0")}</div>
                  <div className="text-[15px] text-[#0F1E47] leading-relaxed">{h}</div>
                </motion.div>
              ))}
            </div>
          </div>
        </section>
      )}

      {/* GROWTH EDGE */}
      {data.growth_edge && (
        <section className="px-6 md:px-12 py-16 md:py-20 bg-[#0F1E47] text-[#F9F8F6]" data-testid="archetype-growth">
          <div className="max-w-5xl mx-auto">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] flex items-center gap-2 mb-4">
              <TrendingUp className="h-3.5 w-3.5" /> Growth edge
            </div>
            <h2 className="font-display text-3xl md:text-4xl tracking-tight">
              The one move that compounds for you.
            </h2>
            <p className="mt-6 text-lg md:text-xl text-[#EFECE5]/85 leading-relaxed max-w-3xl">
              {data.growth_edge}
            </p>
          </div>
        </section>
      )}

      {/* CTA */}
      <section className="px-6 md:px-12 py-20 md:py-28" data-testid="archetype-cta">
        <div className="max-w-3xl mx-auto text-center">
          <div className="inline-flex items-center gap-1.5 text-[10px] uppercase tracking-[0.2em] font-bold text-[#C6A052]">
            <Award className="h-3.5 w-3.5" /> Find your own
          </div>
          <h2 className="font-display text-3xl md:text-5xl font-black tracking-tight text-[#0F1E47] mt-4">
            Are you {data.label}?
          </h2>
          <p className="mt-5 text-base md:text-lg text-[#606D71]">
            Take the 6-minute Financial Fitness Quotient to find out where you really stand. No credit card. No bank access.
          </p>
          <Link
            to="/quiz"
            data-testid="archetype-cta-start"
            className="mt-8 inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-8 py-4 text-base font-medium hover:bg-[#0F1E47]/90 transition-colors"
          >
            Reveal My Score <ArrowRight className="h-4 w-4" />
          </Link>
          <div className="mt-6 inline-flex items-center gap-1.5 text-xs text-[#A1A39D]">
            <ShieldCheck className="h-3.5 w-3.5" strokeWidth={1.5} /> Private. No bank access required.
          </div>
        </div>
      </section>
    </div>
  );
}
