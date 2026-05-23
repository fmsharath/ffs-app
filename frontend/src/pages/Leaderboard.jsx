import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Crown, Users, Trophy, ArrowRight, Sparkles } from "lucide-react";
import { api } from "../lib/api";
import Header from "../components/Header";

function rankBadge(i) {
  if (i === 0) return { emoji: "🥇", cls: "text-[#001AB5]" };
  if (i === 1) return { emoji: "🥈", cls: "text-[#001AB5]" };
  if (i === 2) return { emoji: "🥉", cls: "text-[#001AB5]" };
  return { emoji: `#${i + 1}`, cls: "text-[#A1A39D]" };
}

export default function Leaderboard() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/leaderboard?limit=20")
      .then((r) => setData(r.data))
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="leaderboard-page">
      <Header />

      <section className="px-6 md:px-12 py-12 md:py-20">
        <div className="max-w-5xl mx-auto">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5] mb-4 flex items-center gap-2">
              <Crown className="h-3.5 w-3.5" /> The Wall of Fit
            </div>
            <h1 className="font-display text-4xl md:text-6xl font-black text-[#001AB5] tracking-tight">
              Top fittest finances.
            </h1>
            <p className="mt-4 text-lg text-[#606D71] max-w-2xl">
              {data?.total_leads || 0} people have taken the test. Here are the top scorers and top inviters — anonymised, of course.
            </p>
          </motion.div>

          <div className="mt-12 grid grid-cols-1 lg:grid-cols-2 gap-8">
            {/* TOP SCORERS */}
            <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6 md:p-8" data-testid="top-scorers-card">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5] flex items-center gap-2 mb-1">
                <Trophy className="h-3.5 w-3.5" /> Highest scores
              </div>
              <h2 className="font-display text-2xl md:text-3xl font-bold text-[#001AB5]">Top 20 fittest</h2>

              <div className="mt-6 space-y-2">
                {loading && <div className="text-sm text-[#A1A39D]">Loading…</div>}
                {!loading && (!data?.top_scorers || data.top_scorers.length === 0) && (
                  <div className="text-sm text-[#A1A39D]" data-testid="top-scorers-empty">
                    No scores yet — be the first.
                  </div>
                )}
                {data?.top_scorers?.map((s, i) => {
                  const b = rankBadge(i);
                  return (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, x: -8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ duration: 0.3, delay: i * 0.03 }}
                      className="flex items-center justify-between rounded-xl bg-[#F9F8F6] border border-[#D8D6D0] px-4 py-3"
                      data-testid={`scorer-row-${i}`}
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <div className={`text-lg font-mono-fynfit font-bold w-10 shrink-0 ${b.cls}`}>{b.emoji}</div>
                        <div className="min-w-0">
                          <div className="text-[#001AB5] font-medium truncate">{s.name}</div>
                          {s.archetype && <div className="text-xs text-[#A1A39D] truncate">{s.archetype}</div>}
                        </div>
                      </div>
                      <div className="font-display text-2xl font-black text-[#001AB5]">
                        {s.score}<span className="text-xs text-[#A1A39D]">/100</span>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </div>

            {/* TOP INVITERS */}
            <div className="rounded-2xl bg-[#001AB5] text-[#F9F8F6] p-6 md:p-8" data-testid="top-inviters-card">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5] flex items-center gap-2 mb-1">
                <Users className="h-3.5 w-3.5" /> Most viral
              </div>
              <h2 className="font-display text-2xl md:text-3xl font-bold">Top inviters</h2>

              <div className="mt-6 space-y-2">
                {loading && <div className="text-sm text-[#EFECE5]/60">Loading…</div>}
                {!loading && (!data?.top_inviters || data.top_inviters.length === 0) && (
                  <div className="text-sm text-[#EFECE5]/60" data-testid="top-inviters-empty">
                    No referrals yet — invite friends from your results page.
                  </div>
                )}
                {data?.top_inviters?.map((s, i) => {
                  const b = rankBadge(i);
                  return (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, x: 8 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ duration: 0.3, delay: i * 0.03 }}
                      className="flex items-center justify-between rounded-xl bg-[#F9F8F6]/10 backdrop-blur px-4 py-3 border border-[#F9F8F6]/10"
                      data-testid={`inviter-row-${i}`}
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <div className={`text-lg font-mono-fynfit font-bold w-10 shrink-0 ${i < 3 ? "text-[#001AB5]" : "text-[#EFECE5]/60"}`}>{b.emoji}</div>
                        <div className="min-w-0">
                          <div className="font-medium truncate">{s.name}</div>
                          {s.archetype && <div className="text-xs text-[#EFECE5]/60 truncate">{s.archetype}</div>}
                        </div>
                      </div>
                      <div className="text-right shrink-0">
                        <div className="font-display text-2xl font-black">{s.invites}</div>
                        <div className="text-[10px] uppercase tracking-widest font-bold text-[#EFECE5]/60">invites</div>
                      </div>
                    </motion.div>
                  );
                })}
              </div>
            </div>
          </div>

          {/* CTA */}
          <div className="mt-16 rounded-3xl bg-[#EAD135] text-[#001AB5] p-8 md:p-12 text-center" data-testid="leaderboard-cta-section">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-white/80 mb-3 flex items-center gap-2 justify-center">
              <Sparkles className="h-3.5 w-3.5" /> Your turn
            </div>
            <h3 className="font-display text-3xl md:text-5xl font-black tracking-tight">
              Think you can crack the top 10?
            </h3>
            <Link
              to="/quiz"
              className="mt-8 inline-flex items-center gap-2 rounded-full bg-[#001AB5] text-white px-8 py-4 text-lg font-medium hover:bg-[#001AB5]/90 transition-colors"
              data-testid="leaderboard-take-test-cta"
            >
              Take the test
              <ArrowRight className="h-5 w-5" />
            </Link>
          </div>
        </div>
      </section>
    </div>
  );
}
