import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { motion } from "framer-motion";
import { Copy, Check, Heart, ArrowRight, ArrowLeft, Share2 } from "lucide-react";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

export default function Couple() {
  const { coupleId } = useParams();
  const [data, setData] = useState(null);
  const [err, setErr] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    api.get(`/couples/${coupleId}`)
      .then((r) => setData(r.data))
      .catch((e) => setErr(formatApiErrorDetail(e.response?.data?.detail) || "Couple session not found"));
  }, [coupleId]);

  const inviteUrl = typeof window !== "undefined"
    ? `${window.location.origin}/quiz?couple=${coupleId}`
    : "";

  async function copyLink() {
    try {
      await navigator.clipboard.writeText(inviteUrl);
      setCopied(true);
      toast.success("Invite link copied — send it to your partner");
      setTimeout(() => setCopied(false), 1800);
    } catch {
      toast.error("Could not copy");
    }
  }

  function whatsappShare() {
    const text = `Take The Financial Fitness Quotient with me — we'll see how aligned we really are on money 💸 ${inviteUrl}`;
    window.open(`https://wa.me/?text=${encodeURIComponent(text)}`, "_blank");
  }

  if (err) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="couple-error">
        <Header />
        <div className="max-w-md mx-auto px-6 py-32 text-center">
          <div className="font-display text-3xl font-bold text-[#001AB5]">{err}</div>
          <Link to="/" className="mt-8 inline-flex items-center gap-2 text-[#001AB5] hover:underline">
            <ArrowLeft className="h-4 w-4" /> Back home
          </Link>
        </div>
      </div>
    );
  }

  if (!data) {
    return (
      <div className="min-h-screen bg-[#F9F8F6]" data-testid="couple-loading">
        <Header />
        <div className="max-w-md mx-auto px-6 py-32 text-center text-[#A1A39D]">Loading…</div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="couple-page">
      <Header />
      <section className="px-5 sm:px-6 md:px-12 py-12 md:py-20">
        <div className="max-w-5xl mx-auto">
          <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5] mb-3 flex items-center gap-2">
            <Heart className="h-3.5 w-3.5" /> Couple Compatibility
          </div>

          {!data.completed ? (
            <WaitingForPartner partnerA={data.partner_a} inviteUrl={inviteUrl} copyLink={copyLink} copied={copied} onWhatsApp={whatsappShare} />
          ) : (
            <Comparison data={data} />
          )}
        </div>
      </section>
    </div>
  );
}

function WaitingForPartner({ partnerA, inviteUrl, copyLink, copied, onWhatsApp }) {
  return (
    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5 }}>
      <h1 className="font-display text-4xl md:text-6xl font-black text-[#001AB5] tracking-tight">
        Send this to {partnerA?.name?.split(" ")[0] || "your"} partner.
      </h1>
      <p className="mt-5 text-lg text-[#606D71] max-w-xl">
        Once they take the test, you'll both unlock a side-by-side comparison of money habits, archetypes and a compatibility score.
      </p>

      <div className="mt-10 rounded-2xl border-2 border-dashed border-[#EAD135] bg-[#EAD135]/5 p-6" data-testid="couple-invite-block">
        <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5]">Partner invite link</div>
        <div className="mt-3 flex items-center gap-2 flex-wrap">
          <code className="flex-1 min-w-[220px] font-mono-fynfit text-sm text-[#001AB5] bg-[#F9F8F6] px-3 py-2.5 rounded-lg border border-[#D8D6D0] break-all" data-testid="couple-invite-url">
            {inviteUrl}
          </code>
          <button
            onClick={copyLink}
            data-testid="couple-copy-link"
            className="inline-flex items-center gap-2 rounded-full bg-[#001AB5] text-white px-5 py-2.5 text-sm font-medium hover:bg-[#001AB5]/90"
          >
            {copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />}
            {copied ? "Copied" : "Copy"}
          </button>
        </div>
        <div className="mt-4 flex flex-wrap gap-3">
          <button
            onClick={onWhatsApp}
            data-testid="couple-whatsapp-button"
            className="inline-flex items-center gap-2 rounded-full bg-[#EAD135] text-[#001AB5] px-5 py-2.5 text-sm font-medium hover:bg-[#EAD135]/85"
          >
            <Share2 className="h-4 w-4" /> Send via WhatsApp
          </button>
        </div>
      </div>

      <div className="mt-12 text-sm text-[#A1A39D]">
        We'll show this page again the moment your partner finishes. You can also bookmark it for later.
      </div>
    </motion.div>
  );
}

