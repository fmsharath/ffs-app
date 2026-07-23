import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import jsPDF from "jspdf";
import { fetchShareCard, fetchNarrative } from "../lib/v3api";

/**
 * V3 Results Scaffold — frontend consumer of /share-card + /narrative.
 *
 * Backward Compatible scaffold. NO behavioural truth invented client-side.
 *
 * Governance rules enforced in this page:
 * 1. Every slot value === null + pending_reason → render "Pending" state,
 *    NEVER substitute placeholder copy.
 * 2. Every narrative block prose === null → render "Composing soon" state,
 *    NEVER substitute prose.
 * 3. Integrity envelope (canonical_outputs_hash, runtime_hash_version) is
 *    surfaced as a trust signal — small, footer-level.
 * 4. 4xx/5xx from backend → fail-closed error UI; NEVER swallow.
 */
export default function V3ResultsScaffold() {
  const { assessmentId } = useParams();
  const [shareCard, setShareCard] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        const [sc, nr] = await Promise.all([
          fetchShareCard(assessmentId),
          fetchNarrative(assessmentId),
        ]);
        if (!cancelled) {
          setShareCard(sc);
          setNarrative(nr);
        }
      } catch (e) {
        if (!cancelled) {
          const detail = e?.response?.data?.detail;
          setError({
            status: e?.response?.status,
            code: typeof detail === "object" ? detail?.code : detail,
            raw: typeof detail === "object" ? detail : { detail },
          });
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    load();
    return () => { cancelled = true; };
  }, [assessmentId]);

  if (loading) {
    return (
      <div className="min-h-screen bg-[#F9F8F6] flex items-center justify-center" data-testid="v3-results-loading">
        <div className="text-[#606D71] text-sm tracking-wider uppercase">Loading your reflection…</div>
      </div>
    );
  }

  if (error) {
    return <V3ResultsError error={error} assessmentId={assessmentId} />;
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="v3-results">
      <header className="px-5 sm:px-6 md:px-12 py-5 flex items-center justify-between">
        <span className="inline-block h-8 w-8 rounded-full" style={{ backgroundColor: "#0F1E47" }} aria-hidden />
        <Link to="/v3" className="text-xs uppercase tracking-[0.24em] text-[#606D71] hover:text-[#0F1E47]">Home</Link>
      </header>

      <main className="max-w-3xl mx-auto px-5 sm:px-6 md:px-12 pb-16">
        <div className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-4" data-testid="v3-results-eyebrow">
          Your reflection
        </div>

        <ShareCardSlots slots={shareCard?.slots ?? []} />
        <OnboardingBanner narrative={narrative} />
        <NarrativeBlocks narrative={narrative} />
        <DownloadSnapshotButton
          assessmentId={assessmentId}
          narrative={narrative}
        />
        <IntegrityFooter shareCard={shareCard} narrative={narrative} />
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
// First-run onboarding banner — shown whenever any block is pending.
// Explains that the reflection becomes richer as certified engines activate.
// NEVER invents copy about what those engines will say.
// ---------------------------------------------------------------------------
function OnboardingBanner({ narrative }) {
  if (!narrative) return null;
  const blocks = narrative.blocks ?? [];
  const pendingCount = blocks.filter((b) => b.prose === null || b.prose === undefined).length;
  const activeCount  = blocks.length - pendingCount;
  if (pendingCount === 0) return null;

  return (
    <section
      className="mt-6 rounded-xl border border-[#C6A052]/40 bg-[#FDF9EF] px-5 py-4"
      data-testid="v3-onboarding-banner"
    >
      <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#C6A052] mb-1">
        Reflection preview
      </div>
      <p className="text-sm text-[#0F1E47] leading-relaxed">
        This is an early view. {activeCount} of {blocks.length} sections are ready today.
        The remaining {pendingCount} — listed below as <span className="font-mono text-[11px]">Composing soon</span> —
        will fill in automatically as the underlying deterministic engines are certified.
        No copy is written until the engine behind it is live, so you&apos;ll only ever see verified output.
      </p>
    </section>
  );
}

// ---------------------------------------------------------------------------
// Download deterministic snapshot as PDF — uses ONLY currently rendered
// narrative blocks. No invented copy; no server round-trip; no API change.
// ---------------------------------------------------------------------------
function DownloadSnapshotButton({ assessmentId, narrative }) {
  const [busy, setBusy] = useState(false);
  if (!narrative) return null;

  const activeBlocks = (narrative.blocks ?? []).filter(
    (b) => b.prose !== null && b.prose !== undefined
  );
  const pendingBlocks = (narrative.blocks ?? []).filter(
    (b) => b.prose === null || b.prose === undefined
  );

  async function handleClick() {
    if (busy) return;
    setBusy(true);
    try {
      buildSnapshotPdf({ assessmentId, narrative, activeBlocks, pendingBlocks });
    } finally {
      setBusy(false);
    }
  }

  const disabled = busy || activeBlocks.length === 0;

  return (
    <div className="mt-8 flex justify-end" data-testid="v3-snapshot-download-wrap">
      <button
        type="button"
        onClick={handleClick}
        disabled={disabled}
        data-testid="v3-snapshot-download-btn"
        className={
          "inline-flex items-center gap-2 rounded-lg border px-4 py-2 text-xs uppercase tracking-[0.22em] font-bold " +
          (disabled
            ? "border-[#D8D6D0] text-[#A1A39D] cursor-not-allowed"
            : "border-[#0F1E47] text-[#0F1E47] hover:bg-[#0F1E47] hover:text-white transition-colors")
        }
      >
        {busy ? "Preparing…" : "Download snapshot"}
      </button>
    </div>
  );
}

function buildSnapshotPdf({ assessmentId, narrative, activeBlocks, pendingBlocks }) {
  const pdf = new jsPDF({ unit: "pt", format: "a4" });
  const pageW = pdf.internal.pageSize.getWidth();
  const pageH = pdf.internal.pageSize.getHeight();
  const margin = 48;
  const contentW = pageW - margin * 2;

  // Header band
  pdf.setFillColor(15, 30, 71);
  pdf.rect(0, 0, pageW, 96, "F");
  pdf.setTextColor(255, 255, 255);
  pdf.setFont("helvetica", "bold");
  pdf.setFontSize(18);
  pdf.text("Your Reflection", margin, 46);
  pdf.setFont("helvetica", "normal");
  pdf.setFontSize(10);
  pdf.text("Financial Fitness Quotient — deterministic snapshot", margin, 66);
  pdf.setTextColor(198, 160, 82);
  pdf.text(new Date().toLocaleDateString(), pageW - margin, 66, { align: "right" });

  // Meta band
  pdf.setTextColor(96, 109, 113);
  pdf.setFontSize(8);
  pdf.setFont("helvetica", "normal");
  const shaShort = (narrative.canonical_outputs_hash || "").slice(0, 12);
  const meta = `AINC ${narrative.ainc_engine_version} · Runtime ${narrative.runtime_hash_version} · SHA ${shaShort} · Assessment ${assessmentId.slice(0, 12)}`;
  pdf.text(meta, margin, 116);

  // Body
  let y = 148;
  pdf.setTextColor(15, 30, 71);

  for (const b of activeBlocks) {
    if (y > pageH - 96) {
      pdf.addPage();
      y = margin;
    }
    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(9);
    pdf.setTextColor(161, 163, 157);
    pdf.text((BLOCK_TITLES[b.block_key] ?? b.block_key).toUpperCase(), margin, y);
    y += 14;
    pdf.setFont("helvetica", "normal");
    pdf.setFontSize(11);
    pdf.setTextColor(15, 30, 71);
    const lines = pdf.splitTextToSize(b.prose, contentW);
    pdf.text(lines, margin, y);
    y += lines.length * 14 + 14;
  }

  // Pending footer — no invented copy, just a truthful list of what's not yet live.
  if (pendingBlocks.length > 0) {
    if (y > pageH - 120) {
      pdf.addPage();
      y = margin;
    }
    y += 8;
    pdf.setDrawColor(216, 214, 208);
    pdf.line(margin, y, pageW - margin, y);
    y += 20;
    pdf.setFont("helvetica", "bold");
    pdf.setFontSize(9);
    pdf.setTextColor(161, 163, 157);
    pdf.text("COMPOSING SOON", margin, y);
    y += 16;
    pdf.setFont("helvetica", "normal");
    pdf.setFontSize(9);
    for (const b of pendingBlocks) {
      const title = BLOCK_TITLES[b.block_key] ?? b.block_key;
      pdf.setTextColor(15, 30, 71);
      pdf.text(title, margin, y);
      pdf.setTextColor(161, 163, 157);
      pdf.text(b.pending_reason || "pending", pageW - margin, y, { align: "right" });
      y += 14;
    }
  }

  // Bottom disclosure
  pdf.setFontSize(7);
  pdf.setTextColor(161, 163, 157);
  pdf.text(
    "Every line above was produced by a certified deterministic engine. No AI-generated prose has been added.",
    margin,
    pageH - 24
  );

  pdf.save(`ffq-reflection-${assessmentId.slice(0, 12)}.pdf`);
}

// ---------------------------------------------------------------------------
// Share-card slots — identity-first layout, fail-closed on null values.
// ---------------------------------------------------------------------------
function ShareCardSlots({ slots }) {
  if (!slots?.length) return null;

  return (
    <section className="mt-6" data-testid="v3-share-card">
      <div className="grid gap-4">
        {slots.map((slot, idx) => (
          <Slot key={slot.key} slot={slot} isHero={idx === 0} />
        ))}
      </div>
    </section>
  );
}

function Slot({ slot, isHero }) {
  const isPending = slot.value === null;
  return (
    <div
      data-testid={`v3-slot-${slot.key}`}
      data-pending={isPending ? "true" : "false"}
      className={
        "rounded-xl border bg-white px-5 py-4 overflow-hidden " +
        (isHero
          ? "border-[#0F1E47] shadow-sm"
          : "border-[#D8D6D0]")
      }
    >
      <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D]">
        {slot.label}
      </div>
      {isPending ? (
        <PendingMark reason={slot.pending_reason} testidSuffix={slot.key} />
      ) : (
        <div
          className={isHero ? "mt-2 font-display font-black text-[#0F1E47] text-2xl md:text-3xl tracking-tight" : "mt-2 font-display font-bold text-[#0F1E47] text-lg"}
          data-testid={`v3-slot-value-${slot.key}`}
        >
          {renderSlotValue(slot.value)}
        </div>
      )}
    </div>
  );
}

