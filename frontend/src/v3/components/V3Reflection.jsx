/**
 * V3Reflection — shared deterministic rendering primitives.
 *
 * Used by both:
 * - V3ResultsScaffold (owner-facing, at /v3/results/:assessmentId)
 * - V3AdvisorShare    (handoff-facing, at /v3/share/:shareToken)
 *
 * GOVERNANCE — identical rules regardless of caller:
 * 1. Every slot value === null + pending_reason → render "Pending" state.
 *    NEVER substitute placeholder copy.
 * 2. Every narrative block prose === null → render "Composing soon" state.
 *    NEVER substitute prose.
 * 3. Integrity envelope is surfaced as a trust signal — small, footer-level.
 * 4. AINC engine version and canonical_outputs_hash MUST be reflected.
 */
import { useState } from "react";
import jsPDF from "jspdf";

// Human-readable titles per block_key. Contract with backend's
// services/ainc_renderer.py::BLOCK_SPECS. Keep in sync.
export const BLOCK_TITLES = {
  overall_score:         "Overall score",
  opening_identity:      "Financial identity",
  financial_age:         "Financial age",
  age_confidence:        "Age confidence",
  pillar_strengths:      "Pillar strengths",
  behavioural_readiness: "Behavioural readiness",
  primary_fln:           "Primary reflection",
  growth_edges:          "Growth edges",
};

export function titleForBlock(block_key) {
  return BLOCK_TITLES[block_key] ?? block_key;
}

// ---------------------------------------------------------------------------
// Onboarding banner — surfaced whenever ≥1 block is still pending.
// Owner-facing default copy; handoff-facing copy overridden by `mode`.
// ---------------------------------------------------------------------------
export function OnboardingBanner({ narrative, mode = "owner" }) {
  if (!narrative) return null;
  const blocks = narrative.blocks ?? [];
  const pendingCount = blocks.filter((b) => b.prose === null || b.prose === undefined).length;
  const activeCount  = blocks.length - pendingCount;
  if (pendingCount === 0) return null;

  const body =
    mode === "advisor"
      ? (
        <>
          Your client wanted you to see this. {activeCount} of {blocks.length} sections
          are ready to read today; the remaining {pendingCount} arrive as each
          underlying engine is signed off. Every line here comes from a
          deterministic model — nothing is written by AI.
        </>
      )
      : mode === "client"
      ? (
        <>
          Your advisor sent this over for you to look through. {activeCount} of {blocks.length} sections
          are ready today; the rest fill in quietly as their engines are certified.
          Everything you read here comes from a deterministic model — no AI-written prose.
        </>
      )
      : (
        <>
          This is a first look. {activeCount} of {blocks.length} sections are ready today;
          the remaining {pendingCount} will fill in on their own as each underlying
          engine is certified. Nothing on this page is written by AI —
          every line comes from a deterministic model, so you&apos;ll only ever
          see something we can stand behind.
        </>
      );

  return (
    <section
      className="mt-6 rounded-xl border border-[#C6A052]/40 bg-[#FDF9EF] px-5 py-4"
      data-testid="v3-onboarding-banner"
    >
      <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#C6A052] mb-1">
        {mode === "advisor" ? "Shared with you" : mode === "client" ? "From your advisor" : "Early view"}
      </div>
      <p className="text-sm text-[#0F1E47] leading-relaxed">{body}</p>
    </section>
  );
}

// ---------------------------------------------------------------------------
// Download deterministic snapshot as PDF — uses ONLY currently rendered
// narrative blocks. No invented copy; no server round-trip; no API change.
// ---------------------------------------------------------------------------
export function DownloadSnapshotButton({ identifier, narrative, filenamePrefix = "ffq-reflection", label = "Download snapshot" }) {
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
      buildSnapshotPdf({ identifier, narrative, activeBlocks, pendingBlocks, filenamePrefix });
      // Fire-and-forget analytics; safe to no-op if fetch fails.
      try {
        const { trackEvent } = await import("../lib/v3analytics");
        trackEvent("pdf_downloaded", { meta: { blocks_active: activeBlocks.length } });
      } catch (_e) { /* ignore */ }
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
        {busy ? "Preparing…" : label}
      </button>
    </div>
  );
}

function buildSnapshotPdf({ identifier, narrative, activeBlocks, pendingBlocks, filenamePrefix }) {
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
  const idShort  = (identifier || "").slice(0, 12);
  const meta = `AINC ${narrative.ainc_engine_version} · Runtime ${narrative.runtime_hash_version} · SHA ${shaShort} · Ref ${idShort}`;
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

  pdf.save(`${filenamePrefix}-${idShort}.pdf`);
}

// ---------------------------------------------------------------------------
// Share-card slots — identity-first layout, fail-closed on null values.
// ---------------------------------------------------------------------------
export function ShareCardSlots({ slots }) {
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
export function NarrativeBlocks({ narrative }) {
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
                  className="text-[10px] font-mono text-[#A1A39D] min-w-0 break-all text-right"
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
export function IntegrityFooter({ shareCard, narrative }) {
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
