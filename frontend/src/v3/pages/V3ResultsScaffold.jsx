import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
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
        <NarrativeBlocks narrative={narrative} />
        <IntegrityFooter shareCard={shareCard} narrative={narrative} />
      </main>
    </div>
  );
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
        "rounded-xl border bg-white px-5 py-4 " +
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
  return <code className="text-xs font-mono text-[#606D71] break-all">{JSON.stringify(value)}</code>;
}

// ---------------------------------------------------------------------------
// Narrative blocks — fail-closed on null prose.
// ---------------------------------------------------------------------------
function NarrativeBlocks({ narrative }) {
  if (!narrative) return null;
  const blocks = narrative.blocks ?? [];

  return (
    <section className="mt-12" data-testid="v3-narrative">
      <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D] mb-3">
        Narrative
      </div>
      <div className="rounded-xl border border-dashed border-[#D8D6D0] bg-white/60 px-5 py-6">
        {narrative.executable === false ? (
          <div data-testid="v3-narrative-pending" className="text-sm text-[#606D71]">
            <div className="font-display font-bold text-[#0F1E47] mb-2">
              Narrative composing soon.
            </div>
            <div className="text-xs uppercase tracking-[0.22em] text-[#A1A39D] mb-3">
              {narrative.reason ?? "pending"}
            </div>
            <ul className="space-y-1.5">
              {blocks.map((b) => (
                <li key={b.block_key} data-testid={`v3-narrative-block-${b.block_key}`} className="text-xs text-[#606D71]">
                  <span className="font-bold text-[#0F1E47]">{b.block_key}</span>
                  {" — "}
                  <span className="text-[#A1A39D]">{b.pending_reason}</span>
                </li>
              ))}
            </ul>
          </div>
        ) : (
          <div className="space-y-4">
            {blocks.map((b) => (
              <div key={b.block_key} data-testid={`v3-narrative-block-${b.block_key}`}>
                {b.prose ? (
                  <p className="text-[#0F1E47] leading-relaxed">{b.prose}</p>
                ) : (
                  <PendingMark reason={b.pending_reason} testidSuffix={b.block_key} />
                )}
              </div>
            ))}
          </div>
        )}
      </div>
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
