import { useEffect, useMemo, useRef, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import {
  RadialBarChart, RadialBar, ResponsiveContainer, PolarAngleAxis,
  Radar, RadarChart, PolarGrid, PolarAngleAxis as RadarAxis, PolarRadiusAxis,
} from "recharts";
import {
  Download, Copy, Check, Sparkles, ArrowLeft, Trophy, Users, Share2,
  FileText, Image as ImageIcon, Target, TrendingUp, Award, Crown, Heart, Clock as ClockIcon, Layers,
  ShieldCheck, Microscope, ChevronDown, ArrowUpRight, ArrowDownRight, MoveRight, Compass, Calendar,
  Gem, Zap, AlertTriangle, GitBranch, AlertOctagon, UserCircle2,
} from "lucide-react";
import html2canvas from "html2canvas";
import jsPDF from "jspdf";
import { api, formatApiErrorDetail, logEvent } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

const CAT_COLOR = {
  habits: "#0F1E47",
  preparedness: "#C6A052",
  investing: "#606D71",
  mindset: "#A1A39D",
};

function SocialIcon({ kind }) {
  const cls = "h-5 w-5";
  switch (kind) {
    case "whatsapp":
      return (
        <svg className={cls} viewBox="0 0 24 24" fill="currentColor"><path d="M.057 24l1.687-6.163a11.867 11.867 0 01-1.587-5.946C.16 5.335 5.495 0 12.05 0a11.817 11.817 0 018.413 3.488 11.824 11.824 0 013.48 8.414c-.003 6.557-5.338 11.892-11.893 11.892a11.9 11.9 0 01-5.688-1.448L.057 24zM6.597 20.13c1.676.995 3.276 1.591 5.392 1.592 5.448 0 9.886-4.434 9.889-9.885.002-5.462-4.415-9.89-9.881-9.892-5.452 0-9.887 4.434-9.889 9.884a9.86 9.86 0 001.51 5.26l-.999 3.648 3.978-.607zM17.367 14.382c-.074-.124-.272-.198-.57-.347-.297-.149-1.758-.868-2.031-.967-.272-.099-.47-.149-.669.149-.198.297-.768.967-.941 1.165-.173.198-.347.223-.644.074-.297-.149-1.255-.462-2.39-1.475-.883-.788-1.48-1.761-1.653-2.059-.173-.297-.018-.458.13-.606.134-.133.297-.347.446-.521.149-.173.198-.297.297-.495.099-.198.05-.372-.025-.521-.074-.149-.669-1.611-.916-2.207-.242-.579-.487-.501-.669-.51l-.57-.01c-.198 0-.521.074-.793.372s-1.041 1.016-1.041 2.479 1.066 2.876 1.215 3.074c.149.198 2.097 3.2 5.078 4.487.71.306 1.263.489 1.695.626.712.226 1.36.194 1.872.118.571-.085 1.758-.719 2.006-1.413.247-.694.247-1.289.173-1.413z"/></svg>
      );
    case "twitter":
      return (<svg className={cls} viewBox="0 0 24 24" fill="currentColor"><path d="M18.244 2.25h3.308l-7.227 8.26 8.502 11.24H16.17l-5.214-6.817L4.99 21.75H1.68l7.73-8.835L1.254 2.25H8.08l4.713 6.231zm-1.161 17.52h1.833L7.084 4.126H5.117z"/></svg>);
    case "linkedin":
      return (<svg className={cls} viewBox="0 0 24 24" fill="currentColor"><path d="M20.447 20.452h-3.554v-5.569c0-1.328-.027-3.037-1.852-3.037-1.853 0-2.136 1.445-2.136 2.939v5.667H9.351V9h3.414v1.561h.046c.477-.9 1.637-1.85 3.37-1.85 3.601 0 4.267 2.37 4.267 5.455v6.286zM5.337 7.433a2.062 2.062 0 01-2.063-2.065 2.063 2.063 0 112.063 2.065zm1.778 13.019H3.555V9h3.56v11.452zM22.225 0H1.771C.792 0 0 .774 0 1.729v20.542C0 23.227.792 24 1.771 24h20.451C23.2 24 24 23.227 24 22.271V1.729C24 .774 23.2 0 22.222 0h.003z"/></svg>);
    case "facebook":
      return (<svg className={cls} viewBox="0 0 24 24" fill="currentColor"><path d="M24 12.073c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.99 4.388 10.954 10.125 11.854v-8.385H7.078v-3.47h3.047V9.43c0-3.007 1.792-4.669 4.533-4.669 1.312 0 2.686.235 2.686.235v2.953H15.83c-1.491 0-1.956.925-1.956 1.874v2.25h3.328l-.532 3.47h-2.796v8.385C19.612 23.027 24 18.062 24 12.073z"/></svg>);
    case "instagram":
      return (<svg className={cls} viewBox="0 0 24 24" fill="currentColor"><path d="M12 2.163c3.204 0 3.584.012 4.85.07 3.252.148 4.771 1.691 4.919 4.919.058 1.265.069 1.645.069 4.849 0 3.205-.012 3.584-.069 4.849-.149 3.225-1.664 4.771-4.919 4.919-1.266.058-1.644.07-4.85.07-3.204 0-3.584-.012-4.849-.07-3.26-.149-4.771-1.699-4.919-4.92-.058-1.265-.07-1.644-.07-4.849 0-3.204.013-3.583.07-4.849.149-3.227 1.664-4.771 4.919-4.919 1.266-.057 1.645-.069 4.849-.069zM12 0C8.741 0 8.333.014 7.053.072 2.695.272.273 2.69.073 7.052.014 8.333 0 8.741 0 12c0 3.259.014 3.668.072 4.948.2 4.358 2.618 6.78 6.98 6.98C8.333 23.986 8.741 24 12 24c3.259 0 3.668-.014 4.948-.072 4.354-.2 6.782-2.618 6.979-6.98.059-1.28.073-1.689.073-4.948 0-3.259-.014-3.667-.072-4.947-.196-4.354-2.617-6.78-6.979-6.98C15.668.014 15.259 0 12 0zm0 5.838a6.162 6.162 0 100 12.324 6.162 6.162 0 000-12.324zM12 16a4 4 0 110-8 4 4 0 010 8zm6.406-11.845a1.44 1.44 0 100 2.881 1.44 1.44 0 000-2.881z"/></svg>);
    default:
      return null;
  }
}

const TIER_BADGE = {
  high: { label: "STRONG", cls: "bg-[#0F1E47] text-white" },
  mid: { label: "MEDIUM", cls: "bg-[#C6A052] text-[#0F1E47]" },
  low: { label: "FOCUS", cls: "bg-[#606D71] text-white" },
};

export default function Results() {
  const { resultId } = useParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState(false);
  const [copiedRef, setCopiedRef] = useState(false);
  const [revealed, setRevealed] = useState(() => {
    if (typeof window === "undefined") return true;
    return sessionStorage.getItem(`ffq_revealed_${resultId}`) === "1";
  });
  const cardRef = useRef(null);
  const storyRef = useRef(null);
  const wrap1Ref = useRef(null);
  const wrap2Ref = useRef(null);
  const wrap3Ref = useRef(null);
  const wrap4Ref = useRef(null);
  const [wrappedBusy, setWrappedBusy] = useState(false);
  const [twin, setTwin] = useState(null);

  useEffect(() => {
    api.get(`/results/${resultId}`)
      .then((r) => setData(r.data))
      .catch((e) => setErr(formatApiErrorDetail(e.response?.data?.detail) || "Result not found"));
  }, [resultId]);

  // Lazy-load the Archetype Twin after main result is available
  useEffect(() => {
    if (!data?.result?.archetype?.id) return;
    let alive = true;
    api.get(`/results/${resultId}/twin`)
      .then((r) => { if (alive) setTwin(r.data?.twin || null); })
      .catch(() => {});
    return () => { alive = false; };
  }, [data, resultId]);

  const shareUrl = typeof window !== "undefined" ? window.location.href : "";
  const referralUrl = useMemo(() => {
    if (!data?.referral_code || typeof window === "undefined") return "";
    return `${window.location.origin}/quiz?ref=${data.referral_code}`;
  }, [data]);

  const shareText = data
    ? `My Financial Fitness Dossier is in: ${data.result.overall_percent}/100 — "${data.result.verdict}". Archetype: ${data.result.archetype.label}. I'm in the top ${data.rank_top_pct}%. Run your own 4-minute audit:`
    : "Take The Financial Fitness Quotient:";

  // Premium, "intelligence dossier" framing — WhatsApp/messaging gets a fuller paragraph
  const dossierText = data
    ? `🗂  My Financial Fitness Dossier just dropped.

Score: *${data.result.overall_percent}/100* — _${data.result.verdict}_
Money archetype: *${data.result.archetype.label}*
Percentile: *Top ${data.rank_top_pct}%* of all who've taken it

This isn't a quiz. It's a 32-signal audit of how my money actually behaves.

Think you can beat it? Run yours (4 mins, no fluff):`
    : "Run your Financial Fitness audit:";

  const shareLinks = useMemo(() => {
    if (!data) return {};
    const url = referralUrl || shareUrl;
    return {
      whatsapp: `https://wa.me/?text=${encodeURIComponent(`${dossierText}\n\n${url}`)}`,
      twitter: `https://twitter.com/intent/tweet?text=${encodeURIComponent(shareText)}&url=${encodeURIComponent(url)}`,
      linkedin: `https://www.linkedin.com/sharing/share-offsite/?url=${encodeURIComponent(url)}`,
      facebook: `https://www.facebook.com/sharer/sharer.php?u=${encodeURIComponent(url)}`,
      instagram: null, // Instagram doesn't support direct URL share — handled via story-image download
    };
  }, [data, shareText, dossierText, referralUrl, shareUrl]);

  async function copyLink(setFn = setCopied) {
    try {
      await navigator.clipboard.writeText(referralUrl || shareUrl);
      setFn(true);
      toast.success("Link copied!");
      logEvent("referral_copied", { resultId, payload: { code: data?.referral_code } });
      setTimeout(() => setFn(false), 1800);
    } catch {
      toast.error("Could not copy");
    }
  }

  async function downloadCard() {
    if (!cardRef.current) return;
    try {
      const canvas = await html2canvas(cardRef.current, { backgroundColor: "#0F1E47", scale: 2, useCORS: true });
      const link = document.createElement("a");
      link.download = `fynfit-score-${data?.result.overall_percent || "card"}.png`;
      link.href = canvas.toDataURL("image/png");
      link.click();
      toast.success("Score card downloaded");
      logEvent("card_downloaded", { resultId });
    } catch {
      toast.error("Could not generate image");
    }
  }

  async function downloadStory() {
    if (!storyRef.current) return;
    try {
      storyRef.current.style.display = "block";
      await new Promise((r) => setTimeout(r, 80));
      const canvas = await html2canvas(storyRef.current, { backgroundColor: "#0F1E47", scale: 2, useCORS: true });
      storyRef.current.style.display = "none";
      const link = document.createElement("a");
      link.download = `fynfit-story-${data?.result.overall_percent || "card"}.png`;
      link.href = canvas.toDataURL("image/png");
      link.click();
      toast.success("Story image downloaded — post it to Instagram!");
      logEvent("story_downloaded", { resultId });
    } catch {
      toast.error("Could not generate story image");
    }
  }

  async function captureNode(node, bg) {
    node.style.display = "block";
    await new Promise((r) => setTimeout(r, 80));
    const canvas = await html2canvas(node, { backgroundColor: bg, scale: 2, useCORS: true });
    node.style.display = "none";
    return canvas;
  }

  async function downloadWrapped() {
    if (wrappedBusy) return;
    if (!wrap1Ref.current || !wrap2Ref.current || !wrap3Ref.current || !wrap4Ref.current) return;
    setWrappedBusy(true);
    try {
      toast.message("Generating your Wrapped — 4 slides incoming…");
      const slides = [
        { ref: wrap1Ref, bg: "#0F1E47", name: `1-score` },
        { ref: wrap2Ref, bg: "#C6A052", name: `2-personality` },
        { ref: wrap3Ref, bg: "#0F1E47", name: `3-actions` },
        { ref: wrap4Ref, bg: "#0F1E47", name: `4-insights` },
      ];
      for (const s of slides) {
        const canvas = await captureNode(s.ref.current, s.bg);
        const link = document.createElement("a");
        link.download = `fynfit-wrapped-${s.name}.png`;
        link.href = canvas.toDataURL("image/png");
        link.click();
        // small gap so browsers actually trigger sequential downloads
        await new Promise((r) => setTimeout(r, 350));
      }
      toast.success("Wrapped downloaded — 4 slides ready to post");
      logEvent("wrapped_downloaded", { resultId, payload: { slides: 4 } });
    } catch (e) {
      toast.error("Could not generate Wrapped slides");
    } finally {
      setWrappedBusy(false);
    }
  }

  // Single-page Advisor Brief — designed to be handed/sent to a wealth manager
  async function downloadAdvisorBrief() {
    if (!data) return;
    try {
      const pdf = new jsPDF({ unit: "pt", format: "a4" });
      const pageW = pdf.internal.pageSize.getWidth();
      const margin = 40;

      // Header band
      pdf.setFillColor(15, 30, 71);
      pdf.rect(0, 0, pageW, 110, "F");
      pdf.setTextColor(255, 255, 255);
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(20);
      pdf.text("Advisor Brief", margin, 55);
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(10);
      pdf.text("The Financial Fitness Quotient · 1-page summary for your advisor", margin, 75);
      pdf.setTextColor(198, 160, 82);
      pdf.text(new Date().toLocaleDateString(), pageW - margin, 75, { align: "right" });

      let y = 140;
      pdf.setTextColor(15, 30, 71);

      // Client block
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(11);
      pdf.text("CLIENT", margin, y);
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(13);
      pdf.text(`${data.name}  ·  age ${data.age_bracket || "—"}`, margin + 80, y);
      y += 22;

      // Headline metrics row
      pdf.setFillColor(239, 236, 229);
      pdf.rect(margin, y, pageW - margin * 2, 70, "F");
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(28);
      pdf.text(`${data.result.overall_percent}`, margin + 16, y + 42);
      pdf.setFontSize(11);
      pdf.setFont("helvetica", "normal");
      pdf.text("/100 score", margin + 70, y + 42);
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(12);
      pdf.text(data.result.archetype.label, margin + 160, y + 30);
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(9);
      pdf.text("Archetype", margin + 160, y + 44);
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(12);
      const fl = data.result.financial_level;
      pdf.text(fl ? `${fl.label} (L${fl.index}/${fl.of})` : "—", margin + 300, y + 30);
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(9);
      pdf.text("Financial level", margin + 300, y + 44);
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(12);
      pdf.text(`Top ${data.rank_top_pct}%`, margin + 440, y + 30);
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(9);
      pdf.text("Percentile", margin + 440, y + 44);
      y += 90;

      // Pillars row
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(11);
      pdf.text("PILLAR SCORES", margin, y);
      y += 16;
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(10);
      (data.result.categories || []).forEach((c) => {
        pdf.text(`${c.label}: ${c.percent}/100`, margin, y);
        y += 14;
      });
      y += 8;

      // Top 3 areas advisor should focus on
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(11);
      pdf.text("WHERE I'D LIKE HELP — TOP 3 GAPS", margin, y);
      y += 16;
      (data.result.top_improvements || []).slice(0, 3).forEach((t, i) => {
        pdf.setFont("helvetica", "bold");
        pdf.setFontSize(10);
        pdf.text(`${i + 1}. ${t.section_label}`, margin, y);
        y += 12;
        pdf.setFont("helvetica", "normal");
        pdf.setFontSize(9);
        const lines = pdf.splitTextToSize(t.action, pageW - margin * 2 - 16);
        pdf.text(lines, margin + 16, y);
        y += lines.length * 10 + 6;
      });

      // Cost of standing still
      if (data.result.cost_of_status_quo) {
        pdf.setFont("helvetica", "bold");
        pdf.setFontSize(11);
        pdf.text("COST OF NOT ACTING", margin, y);
        y += 14;
        pdf.setFont("helvetica", "normal");
        pdf.setFontSize(10);
        pdf.text(`Directional estimate: ₹${data.result.cost_of_status_quo.wealth_foregone_lakhs}L of compounded wealth over ${data.result.cost_of_status_quo.years_horizon} years.`, margin, y);
        y += 16;
      }

      // Hidden blocker + Superpower
      if (data.result.wealth_superpower || data.result.wealth_blocker) {
        pdf.setFont("helvetica", "bold");
        pdf.setFontSize(11);
        pdf.text("STRENGTH & GAP", margin, y);
        y += 14;
        pdf.setFont("helvetica", "normal");
        pdf.setFontSize(10);
        if (data.result.wealth_superpower) {
          pdf.text(`Strength: ${data.result.wealth_superpower.label}`, margin, y);
          y += 14;
        }
        if (data.result.wealth_blocker) {
          pdf.text(`Hidden gap: ${data.result.wealth_blocker.label}`, margin, y);
          y += 14;
        }
      }

      // Footer
      pdf.setFontSize(8);
      pdf.setTextColor(160, 163, 157);
      pdf.text(`fynfit.app · ref ${data.referral_code || ""}`, margin, 800);
      pdf.text("Directional summary. Not financial advice. Source: 32-question Financial Fitness Quotient assessment.", margin, 815);

      pdf.save(`fynfit-advisor-brief-${data.name.replace(/\s+/g, "-")}.pdf`);
      toast.success("Advisor Brief downloaded");
      logEvent("advisor_brief_downloaded", { resultId });
    } catch (e) {
      toast.error("Could not generate Advisor Brief");
    }
  }

  async function downloadPDF() {
    if (!data) return;
    try {
      const pdf = new jsPDF({ unit: "pt", format: "a4" });
      const pageW = pdf.internal.pageSize.getWidth();
      const margin = 40;
      let y = 60;

      // Cover
      pdf.setFillColor(26, 54, 38);
      pdf.rect(0, 0, pageW, 180, "F");
      pdf.setTextColor(255, 255, 255);
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(28);
      pdf.text("FFQ", margin, 80);
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(12);
      pdf.text("Financial Fitness Report", margin, 105);
      pdf.setFontSize(10);
      pdf.text(new Date().toLocaleDateString(), margin, 130);

      y = 220;
      pdf.setTextColor(26, 54, 38);
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(20);
      pdf.text(`${data.name}'s Score`, margin, y);
      y += 30;
      pdf.setFontSize(64);
      pdf.text(`${data.result.overall_percent}`, margin, y + 30);
      pdf.setFontSize(14);
      pdf.setFont("helvetica", "normal");
      pdf.setTextColor(74, 77, 74);
      pdf.text(`/ 100   •   ${data.result.verdict}   •   Top ${data.rank_top_pct}%`, margin + 110, y + 30);

      y += 60;
      pdf.setFontSize(11);
      pdf.text(splitText(data.result.verdict_message, 90), margin, y);
      y += 50;

      // Archetype + Risk
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(14);
      pdf.text(`Archetype: ${data.result.archetype.label}`, margin, y);
      y += 16;
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(10);
      pdf.text(splitText(data.result.archetype.description, 100), margin, y);
      y += 50;

      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(14);
      pdf.text(`Risk Profile: ${data.result.risk_profile.label}`, margin, y);
      y += 16;
      pdf.setFont("helvetica", "normal");
      pdf.setFontSize(10);
      pdf.text(splitText(data.result.risk_profile.description, 100), margin, y);
      y += 40;

      // Category breakdown
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(14);
      pdf.text("Category Breakdown", margin, y);
      y += 20;
      data.result.categories.forEach((c) => {
        pdf.setFont("helvetica", "bold");
        pdf.setFontSize(12);
        pdf.text(`${c.label}: ${c.percent}/100`, margin, y);
        y += 14;
        pdf.setFont("helvetica", "normal");
        pdf.setFontSize(9);
        const lines = pdf.splitTextToSize(c.tip, pageW - margin * 2);
        pdf.text(lines, margin, y);
        y += lines.length * 11 + 10;
      });

      // Top 3
      if (y > 700) { pdf.addPage(); y = 60; }
      pdf.setFont("helvetica", "bold");
      pdf.setFontSize(14);
      pdf.text("Your Top 3 Improvements", margin, y);
      y += 20;
      data.result.top_improvements.forEach((t, i) => {
        if (y > 770) { pdf.addPage(); y = 60; }
        pdf.setFont("helvetica", "bold");
        pdf.setFontSize(11);
        pdf.text(`${i + 1}. ${t.section_label} — ${t.current}/${t.max}`, margin, y);
        y += 14;
        pdf.setFont("helvetica", "normal");
        pdf.setFontSize(9);
        const qLines = pdf.splitTextToSize(`Q: ${t.question}`, pageW - margin * 2);
        pdf.text(qLines, margin, y);
        y += qLines.length * 11 + 4;
        const aLines = pdf.splitTextToSize(`Action: ${t.action}`, pageW - margin * 2);
        pdf.setTextColor(200, 107, 83);
        pdf.text(aLines, margin, y);
        pdf.setTextColor(74, 77, 74);
        y += aLines.length * 11 + 14;
      });

      // Footer
      pdf.setFontSize(8);
      pdf.setTextColor(161, 163, 157);
      pdf.text("Generated by The Financial Fitness Quotient · A Sharath Mascarenhas initiative • Share your score and challenge friends", margin, pdf.internal.pageSize.getHeight() - 30);

      pdf.save(`fynfit-report-${data.name.replace(/\s+/g, "-")}.pdf`);
      toast.success("PDF report downloaded");
      logEvent("pdf_downloaded", { resultId });
    } catch (e) {
      toast.error("Could not generate PDF");
    }
  }

  function splitText(s, n) {
    if (!s) return "";
    return s;
  }

  if (err) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="results-error">
        <Header />
        <div className="max-w-md mx-auto px-6 py-32 text-center">
          <div className="font-display text-3xl font-bold text-[#0F1E47]">{err}</div>
          <Link to="/quiz" className="mt-8 inline-flex items-center gap-2 text-[#0F1E47] hover:underline">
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
  const radarData = result.categories.map((c) => ({ subject: c.label.split(" ")[0], A: c.percent, fullMark: 100 }));

  if (!revealed) {
    return (
      <RevealSequence
        name={name}
        score={result.overall_percent}
        verdict={result.verdict}
        archetype={result.archetype?.label}
        patternsCount={(result.top_improvements || []).length || 3}
        onDone={() => {
          if (typeof window !== "undefined") sessionStorage.setItem(`ffq_revealed_${resultId}`, "1");
          logEvent("reveal_completed", { resultId, payload: { score: result.overall_percent } });
          setRevealed(true);
        }}
      />
    );
  }

  // Subtle personality-driven background tint per archetype (calm, never loud)
  const archetypeId = data?.result?.archetype?.id || "default";
  const archetypeTint = {
    visionary:      "linear-gradient(180deg, rgba(198,160,82,0.05) 0%, transparent 280px), #F9F8F6",
    steady_builder: "linear-gradient(180deg, rgba(96,109,113,0.05) 0%, transparent 280px), #F9F8F6",
    cautious_saver: "linear-gradient(180deg, rgba(15,30,71,0.04) 0%, transparent 280px), #F9F8F6",
    bold_investor:  "linear-gradient(180deg, rgba(198,160,82,0.08) 0%, transparent 280px), #F9F8F6",
    aspirant:       "linear-gradient(180deg, rgba(198,160,82,0.05) 0%, transparent 280px), #F9F8F6",
    drifter:        "linear-gradient(180deg, rgba(96,109,113,0.06) 0%, transparent 280px), #F9F8F6",
  }[archetypeId] || "#F9F8F6";

  return (
    <div
      className="min-h-screen"
      data-testid="results-page"
      data-archetype={archetypeId}
      style={{ background: archetypeTint }}
    >
      <Header />

      <section className="px-6 md:px-12 py-12 md:py-20">
        <div className="max-w-6xl mx-auto grid grid-cols-1 lg:grid-cols-12 gap-10">
          {/* SCORE CARD (square — share to FB, X, LinkedIn) */}
          <motion.div
            initial={{ opacity: 0, scale: 0.96 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ duration: 0.6 }}
            className="lg:col-span-5"
          >
            <div ref={cardRef} className="score-card relative rounded-3xl bg-[#0F1E47] text-[#F9F8F6] p-8 md:p-10 overflow-hidden" data-testid="score-card">
              <div className="absolute -top-20 -right-20 w-72 h-72 rounded-full opacity-30 blur-3xl"
                   style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} />
              <div className="relative">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="inline-block h-7 w-7 rounded-full bg-[#F9F8F6]" />
                    <span className="font-display text-xl font-bold">The FFQ<span className="text-[#0F1E47]">.</span></span>
                  </div>
                  <div className="flex flex-col items-end gap-1.5">
                    <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#EFECE5]/80 bg-[#C6A052] px-3 py-1 rounded-full inline-flex items-center gap-1.5">
                      <Trophy className="h-3 w-3" /> Top {data.rank_top_pct}%
                    </div>
                    {data.rarity && (
                      <div
                        className="text-[10px] uppercase tracking-[0.18em] font-bold text-[#F9F8F6] bg-[#0F1E47]/60 border border-[#C6A052]/40 px-3 py-1 rounded-full inline-flex items-center gap-1.5 backdrop-blur"
                        data-testid="rarity-badge"
                        data-rarity-kind={data.rarity.kind}
                        title={data.rarity.disclaimer || data.rarity.sublabel}
                      >
                        <Gem className="h-3 w-3" /> {data.rarity.label}
                      </div>
                    )}
                  </div>
                </div>
                <div className="mt-8 text-xs uppercase tracking-[0.2em] font-bold text-[#EFECE5]/70">
                  {name}'s financial fitness score
                </div>
                <div className="flex items-end gap-2 mt-3">
                  <div className="font-display text-8xl font-black leading-none" data-testid="overall-score">
                    {result.overall_percent}
                  </div>
                  <div className="text-2xl text-[#EFECE5]/60 pb-3">/100</div>
                </div>
                <div className="mt-4 flex flex-wrap gap-2">
                  <span className="inline-flex items-center gap-2 rounded-full bg-[#C6A052] px-4 py-1.5">
                    <Sparkles className="h-3.5 w-3.5" />
                    <span className="text-xs uppercase tracking-[0.15em] font-bold">{result.verdict}</span>
                  </span>
                  <span className="inline-flex items-center gap-2 rounded-full bg-[#F9F8F6]/15 px-4 py-1.5 backdrop-blur">
                    <Award className="h-3.5 w-3.5" />
                    <span className="text-xs uppercase tracking-[0.15em] font-bold">{result.archetype.label}</span>
                  </span>
                  {result.confidence && (
                    <span
                      className="inline-flex items-center gap-2 rounded-full bg-[#F9F8F6]/15 px-4 py-1.5 backdrop-blur"
                      data-testid="confidence-pill"
                      title={result.confidence.message}
                    >
                      <ShieldCheck className="h-3.5 w-3.5" />
                      <span className="text-xs uppercase tracking-[0.15em] font-bold">
                        Confidence · {result.confidence.label}
                      </span>
                    </span>
                  )}
                </div>

                {/* Financial Level — retention identity */}
                {result.financial_level && (
                  <div className="mt-6 rounded-2xl bg-[#F9F8F6]/10 backdrop-blur border border-[#C6A052]/30 p-4" data-testid="financial-level-card">
                    <div className="flex items-baseline justify-between gap-3">
                      <div className="text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052]">
                        Level {result.financial_level.index} of {result.financial_level.of}
                      </div>
                      {result.financial_level.next_label && (
                        <div className="text-[10px] uppercase tracking-[0.18em] font-bold text-[#EFECE5]/65">
                          Next · {result.financial_level.next_label} @ {result.financial_level.next_threshold}
                        </div>
                      )}
                    </div>
                    <div className="font-display text-2xl md:text-3xl font-black mt-1.5">{result.financial_level.label}</div>
                    <div className="mt-3 h-1.5 bg-[#F9F8F6]/15 rounded-full overflow-hidden">
                      <motion.div
                        className="h-full bg-[#C6A052]"
                        initial={{ width: 0 }}
                        animate={{ width: `${result.financial_level.progress_to_next}%` }}
                        transition={{ duration: 1.1, ease: "easeOut" }}
                        data-testid="level-progress-bar"
                      />
                    </div>
                    <p className="mt-3 text-xs md:text-sm text-[#EFECE5]/80 leading-relaxed">{result.financial_level.blurb}</p>
                  </div>
                )}
                <p className="mt-6 text-[#EFECE5]/85 leading-relaxed text-sm">{result.verdict_message}</p>

                <div className="mt-8 grid grid-cols-2 gap-3">
                  {result.categories.map((c) => (
                    <div key={c.id} className="rounded-xl bg-[#F9F8F6]/10 px-4 py-3 backdrop-blur" data-testid={`mini-cat-${c.id}`}>
                      <div className="text-[10px] uppercase tracking-[0.15em] font-bold text-[#EFECE5]/70">{c.label}</div>
                      <div className="font-display text-2xl font-black mt-1">{c.percent}<span className="text-sm text-[#EFECE5]/60">/100</span></div>
                    </div>
                  ))}
                </div>
                <div className="mt-8 text-xs text-[#EFECE5]/50 font-mono-fynfit">fynfit.app · Beat my score</div>
              </div>
            </div>

            {/* Download buttons */}
            <div className="mt-6 grid grid-cols-2 sm:grid-cols-4 gap-3">
              <button
                onClick={downloadWrapped}
                disabled={wrappedBusy}
                data-testid="download-wrapped-button"
                className="relative inline-flex items-center justify-center gap-2 rounded-full bg-gradient-to-r from-[#C6A052] to-[#E1C385] text-[#0F1E47] px-4 py-3 text-sm font-bold hover:brightness-105 transition-all disabled:opacity-60 shadow-lg shadow-[#C6A052]/20"
              >
                <Layers className="h-4 w-4" /> {wrappedBusy ? "Wrapping…" : "Wrapped"}
                <span className="absolute -top-1.5 -right-1.5 text-[9px] font-black uppercase tracking-widest bg-[#0F1E47] text-[#C6A052] px-1.5 py-0.5 rounded-full">4 slides</span>
              </button>
              <button
                onClick={downloadCard}
                data-testid="download-card-button"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-[#0F1E47] text-white px-4 py-3 text-sm font-medium hover:bg-[#0F1E47]/90 transition-colors"
              >
                <ImageIcon className="h-4 w-4" /> Card
              </button>
              <button
                onClick={downloadStory}
                data-testid="download-story-button"
                className="inline-flex items-center justify-center gap-2 rounded-full bg-[#EFECE5] text-[#0F1E47] border border-[#D8D6D0] px-4 py-3 text-sm font-medium hover:bg-[#C6A052]/15 transition-colors"
              >
                <ImageIcon className="h-4 w-4" /> Story
              </button>
              <button
                onClick={downloadPDF}
                data-testid="download-pdf-button"
                className="inline-flex items-center justify-center gap-2 rounded-full border-2 border-[#0F1E47] text-[#0F1E47] px-4 py-3 text-sm font-medium hover:bg-[#EFECE5] transition-colors"
              >
                <FileText className="h-4 w-4" /> PDF
              </button>
            </div>

            {/* Advisor Brief — single page, "hand to your advisor" */}
            <button
              onClick={downloadAdvisorBrief}
              data-testid="download-advisor-brief-button"
              className="mt-3 w-full inline-flex items-center justify-center gap-2 rounded-full bg-[#0F1E47] text-[#C6A052] px-4 py-3 text-sm font-bold tracking-wide hover:bg-[#0F1E47]/90 transition-colors"
            >
              <FileText className="h-4 w-4" /> Bring this to your advisor — 1-page brief
            </button>

            {/* Share buttons */}
            <div className="mt-6">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-3 flex items-center gap-2">
                <Share2 className="h-3.5 w-3.5" /> Challenge friends to beat your score
              </div>
              <div className="flex flex-wrap gap-2">
                {Object.entries(shareLinks).filter(([, href]) => href).map(([k, href]) => (
                  <a
                    key={k}
                    href={href}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={() => logEvent("share_clicked", { resultId, payload: { channel: k } })}
                    data-testid={`share-${k}`}
                    className="inline-flex items-center gap-2 rounded-full bg-[#EFECE5] hover:bg-[#C6A052] hover:text-white text-[#0F1E47] px-4 py-2.5 text-sm font-medium transition-colors capitalize"
                  >
                    <SocialIcon kind={k} /> {k}
                  </a>
                ))}
                <button
                  onClick={() => { logEvent("share_clicked", { resultId, payload: { channel: "instagram" } }); downloadStory(); }}
                  data-testid="share-instagram"
                  className="inline-flex items-center gap-2 rounded-full bg-[#EFECE5] hover:bg-[#C6A052] hover:text-white text-[#0F1E47] px-4 py-2.5 text-sm font-medium transition-colors capitalize"
                >
                  <SocialIcon kind="instagram" /> Instagram
                </button>
                <button
                  onClick={() => copyLink(setCopied)}
                  data-testid="copy-link-button"
                  className="inline-flex items-center gap-2 rounded-full border border-[#0F1E47] text-[#0F1E47] bg-transparent px-4 py-2.5 text-sm font-medium hover:bg-[#EFECE5] transition-colors"
                >
                  {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                  {copied ? "Copied" : "Copy link"}
                </button>
              </div>
              <div className="text-xs text-[#A1A39D] mt-3">
                Tap <b>Wrapped</b> for 4 ready-to-post story slides · referral link tracks who you've invited.
              </div>
            </div>

            {/* Referral block */}
            <div className="mt-6 rounded-2xl border-2 border-dashed border-[#C6A052] bg-[#C6A052]/5 p-5" data-testid="referral-block">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47]">Your referral link</div>
              <div className="mt-2 flex items-center gap-2 flex-wrap">
                <code className="flex-1 min-w-[200px] font-mono-fynfit text-sm text-[#0F1E47] bg-[#F9F8F6] px-3 py-2 rounded-lg border border-[#D8D6D0] break-all" data-testid="referral-link">
                  {referralUrl}
                </code>
                <button
                  onClick={() => copyLink(setCopiedRef)}
                  data-testid="copy-referral-button"
                  className="inline-flex items-center gap-1 rounded-full bg-[#0F1E47] text-white px-4 py-2 text-sm hover:bg-[#0F1E47]/90"
                >
                  {copiedRef ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
                </button>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-3">
                <div className="rounded-xl bg-[#F9F8F6] px-3 py-2 border border-[#D8D6D0]">
                  <div className="text-[10px] uppercase tracking-widest font-bold text-[#A1A39D]">Friends joined</div>
                  <div className="font-display text-2xl font-black text-[#0F1E47] mt-1" data-testid="friends-count">{data.friends_count}</div>
                </div>
                <Link
                  to="/leaderboard"
                  className="rounded-xl bg-[#0F1E47] text-white px-3 py-2 hover:bg-[#0F1E47]/90 flex flex-col justify-center"
                  data-testid="view-leaderboard-link"
                >
                  <div className="text-[10px] uppercase tracking-widest font-bold opacity-70">View</div>
                  <div className="font-display text-sm font-bold mt-0.5 flex items-center gap-1.5">
                    <Crown className="h-3.5 w-3.5" /> Leaderboard
                  </div>
                </Link>
              </div>
            </div>
          </motion.div>

          {/* DETAIL */}
          <div className="lg:col-span-7 space-y-10">
            <div>
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mb-3">Your breakdown</div>
              <h1 className="font-display text-3xl md:text-5xl font-black text-[#0F1E47] tracking-tight">
                Here's where you stand, {name.split(" ")[0]}.
              </h1>
              <p className="mt-3 text-[#606D71]">
                You scored <b>{result.overall_percent}/100</b> — that's better than{" "}
                <b>{data.percentile}%</b> of {data.total_leads} people who took the test.
              </p>
            </div>

            {/* Score delta — only when user has a prior assessment ≥7 days old */}
            {data.score_delta && (
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45 }}
                className={`rounded-2xl border p-5 flex items-center gap-4 ${
                  data.score_delta.direction === "up"
                    ? "bg-[#C6A052]/10 border-[#C6A052]"
                    : data.score_delta.direction === "down"
                    ? "bg-[#EFECE5] border-[#D8D6D0]"
                    : "bg-[#EFECE5] border-[#D8D6D0]"
                }`}
                data-testid="score-delta-card"
              >
                <div
                  className={`h-12 w-12 shrink-0 rounded-full flex items-center justify-center ${
                    data.score_delta.direction === "up" ? "bg-[#C6A052] text-[#0F1E47]" : "bg-[#0F1E47] text-white"
                  }`}
                >
                  {data.score_delta.direction === "up" ? (
                    <ArrowUpRight className="h-6 w-6" strokeWidth={2.2} />
                  ) : data.score_delta.direction === "down" ? (
                    <ArrowDownRight className="h-6 w-6" strokeWidth={2.2} />
                  ) : (
                    <MoveRight className="h-6 w-6" strokeWidth={2.2} />
                  )}
                </div>
                <div className="flex-1">
                  <div className="text-[10px] uppercase tracking-[0.2em] font-bold text-[#C6A052]">Since your last assessment</div>
                  <div className="font-display text-xl md:text-2xl font-black text-[#0F1E47] mt-1">
                    {data.score_delta.delta > 0 && `+${data.score_delta.delta} points`}
                    {data.score_delta.delta < 0 && `${data.score_delta.delta} points`}
                    {data.score_delta.delta === 0 && "Holding steady"}
                  </div>
                  <div className="text-sm text-[#606D71] mt-0.5">
                    {data.score_delta.prev_score} → <b className="text-[#0F1E47]">{data.score_delta.current_score}</b>
                    {" · "}
                    {data.score_delta.since_days} day{data.score_delta.since_days === 1 ? "" : "s"} ago
                  </div>
                </div>
              </motion.div>
            )}

            {/* Your Next Best Action — single highest-leverage move */}
            {result.next_best_action && (
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45, delay: 0.05 }}
                className="rounded-2xl bg-[#0F1E47] text-[#F9F8F6] p-6 md:p-7 relative overflow-hidden"
                data-testid="next-best-action-card"
              >
                <div className="absolute -top-16 -right-16 w-56 h-56 rounded-full opacity-25 blur-3xl"
                     style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} />
                <div className="relative">
                  <div className="flex items-center gap-2 text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052]">
                    <Compass className="h-3.5 w-3.5" /> {result.next_best_action.headline}
                  </div>
                  <div className="font-display text-xl md:text-2xl font-bold mt-2 leading-snug text-[#F9F8F6]">
                    {result.next_best_action.action}
                  </div>
                  <div className="mt-4 flex flex-wrap items-center gap-2">
                    <span className="inline-flex items-center gap-1.5 rounded-full bg-[#F9F8F6]/12 backdrop-blur px-3 py-1 text-[10px] uppercase tracking-[0.18em] font-bold text-[#F9F8F6]/85">
                      Focus area · {result.next_best_action.area}
                    </span>
                    {(() => {
                      const impact = (result.scenario_impacts || []).find((s) => s.qid === result.next_best_action.qid);
                      if (!impact || impact.lift <= 0) return null;
                      return (
                        <span className="inline-flex items-center gap-1.5 rounded-full bg-[#C6A052] text-[#0F1E47] px-3 py-1 text-[10px] uppercase tracking-[0.18em] font-bold">
                          <TrendingUp className="h-3 w-3" /> Move +{impact.lift} pts
                        </span>
                      );
                    })()}
                  </div>
                </div>
              </motion.div>
            )}

            {/* Cost of Status Quo — loss-aversion conversion lever */}
            {result.cost_of_status_quo && (
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45 }}
                className="rounded-2xl bg-gradient-to-br from-[#0F1E47] to-[#1B2E5E] text-[#F9F8F6] p-6 md:p-7 relative overflow-hidden"
                data-testid="cost-of-status-quo-card"
              >
                <div className="absolute -top-20 -right-20 w-56 h-56 rounded-full opacity-25 blur-3xl"
                     style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} />
                <div className="relative">
                  <div className="flex items-center gap-2 text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052]">
                    <AlertOctagon className="h-3.5 w-3.5" /> The Cost of Standing Still
                  </div>
                  <div className="font-display text-3xl md:text-5xl font-black mt-3 tracking-tight leading-[1.05]">
                    {result.cost_of_status_quo.headline}
                  </div>
                  <p className="text-sm md:text-[15px] text-[#EFECE5]/85 mt-3 max-w-2xl leading-relaxed">
                    {result.cost_of_status_quo.subheadline}
                  </p>
                  <div className="mt-5 grid grid-cols-3 gap-3 max-w-md">
                    <div className="rounded-xl bg-[#F9F8F6]/10 backdrop-blur border border-[#C6A052]/30 px-3 py-3">
                      <div className="text-[10px] uppercase tracking-widest font-bold text-[#C6A052]">Monthly</div>
                      <div className="font-display text-lg md:text-xl font-black mt-1">₹{(result.cost_of_status_quo.monthly_redirect_inr / 1000).toFixed(1)}K</div>
                      <div className="text-[10px] text-[#EFECE5]/55">redirect</div>
                    </div>
                    <div className="rounded-xl bg-[#F9F8F6]/10 backdrop-blur border border-[#C6A052]/30 px-3 py-3">
                      <div className="text-[10px] uppercase tracking-widest font-bold text-[#C6A052]">Horizon</div>
                      <div className="font-display text-lg md:text-xl font-black mt-1">{result.cost_of_status_quo.years_horizon} yr</div>
                      <div className="text-[10px] text-[#EFECE5]/55">compounding</div>
                    </div>
                    <div className="rounded-xl bg-[#C6A052] text-[#0F1E47] px-3 py-3">
                      <div className="text-[10px] uppercase tracking-widest font-bold">Lost FV</div>
                      <div className="font-display text-lg md:text-xl font-black mt-1">₹{result.cost_of_status_quo.wealth_foregone_lakhs}L</div>
                      <div className="text-[10px] opacity-70">at 12% CAGR</div>
                    </div>
                  </div>
                  <details className="mt-4">
                    <summary className="cursor-pointer text-[11px] uppercase tracking-[0.18em] font-bold text-[#C6A052]/85 hover:text-[#C6A052] inline-flex items-center gap-1.5">
                      <ChevronDown className="h-3.5 w-3.5" /> Assumptions
                    </summary>
                    <ul className="mt-3 pl-4 space-y-1.5 text-xs text-[#EFECE5]/75 list-disc list-outside">
                      {result.cost_of_status_quo.assumptions.map((a) => <li key={a}>{a}</li>)}
                    </ul>
                  </details>
                </div>
              </motion.div>
            )}

            {/* Archetype Twin — anonymised closest peer match */}
            {twin && (
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.45, delay: 0.05 }}
                className="rounded-2xl bg-[#F9F8F6] border border-[#D8D6D0] p-5 md:p-6"
                data-testid="archetype-twin-card"
              >
                <div className="flex items-start gap-4">
                  <div className="h-12 w-12 shrink-0 rounded-full bg-[#0F1E47] text-[#C6A052] flex items-center justify-center">
                    <UserCircle2 className="h-7 w-7" strokeWidth={1.5} />
                  </div>
                  <div className="flex-1">
                    <div className="text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052]">Your Archetype Twin</div>
                    <div className="font-display text-lg md:text-xl font-bold text-[#0F1E47] mt-1">
                      A {twin.profession || "Professional"} in your age bracket ({twin.age_bracket || "—"}) with the closest financial fingerprint to yours.
                    </div>
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#0F1E47] text-[#F9F8F6] px-3 py-1 text-[10px] uppercase tracking-[0.18em] font-bold">
                        Score {twin.score}/100
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#C6A052] text-[#0F1E47] px-3 py-1 text-[10px] uppercase tracking-[0.18em] font-bold">
                        {twin.archetype_label}
                      </span>
                      <span className="inline-flex items-center gap-1.5 rounded-full bg-[#EFECE5] text-[#0F1E47] border border-[#D8D6D0] px-3 py-1 text-[10px] uppercase tracking-[0.18em] font-bold">
                        Similarity {twin.similarity_score}%
                      </span>
                    </div>
                    <p className="mt-3 text-xs text-[#A1A39D] leading-relaxed">
                      Privacy first: all identifying details are stripped — only directional context shown.
                    </p>
                  </div>
                </div>
              </motion.div>
            )}

            {/* Viral identity trio — Superpower / Wealth Blocker / Contradictions */}
            {(result.wealth_superpower || result.wealth_blocker || (result.contradictions && result.contradictions.length > 0)) && (
              <div data-testid="viral-trio-section" className="space-y-4">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] flex items-center gap-2">
                  <Gem className="h-3.5 w-3.5" /> Your signature
                </div>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                  {/* Wealth Superpower */}
                  {result.wealth_superpower && (
                    <motion.div
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.4 }}
                      className="rounded-2xl bg-[#C6A052] text-[#0F1E47] p-5 md:p-6 relative overflow-hidden"
                      data-testid="wealth-superpower-card"
                    >
                      <div className="absolute -top-12 -right-12 w-40 h-40 rounded-full bg-[#0F1E47]/10 blur-3xl" />
                      <div className="relative">
                        <div className="text-[10px] uppercase tracking-[0.22em] font-bold flex items-center gap-1.5">
                          <Zap className="h-3.5 w-3.5" /> Your wealth superpower
                        </div>
                        <div className="font-display text-2xl md:text-3xl font-black mt-2 leading-tight">
                          {result.wealth_superpower.label}
                        </div>
                        <p className="text-sm leading-relaxed mt-3 opacity-90">
                          {result.wealth_superpower.blurb}
                        </p>
                        <div className="mt-3 text-[10px] uppercase tracking-[0.18em] font-bold opacity-70">
                          Pillar · {result.wealth_superpower.pillar_label} · {result.wealth_superpower.pillar_percent}/100
                        </div>
                      </div>
                    </motion.div>
                  )}
                  {/* Hidden Wealth Blocker */}
                  {result.wealth_blocker && (
                    <motion.div
                      initial={{ opacity: 0, y: 12 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.4, delay: 0.06 }}
                      className="rounded-2xl bg-[#0F1E47] text-[#F9F8F6] p-5 md:p-6 relative overflow-hidden"
                      data-testid="wealth-blocker-card"
                    >
                      <div className="absolute -top-10 -left-10 w-40 h-40 rounded-full bg-[#C6A052]/15 blur-3xl" />
                      <div className="relative">
                        <div className="text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052] flex items-center gap-1.5">
                          <AlertTriangle className="h-3.5 w-3.5" /> {result.wealth_blocker.headline}
                        </div>
                        <div className="font-display text-xl md:text-2xl font-bold mt-2 leading-snug">
                          {result.wealth_blocker.label}
                        </div>
                        <p className="text-sm leading-relaxed mt-3 opacity-90">
                          {result.wealth_blocker.observation}
                        </p>
                      </div>
                    </motion.div>
                  )}
                </div>

                {/* Behavioural Contradictions */}
                {result.contradictions && result.contradictions.length > 0 && (
                  <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5 md:p-6" data-testid="contradictions-card">
                    <div className="text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052] flex items-center gap-1.5">
                      <GitBranch className="h-3.5 w-3.5" /> A contradiction we noticed
                    </div>
                    <div className="font-display text-lg md:text-xl font-bold text-[#0F1E47] mt-1.5">
                      The pattern most people miss in themselves.
                    </div>
                    <div className="mt-4 space-y-3">
                      {result.contradictions.map((c, i) => (
                        <motion.div
                          key={c.id}
                          initial={{ opacity: 0, x: -6 }}
                          animate={{ opacity: 1, x: 0 }}
                          transition={{ duration: 0.35, delay: 0.08 + i * 0.06 }}
                          className="border-l-2 border-[#C6A052] pl-4 py-1"
                          data-testid={`contradiction-${c.id}`}
                        >
                          <p className="text-sm md:text-[15px] text-[#0F1E47] leading-relaxed">{c.narrative}</p>
                          <div className="mt-1.5 text-[10px] uppercase tracking-widest font-bold text-[#A1A39D]">
                            {c.high_pillar} {c.high_percent}/100 · {c.low_pillar} {c.low_percent}/100
                          </div>
                        </motion.div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}

            {/* Specific Observations — number-driven, answer-grounded */}
            {result.specific_observations && result.specific_observations.length > 0 && (
              <div data-testid="specific-observations-section">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-3 flex items-center gap-2">
                  <Microscope className="h-3.5 w-3.5" /> What the data says about you
                </div>
                <h3 className="font-display text-2xl md:text-3xl font-bold text-[#0F1E47] tracking-tight mb-2">
                  Specific observations from your answers.
                </h3>
                <p className="text-sm text-[#606D71] mb-5">
                  Not generic advice. These are derived directly from how you answered the 32 questions.
                </p>
                <div className="space-y-3">
                  {result.specific_observations.map((o, i) => {
                    const severityCls = {
                      gap:      "border-l-[#0F1E47]   bg-[#EFECE5] text-[#0F1E47]",
                      watch:    "border-l-[#C6A052]   bg-[#C6A052]/10 text-[#0F1E47]",
                      strength: "border-l-[#606D71]   bg-[#F9F8F6] text-[#0F1E47]",
                    }[o.severity] || "border-l-[#A1A39D] bg-[#F9F8F6]";
                    const severityLabel = {
                      gap: "Critical gap", watch: "Watch closely", strength: "Strength",
                    }[o.severity] || "Note";
                    return (
                      <motion.div
                        key={o.id}
                        initial={{ opacity: 0, y: 12 }}
                        animate={{ opacity: 1, y: 0 }}
                        transition={{ duration: 0.35, delay: i * 0.06 }}
                        className={`rounded-r-xl border-l-4 ${severityCls} px-5 py-4`}
                        data-testid={`observation-${o.qid}`}
                        data-severity={o.severity}
                      >
                        <div className="flex items-baseline justify-between gap-3">
                          <div className="text-[10px] uppercase tracking-[0.2em] font-bold opacity-70">{o.label}</div>
                          <div className="text-[10px] uppercase tracking-[0.2em] font-bold">{severityLabel}</div>
                        </div>
                        <p className="mt-2 text-sm md:text-[15px] leading-relaxed">{o.observation}</p>
                      </motion.div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* Methodology — quiet trust signal */}
            {result.methodology && (
              <details
                className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] px-5 py-4 group"
                data-testid="methodology-card"
              >
                <summary className="cursor-pointer list-none flex items-center justify-between gap-3">
                  <div>
                    <div className="text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052]">Methodology</div>
                    <div className="font-display text-base md:text-lg font-bold text-[#0F1E47] mt-1">
                      {result.methodology.label}
                    </div>
                  </div>
                  <ChevronDown className="h-5 w-5 text-[#0F1E47] transition-transform group-open:rotate-180 shrink-0" strokeWidth={1.5} />
                </summary>
                <p className="mt-4 text-sm text-[#606D71] leading-relaxed">
                  {result.methodology.summary}
                </p>
                <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-2" data-testid="methodology-weights">
                  {result.methodology.weights.map((w) => (
                    <div key={w.pillar} className="rounded-lg bg-[#F9F8F6] border border-[#D8D6D0] px-3 py-2">
                      <div className="text-[10px] uppercase tracking-widest font-bold text-[#A1A39D]">{w.pillar}</div>
                      <div className="font-display text-xl font-black text-[#0F1E47] mt-0.5">{w.weight}%</div>
                    </div>
                  ))}
                </div>
                {result.confidence && (
                  <div className="mt-4 rounded-lg bg-[#F9F8F6] border border-[#D8D6D0] px-3 py-3">
                    <div className="text-[10px] uppercase tracking-[0.2em] font-bold text-[#C6A052]">Assessment confidence · {result.confidence.label}</div>
                    <div className="text-sm text-[#606D71] mt-1.5 leading-relaxed">{result.confidence.message}</div>
                    <div className="mt-2 flex flex-wrap gap-2">
                      {result.confidence.signals.map((s) => (
                        <span key={s.label} className="inline-flex items-center gap-1 rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-2.5 py-1 text-[10px] uppercase tracking-widest text-[#606D71]">
                          <b className="text-[#0F1E47]">{s.label}</b> {s.value}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </details>
            )}

            {/* Archetype + Risk profile */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              <div className="rounded-2xl bg-[#0F1E47] text-[#F9F8F6] p-6" data-testid="archetype-card">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] flex items-center gap-2">
                  <Award className="h-3.5 w-3.5" /> Your archetype
                </div>
                <div className="font-display text-3xl font-black mt-3">{result.archetype.label}</div>
                <div className="text-sm text-[#EFECE5]/85 mt-2 italic">"{result.archetype.tagline}"</div>
                <p className="text-sm text-[#EFECE5]/85 leading-relaxed mt-4">{result.archetype.description}</p>
              </div>
              <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6" data-testid="risk-card">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] flex items-center gap-2">
                  <Target className="h-3.5 w-3.5" /> Risk profile
                </div>
                <div className="font-display text-3xl font-black mt-3 text-[#0F1E47]">{result.risk_profile.label}</div>
                <div className="mt-3 h-1.5 bg-[#D8D6D0] rounded-full overflow-hidden">
                  <div
                    className="h-full bg-[#C6A052]"
                    style={{ width: `${result.risk_profile.percent}%` }}
                  />
                </div>
                <div className="flex justify-between text-[10px] uppercase tracking-widest font-bold text-[#A1A39D] mt-1.5">
                  <span>Conservative</span><span>Aggressive</span>
                </div>
                <p className="text-sm text-[#606D71] leading-relaxed mt-4">{result.risk_profile.description}</p>
              </div>
            </div>

            {/* Finance Age + Couple CTA */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
              {result.finance_age && (
                <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6" data-testid="finance-age-card">
                  <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] flex items-center gap-2">
                    <ClockIcon className="h-3.5 w-3.5" /> Finance Age
                  </div>
                  <div className="font-display text-5xl md:text-6xl font-black mt-3 text-[#0F1E47] leading-none">
                    {result.finance_age.finance_age}
                  </div>
                  <div className="mt-2 text-sm text-[#A1A39D]">
                    Chronological: <span className="text-[#0F1E47] font-bold">{result.finance_age.chronological}</span>
                    {result.finance_age.delta_years > 0 && (
                      <span className="ml-2 text-[#0F1E47] font-bold">· {result.finance_age.delta_years} yrs younger</span>
                    )}
                    {result.finance_age.delta_years < 0 && (
                      <span className="ml-2 text-[#0F1E47] font-bold">· {Math.abs(result.finance_age.delta_years)} yrs older</span>
                    )}
                  </div>
                  <p className="text-sm text-[#606D71] leading-relaxed mt-4">{result.finance_age.verdict}</p>
                  {result.finance_age.explainer && (
                    <details className="mt-4 group" data-testid="finance-age-explainer">
                      <summary className="cursor-pointer text-xs uppercase tracking-widest font-bold text-[#C6A052] hover:underline list-none">
                        How is this calculated?
                      </summary>
                      <p className="mt-3 text-xs text-[#606D71] leading-relaxed">{result.finance_age.explainer}</p>
                    </details>
                  )}
                </div>
              )}
              <CoupleCTA resultId={resultId} hasFinanceAge={!!result.finance_age} />
            </div>

            {/* Age-bracket benchmark */}
            {data.age_benchmark && (
              <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6" data-testid="age-benchmark-card">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] flex items-center gap-2">
                  <Users className="h-3.5 w-3.5" /> Benchmark · Age {data.age_benchmark.age_bracket}
                </div>
                <div className="mt-3 flex items-end gap-4 flex-wrap">
                  <div>
                    <div className="font-display text-5xl font-black text-[#0F1E47] leading-none">
                      {data.age_benchmark.percentile_in_bracket}%
                    </div>
                    <div className="text-xs text-[#A1A39D] mt-1">of peers in your bracket scored lower</div>
                  </div>
                  <div className="text-sm text-[#606D71]">
                    <div>Peer average: <span className="font-bold text-[#0F1E47]">{data.age_benchmark.peer_avg_score}/100</span></div>
                    <div>You: <span className="font-bold text-[#0F1E47]">{result.overall_percent}/100</span> <span className={`ml-1 font-bold ${data.age_benchmark.delta_vs_peers >= 0 ? "text-[#C6A052]" : "text-[#606D71]"}`}>({data.age_benchmark.delta_vs_peers >= 0 ? "+" : ""}{data.age_benchmark.delta_vs_peers})</span></div>
                  </div>
                </div>
              </div>
            )}

            {/* Money Personality */}
            {result.money_personality && result.money_personality.length > 0 && (
              <div data-testid="money-personality-section">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-3 flex items-center gap-2">
                  <Sparkles className="h-3.5 w-3.5" /> Money Personality
                </div>
                <h3 className="font-display text-2xl md:text-3xl font-bold text-[#0F1E47] tracking-tight mb-5">
                  Behaviour patterns we noticed.
                </h3>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  {result.money_personality.map((p, i) => (
                    <motion.div
                      key={p.id}
                      initial={{ opacity: 0, y: 16 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.4, delay: i * 0.08 }}
                      className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5"
                      data-testid={`personality-${p.id}`}
                    >
                      <div className="flex items-center gap-3">
                        <span className="text-3xl">{p.emoji}</span>
                        <div>
                          <div className="text-[10px] uppercase tracking-widest font-bold text-[#C6A052]">Trait</div>
                          <div className="font-display text-xl font-black text-[#0F1E47]">{p.label}</div>
                        </div>
                      </div>
                      <p className="text-sm text-[#606D71] leading-relaxed mt-4">{p.description}</p>
                    </motion.div>
                  ))}
                </div>
              </div>
            )}

            {/* 7-pillar Fitness Rings */}
            {result.seven_pillars && (
              <div data-testid="seven-pillars-section">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-3 flex items-center gap-2">
                  <Target className="h-3.5 w-3.5" /> What's Hurting You Most
                </div>
                <h3 className="font-display text-2xl md:text-3xl font-bold text-[#0F1E47] tracking-tight mb-5">
                  Your fitness rings.
                </h3>
                <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 gap-4">
                  {result.seven_pillars.map((p, i) => {
                    const bench = (data.pillar_benchmarks || []).find((b) => b.id === p.id);
                    return (
                      <motion.div
                        key={p.id}
                        initial={{ opacity: 0, scale: 0.9 }}
                        animate={{ opacity: 1, scale: 1 }}
                        transition={{ duration: 0.4, delay: i * 0.06 }}
                        className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-4 flex flex-col items-center"
                        data-testid={`pillar-${p.id}`}
                      >
                        <div className="h-24 w-24 relative" style={{ minHeight: 96, minWidth: 96 }}>
                          <ResponsiveContainer width="100%" height="100%">
                            <RadialBarChart innerRadius="70%" outerRadius="100%"
                              data={[{ value: p.percent, fill: p.tier === "high" ? "#0F1E47" : p.tier === "mid" ? "#C6A052" : "#A1A39D" }]}
                              startAngle={90} endAngle={-270}>
                              <PolarAngleAxis type="number" domain={[0, 100]} tick={false} />
                              <RadialBar background={{ fill: "#D8D6D0" }} dataKey="value" cornerRadius={20} />
                            </RadialBarChart>
                          </ResponsiveContainer>
                          <div className="absolute inset-0 flex items-center justify-center font-display text-xl font-black text-[#0F1E47]">{p.percent}</div>
                        </div>
                        <div className="text-xs uppercase tracking-widest font-bold text-[#0F1E47] mt-2 text-center">{p.label}</div>
                        {bench && (
                          <div
                            className="mt-2 inline-flex items-center gap-1 rounded-full bg-[#0F1E47]/5 border border-[#D8D6D0] px-2 py-0.5 text-[10px] font-bold text-[#0F1E47]"
                            data-testid={`pillar-benchmark-${p.id}`}
                            title={`Among ${bench.peer_total} peers in ${bench.age_bracket}, peer avg ${bench.peer_avg_percent}/100`}
                          >
                            Top {bench.rank_top_pct}% · age {bench.age_bracket}
                          </div>
                        )}
                      </motion.div>
                    );
                  })}
                </div>
              </div>
            )}

            {/* 30/60/90 Roadmap */}
            {result.roadmap && (
              <div data-testid="roadmap-section">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C6A052] mb-3 flex items-center gap-2">
                  <Crown className="h-3.5 w-3.5" /> Your Roadmap
                </div>
                <h3 className="font-display text-2xl md:text-3xl font-bold text-[#0F1E47] tracking-tight mb-5">
                  A 30 / 60 / 90-day plan.
                </h3>
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {[
                    { label: "Next 30 days", items: result.roadmap.next_30_days, color: "bg-[#0F1E47] text-white" },
                    { label: "Next 60 days", items: result.roadmap.next_60_days, color: "bg-[#EFECE5] text-[#0F1E47] border border-[#D8D6D0]" },
                    { label: "Next 90 days", items: result.roadmap.next_90_days, color: "bg-[#EFECE5] text-[#0F1E47] border border-[#D8D6D0]" },
                  ].map((bucket, bi) => (
                    <div key={bucket.label} className={`rounded-2xl ${bucket.color} p-5`} data-testid={`roadmap-bucket-${bi}`}>
                      <div className="text-xs uppercase tracking-[0.2em] font-bold opacity-80 mb-3">{bucket.label}</div>
                      <div className="space-y-3">
                        {bucket.items.map((it, ii) => (
                          <div key={`${bucket.label}-${it.area}-${ii}`} className="flex gap-3">
                            <div className="font-display text-base font-black opacity-70 w-5 shrink-0">{ii + 1}.</div>
                            <div className="flex-1">
                              <div className="text-[10px] uppercase tracking-widest font-bold opacity-70">{it.area}</div>
                              <div className="text-sm leading-snug mt-1">{it.action}</div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
                <p className="mt-4 text-xs text-[#A1A39D]">
                  Educational suggestions, not investment advice. Always validate with a SEBI-registered advisor before acting on financial decisions.
                </p>
              </div>
            )}

            {/* Radar chart */}
            <div className="rounded-2xl bg-[#F9F8F6] border border-[#D8D6D0] p-6" data-testid="radar-card">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-3 flex items-center gap-2">
                <TrendingUp className="h-3.5 w-3.5" /> Your fitness shape
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <RadarChart data={radarData} outerRadius="75%">
                    <PolarGrid stroke="#D8D6D0" />
                    <RadarAxis dataKey="subject" tick={{ fill: "#0F1E47", fontSize: 12, fontWeight: 700 }} />
                    <PolarRadiusAxis angle={90} domain={[0, 100]} tick={{ fill: "#A1A39D", fontSize: 10 }} />
                    <Radar name="Score" dataKey="A" stroke="#0F1E47" fill="#C6A052" fillOpacity={0.45} strokeWidth={2} />
                  </RadarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Category gauges */}
            <div>
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-4">Section by section</div>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-5">
                {result.categories.map((c, i) => {
                  const badge = TIER_BADGE[c.tier];
                  return (
                    <motion.div
                      key={c.id}
                      initial={{ opacity: 0, y: 20 }}
                      animate={{ opacity: 1, y: 0 }}
                      transition={{ duration: 0.4, delay: i * 0.06 }}
                      className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6"
                      data-testid={`category-detail-${c.id}`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">{c.label}</div>
                        <div className={`text-[10px] uppercase tracking-widest font-bold px-2 py-0.5 rounded-full ${badge.cls}`}>{badge.label}</div>
                      </div>
                      <div className="mt-4 h-32 relative" style={{ minHeight: 128 }}>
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
                        <div className="absolute inset-0 flex flex-col items-center justify-center pointer-events-none">
                          <div className="font-display text-3xl font-black text-[#0F1E47] leading-none">{c.percent}</div>
                          <div className="text-[10px] uppercase tracking-[0.15em] text-[#A1A39D] mt-0.5">/ 100</div>
                        </div>
                      </div>
                      <p className="mt-5 text-sm text-[#606D71] leading-relaxed">{c.tip}</p>
                    </motion.div>
                  );
                })}
              </div>
            </div>

            {/* Top 3 improvements */}
            <div className="rounded-2xl bg-[#0F1E47] text-[#F9F8F6] p-6 md:p-8" data-testid="top-improvements">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] flex items-center gap-2">
                <Target className="h-3.5 w-3.5" /> Your top 3 improvements
              </div>
              <h3 className="font-display text-2xl md:text-3xl font-bold mt-2">Do these three things this month.</h3>
              <div className="mt-6 space-y-4">
                {result.top_improvements.map((t, i) => {
                  const impact = (result.scenario_impacts || []).find((s) => s.qid === t.qid);
                  return (
                    <div key={t.qid} className="rounded-xl bg-[#F9F8F6]/10 p-5 backdrop-blur" data-testid={`improvement-${t.qid}`}>
                      <div className="flex items-start gap-4">
                        <div className="font-display text-3xl font-black text-[#0F1E47] leading-none w-8">{i + 1}</div>
                        <div className="flex-1">
                          <div className="text-[10px] uppercase tracking-widest font-bold text-[#EFECE5]/60">{t.section_label} · {t.current}/{t.max}</div>
                          <div className="text-sm md:text-base text-[#EFECE5]/85 mt-1.5">{t.question}</div>
                          <div className="mt-3 text-sm md:text-base font-medium text-[#F9F8F6]">
                            <span className="text-[#0F1E47] font-bold">Action:</span> {t.action}
                          </div>
                          {impact && impact.lift > 0 && (
                            <div
                              className="mt-3 inline-flex items-center gap-2 rounded-full bg-[#C6A052] text-[#0F1E47] px-3 py-1.5"
                              data-testid={`scenario-impact-${t.qid}`}
                              title={`Picking the best answer here would move your overall score from ${impact.from} to ${impact.to}`}
                            >
                              <TrendingUp className="h-3.5 w-3.5" />
                              <span className="text-[11px] uppercase tracking-[0.15em] font-bold">
                                Fix this → overall +{impact.lift} pts ({impact.from} → {impact.to})
                              </span>
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Friends */}
            {data.friends && data.friends.length > 0 && (
              <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6" data-testid="friends-list">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] flex items-center gap-2 mb-4">
                  <Users className="h-3.5 w-3.5" /> Friends you've invited
                </div>
                <div className="space-y-2">
                  {data.friends.map((f, i) => (
                    <div key={`${f.name}-${i}`} className="flex items-center justify-between bg-[#F9F8F6] rounded-xl px-4 py-3 border border-[#D8D6D0]">
                      <div>
                        <div className="text-[#0F1E47] font-medium">{f.name}</div>
                        {f.archetype && <div className="text-xs text-[#A1A39D]">{f.archetype}</div>}
                      </div>
                      <div className="text-right">
                        <div className="font-display text-2xl font-black text-[#0F1E47]">{f.score}<span className="text-xs text-[#A1A39D]">/100</span></div>
                        <div className={`text-[10px] uppercase tracking-widest font-bold ${f.score > result.overall_percent ? "text-[#0F1E47]" : "text-[#A1A39D]"}`}>
                          {f.score > result.overall_percent ? "Beat you!" : "Below you"}
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* Re-assess reminder — sets the expectation that this is a journey */}
            <div
              className="rounded-2xl bg-[#EFECE5] border border-dashed border-[#C6A052] p-5 md:p-6 flex items-start gap-4"
              data-testid="reassess-reminder-card"
            >
              <div className="h-10 w-10 shrink-0 rounded-full bg-[#C6A052] text-[#0F1E47] flex items-center justify-center">
                <Calendar className="h-5 w-5" strokeWidth={2} />
              </div>
              <div className="flex-1">
                <div className="text-[10px] uppercase tracking-[0.22em] font-bold text-[#C6A052]">A journey, not a one-off</div>
                <div className="font-display text-lg md:text-xl font-bold text-[#0F1E47] mt-1">
                  Re-take in 30 days to see your trajectory.
                </div>
                <p className="text-sm text-[#606D71] mt-1.5 leading-relaxed">
                  The same email links every assessment into a single timeline. Come back next month — even small shifts in your habits move the score (and we'll show you exactly by how much).
                </p>
              </div>
            </div>

            <div className="flex flex-wrap gap-4 pt-2">
              <Link
                to="/leaderboard"
                className="inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-6 py-3 text-sm font-medium hover:bg-[#0F1E47]/90 transition-colors"
                data-testid="leaderboard-cta"
              >
                <Crown className="h-4 w-4" /> See the leaderboard
              </Link>
              <Link
                to="/quiz"
                className="inline-flex items-center gap-2 text-sm text-[#606D71] hover:text-[#0F1E47]"
                data-testid="retake-link"
              >
                <ArrowLeft className="h-4 w-4" /> Retake the test
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* HIDDEN STORY IMAGE (9:16 for Instagram) */}
      <div
        ref={storyRef}
        className="score-card"
        style={{ display: "none", position: "fixed", top: 0, left: "-9999px", width: "540px", height: "960px" }}
        aria-hidden
      >
        <div style={{
          width: "540px", height: "960px",
          background: "#0F1E47", color: "#F9F8F6",
          padding: "60px 50px", display: "flex", flexDirection: "column",
          fontFamily: "Manrope, sans-serif",
        }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{ width: 36, height: 36, borderRadius: "50%", background: "#F9F8F6" }} />
            <div style={{ fontSize: 28, fontWeight: 900, letterSpacing: "-0.02em" }}>
              FFQ<span style={{ color: "#C6A052" }}>.</span>
            </div>
          </div>
          <div style={{ marginTop: 90, fontSize: 12, letterSpacing: "0.2em", textTransform: "uppercase", color: "#EFECE5", opacity: 0.7, fontWeight: 700 }}>
            {name}'s Financial Fitness
          </div>
          <div style={{ display: "flex", alignItems: "flex-end", marginTop: 10 }}>
            <div style={{ fontSize: 220, fontWeight: 900, lineHeight: 0.85, letterSpacing: "-0.04em" }}>{result.overall_percent}</div>
            <div style={{ fontSize: 48, color: "#EFECE5", opacity: 0.5, paddingBottom: 32 }}>/100</div>
          </div>
          <div style={{ marginTop: 24, display: "flex", gap: 12, flexWrap: "wrap" }}>
            <div style={{ background: "#C6A052", padding: "10px 18px", borderRadius: 999, fontSize: 14, fontWeight: 800, letterSpacing: "0.15em", textTransform: "uppercase" }}>
              {result.verdict}
            </div>
            <div style={{ background: "rgba(249,248,246,0.18)", padding: "10px 18px", borderRadius: 999, fontSize: 14, fontWeight: 800, letterSpacing: "0.15em", textTransform: "uppercase" }}>
              {result.archetype.label}
            </div>
          </div>
          <div style={{ marginTop: 30, background: "rgba(249,248,246,0.12)", borderRadius: 16, padding: "16px 22px" }}>
            <div style={{ fontSize: 12, color: "#EFECE5", opacity: 0.65, fontWeight: 700, letterSpacing: "0.1em", textTransform: "uppercase" }}>Percentile</div>
            <div style={{ fontSize: 56, fontWeight: 900, marginTop: 4 }}>Top {data.rank_top_pct}%</div>
          </div>
          <div style={{ marginTop: 30, display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 }}>
            {result.categories.map((c) => (
              <div key={c.id} style={{ background: "rgba(249,248,246,0.10)", borderRadius: 14, padding: "14px 18px" }}>
                <div style={{ fontSize: 10, letterSpacing: "0.18em", textTransform: "uppercase", fontWeight: 700, color: "#EFECE5", opacity: 0.7 }}>{c.label}</div>
                <div style={{ fontSize: 36, fontWeight: 900, marginTop: 6 }}>{c.percent}<span style={{ fontSize: 14, opacity: 0.6 }}>/100</span></div>
              </div>
            ))}
          </div>
          <div style={{ marginTop: "auto", paddingTop: 30 }}>
            <div style={{ fontSize: 22, fontWeight: 800, letterSpacing: "-0.01em" }}>Beat my score 👇</div>
            <div style={{ fontSize: 14, fontFamily: "monospace", color: "#EFECE5", opacity: 0.6, marginTop: 6 }}>The FFQ · ref {data.referral_code}</div>
          </div>
        </div>
      </div>

      {/* ============================================================== */}
      {/* WRAPPED — 3-slide Spotify Wrapped-style downloadable carousel    */}
      {/* Slide size: 1080x1920 @ scale=2 (rendered at 540x960)            */}
      {/* ============================================================== */}

      {/* SLIDE 1 — THE SCORE */}
      <div
        ref={wrap1Ref}
        style={{
          display: "none", position: "fixed", top: 0, left: "-9999px",
          width: "540px", height: "960px",
          background: "#0F1E47", color: "#F9F8F6", overflow: "hidden",
          fontFamily: "Manrope, sans-serif", padding: "56px 48px",
          boxSizing: "border-box",
        }}
        aria-hidden
      >
        <div style={{ position: "absolute", top: -120, right: -120, width: 380, height: 380, borderRadius: "50%", background: "radial-gradient(circle, rgba(198,160,82,0.55) 0%, transparent 65%)", filter: "blur(20px)" }} />
        <div style={{ position: "absolute", bottom: -160, left: -160, width: 420, height: 420, borderRadius: "50%", background: "radial-gradient(circle, rgba(198,160,82,0.35) 0%, transparent 65%)", filter: "blur(24px)" }} />
        <div style={{ position: "relative", display: "flex", flexDirection: "column", height: "100%" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{ width: 32, height: 32, borderRadius: "50%", background: "#C6A052" }} />
            <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: "-0.01em" }}>
              The FFQ<span style={{ color: "#C6A052" }}>.</span>
            </div>
            <div style={{ marginLeft: "auto", fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>01 · The Score</div>
          </div>

          <div style={{ marginTop: 44, fontSize: 12, letterSpacing: "0.22em", textTransform: "uppercase", color: "#EFECE5", opacity: 0.7, fontWeight: 700 }}>
            {name}'s Financial Fitness Dossier
          </div>
          <div style={{ fontSize: 28, fontWeight: 800, marginTop: 14, lineHeight: 1.1, letterSpacing: "-0.02em" }}>
            This is what the data says about your money.
          </div>

          <div style={{ marginTop: 48, display: "flex", alignItems: "flex-end" }}>
            <div style={{ fontSize: 240, fontWeight: 900, lineHeight: 0.82, letterSpacing: "-0.05em", color: "#F9F8F6" }}>{result.overall_percent}</div>
            <div style={{ fontSize: 44, color: "#EFECE5", opacity: 0.45, paddingBottom: 38, marginLeft: 6 }}>/100</div>
          </div>

          <div style={{ marginTop: 18, display: "flex", flexWrap: "wrap", gap: 10 }}>
            <div style={{ background: "#C6A052", color: "#0F1E47", padding: "12px 20px", borderRadius: 999, fontSize: 14, fontWeight: 900, letterSpacing: "0.15em", textTransform: "uppercase" }}>
              {result.verdict}
            </div>
            <div style={{ background: "rgba(249,248,246,0.16)", padding: "12px 20px", borderRadius: 999, fontSize: 14, fontWeight: 800, letterSpacing: "0.15em", textTransform: "uppercase" }}>
              Top {data.rank_top_pct}%
            </div>
          </div>

          <div style={{ marginTop: 36, background: "rgba(249,248,246,0.10)", borderRadius: 18, padding: "20px 22px", border: "1px solid rgba(198,160,82,0.35)" }}>
            <div style={{ fontSize: 11, letterSpacing: "0.22em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>Better than</div>
            <div style={{ fontSize: 64, fontWeight: 900, marginTop: 4, letterSpacing: "-0.03em" }}>{data.percentile}%</div>
            <div style={{ fontSize: 13, color: "#EFECE5", opacity: 0.7, marginTop: -2 }}>of {data.total_leads} people who've taken the test</div>
          </div>

          <div style={{ marginTop: "auto", display: "flex", alignItems: "flex-end", justifyContent: "space-between" }}>
            <div>
              <div style={{ fontSize: 11, letterSpacing: "0.22em", textTransform: "uppercase", color: "#EFECE5", opacity: 0.55, fontWeight: 700 }}>Slide 1 of 3 →</div>
              <div style={{ fontSize: 18, fontWeight: 800, marginTop: 6 }}>Run yours. Beat mine.</div>
            </div>
            <div style={{ fontSize: 11, fontFamily: "monospace", color: "#EFECE5", opacity: 0.55 }}>ref {data.referral_code}</div>
          </div>
        </div>
      </div>

      {/* SLIDE 2 — MONEY PERSONALITY / ARCHETYPE */}
      <div
        ref={wrap2Ref}
        style={{
          display: "none", position: "fixed", top: 0, left: "-9999px",
          width: "540px", height: "960px",
          background: "#C6A052", color: "#0F1E47", overflow: "hidden",
          fontFamily: "Manrope, sans-serif", padding: "56px 48px",
          boxSizing: "border-box",
        }}
        aria-hidden
      >
        <div style={{ position: "absolute", top: -100, left: -100, width: 320, height: 320, borderRadius: "50%", background: "radial-gradient(circle, rgba(15,30,71,0.25) 0%, transparent 70%)", filter: "blur(20px)" }} />
        <div style={{ position: "relative", display: "flex", flexDirection: "column", height: "100%" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{ width: 32, height: 32, borderRadius: "50%", background: "#0F1E47" }} />
            <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: "-0.01em" }}>
              The FFQ<span style={{ color: "#F9F8F6" }}>.</span>
            </div>
            <div style={{ marginLeft: "auto", fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", color: "#0F1E47", fontWeight: 800, opacity: 0.7 }}>02 · Personality</div>
          </div>

          <div style={{ marginTop: 48, fontSize: 12, letterSpacing: "0.22em", textTransform: "uppercase", fontWeight: 800, opacity: 0.7 }}>
            Your money archetype
          </div>
          <div style={{ fontSize: 74, fontWeight: 900, marginTop: 12, lineHeight: 0.96, letterSpacing: "-0.035em" }}>
            {result.archetype.label}.
          </div>
          {result.archetype.tagline && (
            <div style={{ marginTop: 18, fontSize: 22, fontStyle: "italic", lineHeight: 1.3, opacity: 0.85, fontWeight: 500 }}>
              "{result.archetype.tagline}"
            </div>
          )}

          <div style={{ marginTop: 30, fontSize: 16, lineHeight: 1.55, opacity: 0.92 }}>
            {result.archetype.description}
          </div>

          {result.money_personality && result.money_personality.length > 0 && (
            <div style={{ marginTop: 28, display: "flex", flexDirection: "column", gap: 12 }}>
              <div style={{ fontSize: 12, letterSpacing: "0.22em", textTransform: "uppercase", fontWeight: 800, opacity: 0.7 }}>
                Patterns we noticed
              </div>
              {result.money_personality.slice(0, 3).map((p) => (
                <div key={p.id} style={{ display: "flex", alignItems: "center", gap: 14, background: "rgba(15,30,71,0.10)", padding: "12px 16px", borderRadius: 14, border: "1px solid rgba(15,30,71,0.18)" }}>
                  <div style={{ fontSize: 28 }}>{p.emoji}</div>
                  <div>
                    <div style={{ fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", fontWeight: 800, opacity: 0.65 }}>Trait</div>
                    <div style={{ fontSize: 18, fontWeight: 900, marginTop: 2 }}>{p.label}</div>
                  </div>
                </div>
              ))}
            </div>
          )}

          <div style={{ marginTop: "auto", display: "flex", alignItems: "flex-end", justifyContent: "space-between" }}>
            <div style={{ fontSize: 11, letterSpacing: "0.22em", textTransform: "uppercase", fontWeight: 800, opacity: 0.55 }}>← Slide 2 of 3 →</div>
            <div style={{ fontSize: 13, fontWeight: 800, opacity: 0.7 }}>fynfit.app</div>
          </div>
        </div>
      </div>

      {/* SLIDE 3 — TOP 3 ACTIONS */}
      <div
        ref={wrap3Ref}
        style={{
          display: "none", position: "fixed", top: 0, left: "-9999px",
          width: "540px", height: "960px",
          background: "#0F1E47", color: "#F9F8F6", overflow: "hidden",
          fontFamily: "Manrope, sans-serif", padding: "56px 48px",
          boxSizing: "border-box",
        }}
        aria-hidden
      >
        <div style={{ position: "absolute", bottom: -140, right: -140, width: 400, height: 400, borderRadius: "50%", background: "radial-gradient(circle, rgba(198,160,82,0.45) 0%, transparent 65%)", filter: "blur(22px)" }} />
        <div style={{ position: "relative", display: "flex", flexDirection: "column", height: "100%" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{ width: 32, height: 32, borderRadius: "50%", background: "#C6A052" }} />
            <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: "-0.01em" }}>
              The FFQ<span style={{ color: "#C6A052" }}>.</span>
            </div>
            <div style={{ marginLeft: "auto", fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>03 · The Plan</div>
          </div>

          <div style={{ marginTop: 44, fontSize: 12, letterSpacing: "0.22em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>
            My next 30 days
          </div>
          <div style={{ fontSize: 52, fontWeight: 900, marginTop: 10, lineHeight: 0.98, letterSpacing: "-0.035em" }}>
            Three moves<br />that move the needle.
          </div>

          <div style={{ marginTop: 32, display: "flex", flexDirection: "column", gap: 14 }}>
            {(result.top_improvements || []).slice(0, 3).map((t, i) => (
              <div key={t.qid} style={{ background: "rgba(249,248,246,0.10)", border: "1px solid rgba(198,160,82,0.30)", borderRadius: 16, padding: "16px 18px", display: "flex", gap: 14 }}>
                <div style={{ fontSize: 42, fontWeight: 900, color: "#C6A052", lineHeight: 1, width: 36, letterSpacing: "-0.02em" }}>{i + 1}</div>
                <div style={{ flex: 1 }}>
                  <div style={{ fontSize: 10, letterSpacing: "0.22em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>{t.section_label}</div>
                  <div style={{ fontSize: 14, lineHeight: 1.4, opacity: 0.95, marginTop: 4, fontWeight: 600 }}>{t.action}</div>
                </div>
              </div>
            ))}
          </div>

          {result.finance_age && (
            <div style={{ marginTop: 26, background: "#C6A052", color: "#0F1E47", borderRadius: 16, padding: "16px 20px", display: "flex", alignItems: "center", gap: 16 }}>
              <div>
                <div style={{ fontSize: 10, letterSpacing: "0.22em", textTransform: "uppercase", fontWeight: 800, opacity: 0.7 }}>Finance Age</div>
                <div style={{ fontSize: 44, fontWeight: 900, letterSpacing: "-0.03em", lineHeight: 1 }}>{result.finance_age.finance_age}</div>
              </div>
              <div style={{ fontSize: 12, fontWeight: 700, lineHeight: 1.35, opacity: 0.85, flex: 1 }}>
                Chronological age {result.finance_age.chronological}
                {result.finance_age.delta_years > 0 && ` · ${result.finance_age.delta_years} yrs younger`}
                {result.finance_age.delta_years < 0 && ` · ${Math.abs(result.finance_age.delta_years)} yrs older`}
              </div>
            </div>
          )}

          <div style={{ marginTop: "auto", paddingTop: 24 }}>
            <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: "-0.01em" }}>Run your audit →</div>
            <div style={{ fontSize: 12, fontFamily: "monospace", color: "#EFECE5", opacity: 0.55, marginTop: 6 }}>fynfit.app · ref {data.referral_code}</div>
          </div>
        </div>
      </div>

      {/* SLIDE 4 — INSIGHT TRIFECTA (Superpower + Hidden Blocker + Contradiction) */}
      <div
        ref={wrap4Ref}
        style={{
          display: "none", position: "fixed", top: 0, left: "-9999px",
          width: "540px", height: "960px",
          background: "#0F1E47", color: "#F9F8F6", overflow: "hidden",
          fontFamily: "Manrope, sans-serif", padding: "48px 40px",
          boxSizing: "border-box",
        }}
        aria-hidden
      >
        <div style={{ position: "absolute", top: -120, left: -80, width: 320, height: 320, borderRadius: "50%", background: "radial-gradient(circle, rgba(198,160,82,0.40) 0%, transparent 65%)", filter: "blur(22px)" }} />
        <div style={{ position: "absolute", bottom: -120, right: -120, width: 380, height: 380, borderRadius: "50%", background: "radial-gradient(circle, rgba(198,160,82,0.30) 0%, transparent 65%)", filter: "blur(22px)" }} />
        <div style={{ position: "relative", display: "flex", flexDirection: "column", height: "100%" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
            <div style={{ width: 32, height: 32, borderRadius: "50%", background: "#C6A052" }} />
            <div style={{ fontSize: 22, fontWeight: 900, letterSpacing: "-0.01em" }}>
              The FFQ<span style={{ color: "#C6A052" }}>.</span>
            </div>
            <div style={{ marginLeft: "auto", fontSize: 11, letterSpacing: "0.2em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>04 · Signature</div>
          </div>

          <div style={{ marginTop: 36, fontSize: 12, letterSpacing: "0.22em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>
            What makes your profile, your profile.
          </div>
          <div style={{ fontSize: 38, fontWeight: 900, marginTop: 10, lineHeight: 0.98, letterSpacing: "-0.035em" }}>
            Three signals the data picked up.
          </div>

          {/* Superpower */}
          {result.wealth_superpower && (
            <div style={{ marginTop: 28, background: "#C6A052", color: "#0F1E47", borderRadius: 16, padding: "18px 20px" }}>
              <div style={{ fontSize: 10, letterSpacing: "0.22em", textTransform: "uppercase", fontWeight: 800, opacity: 0.7 }}>Superpower</div>
              <div style={{ fontSize: 28, fontWeight: 900, marginTop: 4, letterSpacing: "-0.02em", lineHeight: 1.05 }}>
                {result.wealth_superpower.label}
              </div>
              <div style={{ fontSize: 13, marginTop: 8, opacity: 0.88, lineHeight: 1.4 }}>
                {result.wealth_superpower.blurb}
              </div>
            </div>
          )}

          {/* Hidden Blocker */}
          {result.wealth_blocker && (
            <div style={{ marginTop: 14, background: "rgba(249,248,246,0.10)", border: "1px solid rgba(198,160,82,0.30)", borderRadius: 16, padding: "18px 20px" }}>
              <div style={{ fontSize: 10, letterSpacing: "0.22em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>Hidden wealth blocker</div>
              <div style={{ fontSize: 18, fontWeight: 900, marginTop: 6, letterSpacing: "-0.01em", lineHeight: 1.2 }}>{result.wealth_blocker.label}</div>
              <div style={{ fontSize: 13, marginTop: 8, opacity: 0.88, lineHeight: 1.4 }}>{result.wealth_blocker.observation}</div>
            </div>
          )}

          {/* Contradiction */}
          {result.contradictions && result.contradictions.length > 0 && (
            <div style={{ marginTop: 14, background: "rgba(198,160,82,0.12)", border: "1px solid rgba(198,160,82,0.40)", borderRadius: 16, padding: "18px 20px" }}>
              <div style={{ fontSize: 10, letterSpacing: "0.22em", textTransform: "uppercase", color: "#C6A052", fontWeight: 800 }}>Contradiction</div>
              <div style={{ fontSize: 15, marginTop: 8, fontWeight: 600, opacity: 0.95, lineHeight: 1.4, fontStyle: "italic" }}>
                "{result.contradictions[0].narrative}"
              </div>
            </div>
          )}

          <div style={{ marginTop: "auto", paddingTop: 18, display: "flex", alignItems: "flex-end", justifyContent: "space-between" }}>
            <div>
              <div style={{ fontSize: 11, letterSpacing: "0.22em", textTransform: "uppercase", color: "#EFECE5", opacity: 0.55, fontWeight: 700 }}>← Slide 4 of 4</div>
              <div style={{ fontSize: 18, fontWeight: 800, marginTop: 6 }}>Beat my profile →</div>
            </div>
            <div style={{ fontSize: 11, fontFamily: "monospace", color: "#EFECE5", opacity: 0.55 }}>ref {data.referral_code}</div>
          </div>
        </div>
      </div>
    </div>
  );
}

function RevealSequence({ name, score, verdict, archetype, patternsCount, onDone }) {
  const [stage, setStage] = useState(0);
  const [count, setCount] = useState(0);

  useEffect(() => {
    const t1 = setTimeout(() => setStage(1), 1900);
    const t2 = setTimeout(() => setStage(2), 4400);
    return () => { clearTimeout(t1); clearTimeout(t2); };
  }, []);

  useEffect(() => {
    if (stage !== 2) return;
    let raf;
    const start = performance.now();
    const duration = 1600;
    const tick = (now) => {
      const p = Math.min(1, (now - start) / duration);
      // ease-out-cubic
      const eased = 1 - Math.pow(1 - p, 3);
      setCount(Math.round(eased * score));
      if (p < 1) raf = requestAnimationFrame(tick);
      else {
        setTimeout(onDone, 1500);
      }
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [stage, score, onDone]);

  return (
    <div className="min-h-screen bg-[#0F1E47] text-white flex items-center justify-center overflow-hidden relative" data-testid="reveal-sequence">
      <div className="absolute inset-0 opacity-30">
        <div className="absolute -top-32 -left-32 w-[500px] h-[500px] rounded-full blur-3xl" style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} />
        <div className="absolute -bottom-32 -right-32 w-[600px] h-[600px] rounded-full blur-3xl" style={{ background: "radial-gradient(circle, #C6A052 0%, transparent 60%)" }} />
      </div>

      <div className="relative px-6 md:px-12 max-w-2xl text-center">
        {stage === 0 && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5 }}
            key="s0"
          >
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ repeat: Infinity, duration: 2.5, ease: "linear" }}
              className="mx-auto h-12 w-12 rounded-full border-2 border-[#C6A052] border-t-transparent"
            />
            <motion.div
              initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2, duration: 0.5 }}
              className="mt-8 text-xs uppercase tracking-[0.3em] font-bold text-[#C6A052]"
            >
              Step 01
            </motion.div>
            <motion.h1
              initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.3, duration: 0.5 }}
              className="font-display text-3xl md:text-5xl font-black tracking-tight mt-3"
            >
              Analysing your financial behaviour…
            </motion.h1>
            <motion.p
              initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.8, duration: 0.5 }}
              className="mt-4 text-sm text-white/60"
            >
              Cross-referencing 32 signals across 7 dimensions
            </motion.p>
          </motion.div>
        )}
        {stage === 1 && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }} transition={{ duration: 0.5 }}
            key="s1"
          >
            <motion.div
              initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 250, damping: 14 }}
              className="mx-auto h-16 w-16 rounded-full bg-[#C6A052] flex items-center justify-center"
            >
              <Sparkles className="h-8 w-8 text-[#0F1E47]" strokeWidth={2} />
            </motion.div>
            <div className="mt-8 text-xs uppercase tracking-[0.3em] font-bold text-[#C6A052]">Step 02</div>
            <motion.h1
              initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15, duration: 0.5 }}
              className="font-display text-3xl md:text-5xl font-black tracking-tight mt-3"
            >
              We found <em className="text-[#C6A052] not-italic" style={{ fontFamily: "Caveat, cursive", fontWeight: 600 }}>{patternsCount}</em> patterns affecting your future wealth.
            </motion.h1>
          </motion.div>
        )}
        {stage === 2 && (
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.5 }}
            key="s2"
          >
            <div className="text-xs uppercase tracking-[0.3em] font-bold text-[#C6A052]">Step 03 · Your dossier</div>
            <div className="mt-6 text-[#C6A052]/70 text-sm uppercase tracking-widest font-bold">
              {name?.split(" ")[0] || "Your"} · Financial Fitness Quotient
            </div>
            <motion.div
              initial={{ scale: 0.7, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
              transition={{ duration: 0.7, ease: [0.2, 0.7, 0.2, 1] }}
              className="font-display text-[10rem] md:text-[14rem] font-black leading-none mt-4 tracking-tight"
            >
              {count}
            </motion.div>
            <div className="text-2xl text-white/40 -mt-4">/ 100</div>
            {count >= score && (
              <motion.div
                initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2, duration: 0.5 }}
                className="mt-6 flex flex-col items-center gap-2"
              >
                <span className="inline-flex items-center gap-2 rounded-full bg-[#C6A052] text-[#0F1E47] px-5 py-2 text-xs uppercase tracking-[0.2em] font-bold">
                  <Award className="h-3.5 w-3.5" /> {verdict}
                </span>
                <span className="font-display text-xl md:text-2xl font-bold mt-2">{archetype}</span>
              </motion.div>
            )}
          </motion.div>
        )}
      </div>
    </div>
  );
}

function CoupleCTA({ resultId, hasFinanceAge }) {  const [starting, setStarting] = useState(false);
  const [coupleId, setCoupleId] = useState(null);
  const [copied, setCopied] = useState(false);

  async function start() {
    setStarting(true);
    try {
      const { data } = await api.post(`/couples/start/${resultId}`);
      setCoupleId(data.couple_id);
      toast.success("Couple session started — share the invite link");
    } catch (e) {
      toast.error("Could not start couple session");
    } finally {
      setStarting(false);
    }
  }

  async function copyInvite() {
    const url = `${window.location.origin}/quiz?couple=${coupleId}`;
    try {
      await navigator.clipboard.writeText(url);
      setCopied(true);
      setTimeout(() => setCopied(false), 1800);
      toast.success("Invite link copied");
    } catch {
      toast.error("Could not copy");
    }
  }

  return (
    <div
      className={`rounded-2xl ${hasFinanceAge ? "bg-[#C6A052] text-[#0F1E47]" : "bg-[#0F1E47] text-[#F9F8F6] md:col-span-2"} p-6 flex flex-col`}
      data-testid="couple-cta-card"
    >
      <div className="text-xs uppercase tracking-[0.2em] font-bold opacity-80 flex items-center gap-2">
        <Heart className="h-3.5 w-3.5" /> Couple Compatibility
      </div>
      <div className="font-display text-2xl md:text-3xl font-black mt-3 leading-tight">
        How aligned are you and your partner on money?
      </div>
      {!coupleId ? (
        <>
          <p className="text-sm opacity-85 mt-3 flex-1">
            Generate an invite link. When your partner finishes the test, you'll both unlock a side-by-side comparison.
          </p>
          <button
            onClick={start}
            disabled={starting}
            data-testid="start-couple-button"
            className={`mt-5 self-start inline-flex items-center gap-2 rounded-full ${hasFinanceAge ? "bg-[#0F1E47] text-white hover:bg-[#0F1E47]/90" : "bg-[#C6A052] text-[#0F1E47] hover:bg-[#C6A052]/85"} px-5 py-2.5 text-sm font-medium transition-colors disabled:opacity-60`}
          >
            {starting ? "Starting…" : "Start couple session"}
            <ArrowLeft className="h-4 w-4 rotate-180" />
          </button>
        </>
      ) : (
        <div className="mt-3 flex-1">
          <code className="block font-mono-fynfit text-xs bg-white/15 text-white px-3 py-2 rounded-lg break-all">
            {window.location.origin}/quiz?couple={coupleId}
          </code>
          <div className="mt-3 flex flex-wrap gap-2">
            <button
              onClick={copyInvite}
              data-testid="copy-couple-link-button"
              className="inline-flex items-center gap-1.5 rounded-full bg-white/15 hover:bg-white/25 px-4 py-2 text-xs font-medium"
            >
              {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
              {copied ? "Copied" : "Copy link"}
            </button>
            <Link
              to={`/couples/${coupleId}`}
              data-testid="view-couple-page-link"
              className="inline-flex items-center rounded-full bg-white text-[#0F1E47] px-4 py-2 text-xs font-medium hover:bg-white/90"
            >
              Open couple page
            </Link>
          </div>
        </div>
      )}
    </div>
  );
}