function Comparison({ data }) {
  const a = data.partner_a;
  const b = data.partner_b;
  const c = data.compatibility;

  return (
    <motion.div initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ duration: 0.5 }}>
      <h1 className="font-display text-4xl md:text-6xl font-black text-[#001AB5] tracking-tight">
        How aligned are you, really?
      </h1>

      {/* Compatibility hero */}
      <div className="mt-10 rounded-3xl bg-[#001AB5] text-[#F9F8F6] p-8 md:p-12 grid grid-cols-1 md:grid-cols-12 gap-8" data-testid="couple-hero">
        <div className="md:col-span-5">
          <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5]">Compatibility</div>
          <div className="font-display text-7xl md:text-8xl font-black leading-none mt-3" data-testid="compat-score">
            {c.compatibility_score}<span className="text-2xl text-[#EFECE5]/60">/100</span>
          </div>
          <div className="mt-3 inline-flex rounded-full bg-[#EAD135] px-4 py-1.5 text-xs uppercase tracking-[0.15em] font-bold">
            {c.verdict}
          </div>
          <p className="mt-6 text-[#EFECE5]/85 leading-relaxed">{c.message}</p>
        </div>
        <div className="md:col-span-7">
          <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#EFECE5]/70 mb-3">Your archetype pair</div>
          <div className="font-display text-2xl md:text-3xl font-bold">{c.archetype_pair}</div>

          <div className="mt-6 grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-[#F9F8F6]/10 px-4 py-3">
              <div className="text-[10px] uppercase tracking-[0.15em] font-bold text-[#EFECE5]/70">{a.name.split(" ")[0]}</div>
              <div className="font-display text-3xl font-black mt-1">{a.result.overall_percent}<span className="text-xs text-[#EFECE5]/60">/100</span></div>
              <div className="text-xs text-[#EFECE5]/70 mt-1">{a.result.archetype.label}</div>
            </div>
            <div className="rounded-xl bg-[#F9F8F6]/10 px-4 py-3">
              <div className="text-[10px] uppercase tracking-[0.15em] font-bold text-[#EFECE5]/70">{b.name.split(" ")[0]}</div>
              <div className="font-display text-3xl font-black mt-1">{b.result.overall_percent}<span className="text-xs text-[#EFECE5]/60">/100</span></div>
              <div className="text-xs text-[#EFECE5]/70 mt-1">{b.result.archetype.label}</div>
            </div>
          </div>
        </div>
      </div>

      {/* Section-by-section comparison */}
      <div className="mt-12">
        <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-4">Section by section</div>
        <div className="space-y-3">
          {c.diffs.map((d) => (
            <div key={d.section} className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5" data-testid={`couple-diff-${d.section}`}>
              <div className="flex items-center justify-between gap-3 mb-3">
                <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#001AB5]">{d.label}</div>
                <div className="text-xs font-mono-fynfit text-[#001AB5]">gap {d.gap}</div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <PartnerBar name={a.name.split(" ")[0]} value={d.partner_a} />
                <PartnerBar name={b.name.split(" ")[0]} value={d.partner_b} />
              </div>
              <p className="mt-3 text-sm text-[#606D71]">{d.note}</p>
            </div>
          ))}
        </div>
      </div>

      <div className="mt-12 flex flex-wrap gap-4">
        <Link to="/quiz" className="inline-flex items-center gap-2 rounded-full bg-[#001AB5] text-white px-6 py-3 text-sm font-medium hover:bg-[#001AB5]/90 transition-colors">
          Retake the test <ArrowRight className="h-4 w-4" />
        </Link>
      </div>
    </motion.div>
  );
}

function PartnerBar({ name, value }) {
  return (
    <div>
      <div className="flex items-center justify-between text-xs text-[#606D71] mb-1.5">
        <span className="font-medium">{name}</span>
        <span className="font-display font-bold text-[#001AB5]">{value}/100</span>
      </div>
      <div className="h-2 rounded-full bg-[#D8D6D0] overflow-hidden">
        <div className="h-full bg-[#001AB5]" style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}
