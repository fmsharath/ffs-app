import { useEffect, useRef, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { RadialBarChart, RadialBar, ResponsiveContainer, PolarAngleAxis } from "recharts";
import { Download, Copy, Check, Sparkles, ArrowLeft } from "lucide-react";
import html2canvas from "html2canvas";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

const CAT_COLOR = {
  savings: "#1A3626",
  behaviour: "#C86B53",
  investments: "#4A4D4A",
  insurance: "#A1A39D",
};

function SocialIcon({ kind }) {
  const common = "h-5 w-5";
  switch (kind) {
    case "whatsapp":
      return (
        <svg className={common} viewBox="0 0 24 24" fill="currentColor"><path d="M.057 24l1.687-6.163a11.867 11.867 0 01-1.587-5.946C.16 5.335 5.495 0 12.05 0a11.817 11.817 0 018.413 3.488 11.824 11.824 0 013.48 8.414c-.003 6.557-5.338 11.892-11.893 11.892a11.9 11.9 0 01-5.688-1.448L.057 24zM6.597 20.13c1.676.995 3.276 1.591 5.392 1.592 5.448 0 9.886-4.434 9.889-9.885.002-5.462-4.415-9.89-9.881-9.892-5.452 0-9.887 4.434-9.889 9.884a9.86 9.86 0 001.51 5.26l-.999 3.648 3.978-.607zM17.367 14.382c-.074-.124-.272-.198-.57-.347-.297-.149-1.758-.868-2.031-.967-.272-.099-.47-.149-.669.149-.198.297-.768.967-.941 1.165-.173.198-.347.223-.644.074-.297-.149-1.255-.462-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.297-.347.446-.521.149-.173.198-.297.297-.495.099-.198.05-.372-.025-.521-.074-.149-.669-1.611-.916-2.207-.242-.579-.487-.501-.669-.51l-.57-.01c-.198 0-.521.074-.793.372s-1.041 1.016-1.041 2.479 1.066 2.876 1.215 3.074c.149.198 2.097 3.2 5.078 4.487.71.306 1.263.489 1.695.626.712.226 1.36.194 1.872.118.571-.085 1.758-.719 2.006-1.413.247-.694.247-1.289.173-1.413z"/></svg>
      );
    case "twitter":
      return (
        <svg className={common} viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>
      );
    case "linkedin":
      return (
        <svg className={common} viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.063 2.063 0 112.063 2.065zm1.778 13.019H3.555V9h3.56v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>
      );
    case "facebook":
      return (
        <svg className={common} viewBox="0 0 24 24" fill="currentColor"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>
      );
    default:
      return null;
  }
}

export default function Results() {
  const { resultId } = useParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState(false);
  const cardRef = useRef(null);

  useEffect(() => {
    api.get(`/results/${resultId}`)
      .then((r) => setData(r.data))
      .catch((e) => setErr(formatApiErrorDetail(e.response?.data?.detail) || "Result not found"));
  }, [resultId]);

  const shareUrl = typeof window !== "undefined" ? window.location.href : "";
  const shareText = data
    ? `I scored ${data.result.overall_percent}/100 on the FynFit Financial Fitness test — "${data.result.verdict}". Take yours:`
    : "Take the FynFit Financial Fitness test:";

  const shareLinks = {
    whatsapp: `https://wa.me/?text=${encodeURIComponent(`${shareText} ${shareUrl}`)}`,
    twitter: `https://twitter.com/intent/tweet?text=${encodeURIComponent(shareText)}&url=${encodeURIComponent(shareUrl)}`,
    linkedin: `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(shareUrl)}`,
    facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(shareUrl)}`,
  };

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(shareUrl);
      setCopied(true);
      toast.success("Link copied!");
      setTimeout(() => setCopied(false), 1800);
    } catch {
      toast.error("Could not copy");
    }
  }

  async function downloadCard() {
    if (!cardRef.current) return;
    try {
      const canvas = await html2canvas(cardRef.current, { backgroundColor: "#F9F8F6", scale: 2 });
      const link = document.createElement("a");
      link.download = `fynfit-score-${data?.result.overall_percent || "card"}.png`;
      link.href = canvas.toDataURL("image/png");
      link.click();
      toast.success("Scorecard downloaded — share to Instagram!");
    } catch (e) {
      toast.error("Could not generate image");
    }
  }

  if (err) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="results-error">
        <Header />
        <div className="max-w-md mx-auto px-6 py-32 text-center">
          <div className="font-display text-3xl font-bold text-[#1A3626]">{err}</div>
          <Link to="/quiz" className="mt-8 inline-flex items-center gap-2 text-[#C86B53] hover:underline">
            <ArrowLeft className="h-4 w-4" /> Take the quiz
          </Link>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="results-loading">
        <Header />
        <div className="max-w-md mx-auto px-6 py-32 text-center text-[#A1A39D]">Loading your results…</div>
      </div>
    );
  }

  const { result, name } = data;

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="results-page">
      <Header />

      <section className="px-6 md:px-12 py-12 md:py-20">
        <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-10">
          {/* SCORE CARD (also screenshot target) */}
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6 }}
            className="lg:col-span-5"
          >
            <div ref={cardRef} className="score-card relative rounded-3xl bg-[#1A3626] text-[#F9F8F6] p-8 md:p-10 overflow-hidden" data-testid="score-card">
              <div className="absolute -top-20 -right-20 w-72 h-72 rounded-full opacity-30 blur-3xl"
                   style={{ background: "radial-gradient(circle, #C86B53 0%, transparent 60%)" }} />
              <div className="relative">
                <div className="flex items-center gap-2">
                  <span className="inline-block h-7 w-7 rounded-full bg-[#F9F8F6]" />
                  <span className="font-display text-xl font-bold">FynFit<span className="text-[#C86B53]">.</span></span>
                </div>
                <div className="mt-8 text-xs uppercase tracking-[0.2em] font-bold text-[#EFECE5]/70">
                  {name}’s financial fitness score
                </div>
                <div className="flex items-end gap-2 mt-3">
                  <div className="font-display text-8xl font-black leading-none" data-testid="overall-score">
                    {result.overall_percent}
                  </div>
                  <div className="text-2xl text-[#EFECE5]/60 pb-3">/100</div>
                </div>
                <div className="mt-3 inline-flex items-center gap-2 rounded-full bg-[#C86B53] px-4 py-1.5">
                  <Sparkles className="h-3.5 w-3.5" />
                  <span className="text-xs uppercase tracking-[0.15em] font-bold">{result.verdict}</span>
                </div>
                <p className="mt-6 text-[#EFECE5]/85 leading-relaxed">{result.verdict_message}</p>

                <div className="mt-8 grid grid-cols-2 gap-3">
                  {result.categories.map((c) => (
                    <div key={c.id} className="rounded-xl bg-[#F9F8F6]/10 px-4 py-3 backdrop-blur" data-testid={`mini-cat-${c.id}`}>
                      <div className="text-[10px] uppercase tracking-[0.15em] font-bold text-[#EFECE5]/70">{c.label}</div>
                      <div className="font-display text-2xl font-black mt-1">{c.percent}<span className="text-sm text-[#EFECE5]/60">/100</span></div>
                    </div>
                  ))}
                </div>
                <div className="mt-8 text-xs text-[#EFECE5]/50 font-mono-fynfit">fynfit.app</div>
              </div>
            </div>

            <div className="mt-6 flex flex-wrap gap-3">
              <button
                onClick={downloadCard}
                data-testid="download-card-button"
                className="inline-flex items-center gap-2 rounded-full bg-[#1A3626] text-white px-5 py-3 text-sm font-medium hover:bg-[#1A3626]/90 transition-colors"
              >
                <Download className="h-4 w-4" /> Download card
              </button>
              <button
                onClick={copyLink}
                data-testid="copy-link-button"
                className="inline-flex items-center gap-2 rounded-full border border-[#1A3626] text-[#1A3626] bg-transparent px-5 py-3 text-sm font-medium hover:bg-[#EFECE5] transition-colors"
              >
                {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                {copied ? "Copied" : "Copy link"}
              </button>
            </div>

            <div className="mt-6">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-3">Share with friends</div>
              <div className="flex flex-wrap gap-2">
                {Object.entries(shareLinks).map(([k, href]) => (
                  <a
                    key={k}
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    data-testid={`share-${k}`}
                    className="inline-flex items-center gap-2 rounded-full bg-[#EFECE5] hover:bg-[#C86B53] hover:text-white text-[#1A3626] px-4 py-2.5 text-sm font-medium transition-colors capitalize"
                  >
                    <SocialIcon kind={k} /> {k}
                  </a>
                ))}
              </div>
              <div className="text-xs text-[#A1A39D] mt-3">
                For Instagram, download the card and share to your Story.
              </div>
            </div>
          </motion.div>

          {/* DETAIL */}
          <div className="lg:col-span-7">
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C86B53] mb-3">Your breakdown</div>
            <h1 className="font-display text-3xl md:text-5xl font-black text-[#1A3626] tracking-tight">
              Here’s where you stand, {name.split(" ")[0]}.
            </h1>

            <div className="mt-10 grid grid-cols-1 sm:grid-cols-2 gap-5">
              {result.categories.map((c, i) => (
                <motion.div
                  key={c.id}
                  initial={{ opacity: 0, y: 20 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.4, delay: i * 0.08 }}
                  className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6"
                  data-testid={`category-detail-${c.id}`}
                >
                  <div className="flex items-center justify-between">
                    <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">{c.label}</div>
                    <div className="text-xs font-mono-fynfit text-[#C86B53] uppercase">{c.tier}</div>
                  </div>
                  <div className="mt-4 h-32">
                    <ResponsiveContainer width="100%" height="100%">
                      <RadialBarChart
                        innerRadius="70%"
                        outerRadius="100%"
                        data={[{ name: c.label, value: c.percent, fill: CAT_COLOR[c.id] }]}
                        startAngle={90}
                        endAngle={-270}
                      >
                        <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
                        <RadialBar background={{ fill: "#D8D6D0" }} dataKey="value" cornerRadius={20} />
                      </RadialBarChart>
                    </ResponsiveContainer>
                    <div className="-mt-[88px] text-center pointer-events-none">
                      <div className="font-display text-3xl font-black text-[#1A3626]">{c.percent}</div>
                      <div className="text-[10px] uppercase tracking-[0.15em] text-[#A1A39D]">/ 100</div>
                    </div>
                  </div>
                  <p className="mt-5 text-sm text-[#4A4D4A] leading-relaxed">{c.tip}</p>
                </motion.div>
              ))}
            </div>

            <div className="mt-10 rounded-2xl bg-[#1A3626] text-[#F9F8F6] p-8" data-testid="next-steps">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C86B53]">Next step</div>
              <h3 className="font-display text-2xl md:text-3xl font-bold mt-2">
                Want a personalised action plan?
              </h3>
              <p className="mt-3 text-[#EFECE5]/85">
                We’ve emailed your scorecard. Reply to that email and our money coach will reach out with a free 15-minute session.
              </p>
            </div>

            <div className="mt-8 flex flex-wrap gap-4">
              <Link
                to="/quiz"
                className="inline-flex items-center gap-2 text-sm text-[#4A4D4A] hover:text-[#1A3626]"
                data-testid="retake-link"
              >
                <ArrowLeft className="h-4 w-4" /> Retake the test
              </Link>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