function renderSlotValue(value) {
  if (value === null || value === undefined) return null;
  if (typeof value === "string" || typeof value === "number") return String(value);
  // For object outputs (e.g. pillar_scores), render a compact JSON until
  // AINC verbalises them. NEVER invent prose client-side.
  // Wrap in overflow-x-auto so wide JSON does not break mobile layout.
  return (
    <div className="overflow-x-auto max-w-full">
      <code className="text-xs font-mono text-[#606D71] whitespace-pre-wrap break-all">
        {JSON.stringify(value)}
      </code>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Narrative blocks — fail-closed on null prose.
// ---------------------------------------------------------------------------
// Human-readable titles per block_key. The block_key vocabulary is a
// backend governance contract (see backend/v3/services/ainc_renderer.py
// BLOCK_SPECS). Keep this table in sync with new block_keys as they land.
const BLOCK_TITLES = {
  overall_score:         "Overall score",
  opening_identity:      "Financial identity",
  financial_age:         "Financial age",
  age_confidence:        "Age confidence",
  pillar_strengths:      "Pillar strengths",
  behavioural_readiness: "Behavioural readiness",
  primary_fln:           "Primary reflection",
  growth_edges:          "Growth edges",
};

function titleForBlock(block_key) {
  return BLOCK_TITLES[block_key] ?? block_key;
}

function NarrativeBlocks({ narrative }) {
  if (!narrative) return null;
  const blocks = narrative.blocks ?? [];
  if (!blocks.length) return null;

  const activeBlocks  = blocks.filter((b) => b.prose !== null && b.prose !== undefined);
  const pendingBlocks = blocks.filter((b) => b.prose === null || b.prose === undefined);

  return (
    <section className="mt-12" data-testid="v3-narrative">
      <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D] mb-3">
        Narrative
      </div>

      {/* Active blocks — every prose string comes from the deterministic
          AINC renderer. Never edited or interpolated client-side. */}
      {activeBlocks.length > 0 && (
        <div
          className="rounded-xl border border-[#D8D6D0] bg-white px-5 py-5 space-y-5"
          data-testid="v3-narrative-active"
        >
          {activeBlocks.map((b) => (
            <div
              key={b.block_key}
              data-testid={`v3-narrative-block-${b.block_key}`}
              data-pending="false"
            >
              <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D] mb-1">
                {titleForBlock(b.block_key)}
              </div>
              <p
                className="text-[#0F1E47] leading-relaxed"
                data-testid={`v3-narrative-prose-${b.block_key}`}
              >
                {b.prose}
              </p>
            </div>
          ))}
        </div>
      )}

      {/* Pending blocks — surfaced honestly with their pending_artifact:*
          reason. UI NEVER substitutes prose for these. */}
      {pendingBlocks.length > 0 && (
        <div
          className="mt-4 rounded-xl border border-dashed border-[#D8D6D0] bg-white/60 px-5 py-5"
          data-testid="v3-narrative-pending"
        >
          <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D] mb-3">
            Composing soon
          </div>
          <ul className="space-y-2">
            {pendingBlocks.map((b) => (
              <li
                key={b.block_key}
                data-testid={`v3-narrative-block-${b.block_key}`}
                data-pending="true"
                className="flex items-baseline justify-between gap-4"
              >
                <span className="text-sm text-[#0F1E47] font-medium">
                  {titleForBlock(b.block_key)}
                </span>
                <span
                  className="text-[10px] uppercase tracking-[0.22em] text-[#A1A39D] font-mono normal-case tracking-normal min-w-0 break-all text-right"
                  data-testid={`v3-narrative-pending-reason-${b.block_key}`}
                  aria-label={`This section is composing soon; awaiting the ${b.pending_reason?.replace(/^pending_artifact:/, "").replace(/\.json$/, "").replace(/_/g, " ")} engine`}
                >
                  {b.pending_reason ?? "pending"}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}

      {/* Fully-pending state (no active blocks at all) — surface the
          top-level executable=false diagnostic for AINC. */}
      {activeBlocks.length === 0 && narrative.executable === false && (
        <div
          className="mt-2 text-xs uppercase tracking-[0.22em] text-[#A1A39D]"
          data-testid="v3-narrative-fully-pending-reason"
        >
          {narrative.reason ?? "pending"}
        </div>
      )}
    </section>
  );
}

// ---------------------------------------------------------------------------
// PendingMark — the ONLY way to surface a null canonical_output. Never
// substitutes content, only labels the absence.
// ---------------------------------------------------------------------------
function PendingMark({ reason, testidSuffix }) {
  return (
    <div
      data-testid={`v3-pending-${testidSuffix}`}
      className="mt-2 flex items-center gap-2"
    >
      <span className="inline-block h-1.5 w-1.5 rounded-full bg-[#C6A052]" aria-hidden />
      <span className="text-xs uppercase tracking-[0.22em] text-[#A1A39D]">
        {labelForReason(reason)}
      </span>
    </div>
  );
}

function labelForReason(reason) {
  if (!reason) return "Pending";
  if (reason === "not_yet_persisted") return "Pending";
  if (reason.startsWith("pending_artifact:")) return "Composing soon";
  if (reason.startsWith("dependency_unmet:")) return "Awaiting upstream";
  return "Pending";
}

// ---------------------------------------------------------------------------
// Integrity footer — surfaces the trust envelope. Small, non-decorative.
// ---------------------------------------------------------------------------
function IntegrityFooter({ shareCard, narrative }) {
  const coh = shareCard?.canonical_outputs_hash;
  const rhv = shareCard?.runtime_hash_version;
  const aincV = narrative?.ainc_engine_version;
  if (!coh) return null;

  return (
    <footer className="mt-16 pt-6 border-t border-[#D8D6D0] text-[10px] uppercase tracking-[0.22em] text-[#A1A39D] flex flex-wrap gap-x-6 gap-y-1" data-testid="v3-integrity-footer">
      <div>
        <span className="font-bold text-[#606D71]">SHA</span>{" "}
        <code className="font-mono normal-case tracking-normal" data-testid="v3-integrity-coh">
          {coh.slice(0, 12)}…
        </code>
      </div>
      <div>
        <span className="font-bold text-[#606D71]">Runtime</span>{" "}
        <span data-testid="v3-integrity-rhv">v{rhv}</span>
      </div>
      <div>
        <span className="font-bold text-[#606D71]">AINC</span>{" "}
        <span data-testid="v3-integrity-ainc">{aincV ?? "unknown"}</span>
      </div>
    </footer>
  );
}

// ---------------------------------------------------------------------------
// Error UI — fail-closed surfacing of backend integrity diagnostics.
// ---------------------------------------------------------------------------
function V3ResultsError({ error, assessmentId }) {
  const msg = errorMessage(error);
  return (
    <div className="min-h-screen bg-[#F9F8F6] flex items-center justify-center px-5" data-testid="v3-results-error">
      <div className="max-w-md text-center">
        <div className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-3">
          Unable to render reflection
        </div>
        <h1 className="font-display font-black text-[#0F1E47] text-2xl md:text-3xl mb-4" data-testid="v3-results-error-heading">
          {msg.title}
        </h1>
        <p className="text-sm text-[#606D71] mb-6" data-testid="v3-results-error-body">{msg.body}</p>
        <div className="text-xs text-[#A1A39D] mb-1">
          Assessment <code className="font-mono">{assessmentId?.slice(0, 8)}…</code>
        </div>
        {error.code && (
          <div className="text-xs text-[#A1A39D]" data-testid="v3-results-error-code">
            Code: <code className="font-mono">{error.code}</code>
          </div>
        )}
        <div className="mt-8">
          <Link
            to="/v3"
            className="inline-flex items-center justify-center rounded-full border-2 border-[#0F1E47] text-[#0F1E47] px-8 py-3 font-bold tracking-wide hover:bg-[#0F1E47] hover:text-[#F9F8F6] transition-colors"
            data-testid="v3-results-error-home"
          >
            Back home
          </Link>
        </div>
      </div>
    </div>
  );
}

function errorMessage(error) {
  switch (error.code) {
    case "pre_hash_infrastructure_row":
      return {
        title: "This reflection predates our integrity envelope.",
        body: "Your assessment was completed before content-addressable integrity was introduced. Re-finalising will upgrade it.",
      };
    case "canonical_outputs_integrity_violation":
      return {
        title: "Integrity check failed.",
        body: "The stored reflection has been altered since it was committed. We won't display partial or untrusted content.",
      };
    case "runtime_hash_version_unsupported":
      return {
        title: "This runtime can't verify the stored recipe.",
        body: "The reflection was produced under a recipe version this build doesn't recognise. Please retry or contact support.",
      };
    case "no_pipeline_run_for_assessment":
      return {
        title: "No reflection found yet.",
        body: "Finalise your assessment first, then return here.",
      };
    default:
      return {
        title: "Something went wrong.",
        body: error?.raw?.detail ?? "We couldn't load your reflection. Please try again.",
      };
  }
}
