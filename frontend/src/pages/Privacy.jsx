import { useState } from "react";
import { Link } from "react-router-dom";
import { Shield, Mail, Check, ArrowLeft } from "lucide-react";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

export default function Privacy() {
  const [email, setEmail] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [done, setDone] = useState(false);

  async function submitDelete(e) {
    e.preventDefault();
    if (!email.trim()) return toast.error("Enter your email");
    setSubmitting(true);
    try {
      const { data } = await api.post("/privacy/delete-request", { email });
      setDone(true);
      toast.success(`Deleted ${data.deleted} record(s) for that email.`);
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || "Could not process request");
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="privacy-page">
      <Header />
      <div className="max-w-3xl mx-auto px-5 sm:px-6 md:px-12 py-12 md:py-20">
        <Link to="/" className="inline-flex items-center gap-2 text-sm text-[#4A4D4A] hover:text-[#1A3626] mb-8">
          <ArrowLeft className="h-4 w-4" /> Back home
        </Link>

        <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#C86B53] mb-4 flex items-center gap-2">
          <Shield className="h-3.5 w-3.5" /> Privacy & Compliance
        </div>
        <h1 className="font-display text-4xl md:text-6xl font-black text-[#1A3626] tracking-tight">
          Your data, your call.
        </h1>
        <p className="mt-6 text-lg text-[#4A4D4A] max-w-2xl">
          We comply with the <b>India Digital Personal Data Protection Act, 2023 (DPDP)</b> and the <b>EU General Data Protection Regulation (GDPR)</b>. Here's a plain-language summary.
        </p>

        <section className="mt-12 space-y-10 text-[#4A4D4A]">
          <div>
            <h2 className="font-display text-2xl font-bold text-[#1A3626] mb-2">What we collect</h2>
            <ul className="list-disc pl-5 space-y-1 text-sm leading-relaxed">
              <li>Your name, email, optional phone — to send your results.</li>
              <li>Your quiz answers and profile fields — to compute your score.</li>
              <li>Marketing consent — only if you check the optional box.</li>
              <li>Anonymous usage data (cookies) — to improve the test.</li>
            </ul>
          </div>

          <div>
            <h2 className="font-display text-2xl font-bold text-[#1A3626] mb-2">What we don't collect</h2>
            <ul className="list-disc pl-5 space-y-1 text-sm leading-relaxed">
              <li>Bank accounts, PAN, Aadhaar, transaction data, or any financial credentials.</li>
              <li>Real-time location.</li>
              <li>We never sell your data to third parties.</li>
            </ul>
          </div>

          <div>
            <h2 className="font-display text-2xl font-bold text-[#1A3626] mb-2">Your rights</h2>
            <ul className="list-disc pl-5 space-y-1 text-sm leading-relaxed">
              <li><b>Access</b> — request a copy of your data anytime.</li>
              <li><b>Correction</b> — ask us to update inaccurate info.</li>
              <li><b>Erasure</b> — request deletion of all your data (form below).</li>
              <li><b>Withdraw consent</b> — opt out of marketing at any time.</li>
              <li><b>Grievance redressal</b> — write to{" "}
                <a href="mailto:privacy@sharathmascarenhas.com" className="text-[#C86B53] underline">privacy@sharathmascarenhas.com</a>.
                We respond within 15 days as per DPDP timelines.
              </li>
            </ul>
          </div>

          <div>
            <h2 className="font-display text-2xl font-bold text-[#1A3626] mb-2">Data residency & retention</h2>
            <p className="text-sm leading-relaxed">
              Data is stored on encrypted servers in India / EU. We retain quiz responses for up to 24 months for benchmarking, after which they are anonymised. You can request immediate deletion below at any time.
            </p>
          </div>

          {/* Delete request */}
          <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-6 md:p-8" data-testid="delete-request-block">
            <h2 className="font-display text-2xl font-bold text-[#1A3626] mb-2">Delete my data</h2>
            <p className="text-sm text-[#4A4D4A] mb-4">
              Enter the email you used to take the test. We'll permanently delete every record associated with it.
            </p>
            {done ? (
              <div className="text-sm text-[#1A3626] flex items-center gap-2" data-testid="delete-done">
                <Check className="h-4 w-4 text-[#C86B53]" /> Request processed. Your data has been removed.
              </div>
            ) : (
              <form onSubmit={submitDelete} className="flex flex-col sm:flex-row gap-3" data-testid="delete-form">
                <div className="flex-1 flex items-center gap-2 rounded-full bg-[#F9F8F6] border border-[#D8D6D0] px-4">
                  <Mail className="h-4 w-4 text-[#A1A39D]" strokeWidth={1.5} />
                  <input
                    data-testid="delete-email-input"
                    type="email"
                    required
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    className="flex-1 bg-transparent outline-none text-sm text-[#1A3626] py-2.5 placeholder-[#A1A39D]"
                  />
                </div>
                <button
                  data-testid="delete-submit"
                  type="submit"
                  disabled={submitting}
                  className="rounded-full bg-[#1A3626] text-white px-5 py-2.5 text-sm font-medium hover:bg-[#1A3626]/90 disabled:opacity-60"
                >
                  {submitting ? "Deleting…" : "Delete my data"}
                </button>
              </form>
            )}
          </div>

          <div className="text-xs text-[#A1A39D]">Last updated: {new Date().toLocaleDateString()}</div>
        </section>
      </div>
    </div>
  );
}
