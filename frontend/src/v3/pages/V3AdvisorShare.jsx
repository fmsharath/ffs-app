import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import {
  fetchShareCardByToken,
  fetchNarrativeByToken,
  fetchShareLinkMeta,
} from "../lib/v3api";
import { trackEvent } from "../lib/v3analytics";
import {
  ShareCardSlots,
  OnboardingBanner,
  NarrativeBlocks,
  DownloadSnapshotButton,
  IntegrityFooter,
} from "../components/V3Reflection";

/**
 * V3AdvisorShare — token-scoped read-only view.
 *
 * Route: /v3/share/:shareToken
 *
 * Governance: identical to V3ResultsScaffold. All truth comes from the
 * server-side `verify_pipeline_run_or_fail` pipeline; nothing is invented
 * client-side.
 *
 * Chrome differences vs. owner view:
 * - "Advisor handoff" ribbon at top.
 * - Onboarding banner is worded for advisor / client mode (per token).
 * - Snapshot download PDF filename prefixed accordingly.
 * - Never surfaces the underlying assessment_id.
 */
export default function V3AdvisorShare() {
  const { shareToken } = useParams();
  const [meta, setMeta] = useState(null);
  const [shareCard, setShareCard] = useState(null);
  const [narrative, setNarrative] = useState(null);
  const [error, setError] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let cancelled = false;
    async function load() {
      try {
        // Meta first — cheap; fails fast if the token is bad.
        const m = await fetchShareLinkMeta(shareToken);
        if (cancelled) return;
        setMeta(m);
        trackEvent("advisor_link_opened", { meta: { mode: m?.mode ?? "unknown" } });
        const [sc, nr] = await Promise.all([
          fetchShareCardByToken(shareToken),
          fetchNarrativeByToken(shareToken),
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
  }, [shareToken]);

  if (loading) {
    return (
      <div
        className="min-h-screen bg-[#F9F8F6] flex items-center justify-center"
        data-testid="v3-share-loading"
      >
        <div className="text-[#606D71] text-sm tracking-wider uppercase">
          Loading shared reflection…
        </div>
      </div>
    );
  }

  if (error) {
    return <V3ShareError error={error} />;
  }

  const bannerMode = meta?.mode === "client" ? "client" : "advisor";

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="v3-share-view">
      <header className="px-5 sm:px-6 md:px-12 py-5 flex items-center justify-between">
        <span
          className="inline-block h-8 w-8 rounded-full"
          style={{ backgroundColor: "#0F1E47" }}
          aria-hidden
        />
        <Link
          to="/v3"
          className="text-xs uppercase tracking-[0.24em] text-[#606D71] hover:text-[#0F1E47]"
        >
          Home
        </Link>
      </header>

      <main className="max-w-3xl mx-auto px-5 sm:px-6 md:px-12 pb-16">
        <AdvisorRibbon meta={meta} />

        <div
          className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-4 mt-6"
          data-testid="v3-share-eyebrow"
        >
          {bannerMode === "advisor" ? "Your client's reflection" : "Your reflection"}
        </div>

        <ShareCardSlots slots={shareCard?.slots ?? []} />
        <OnboardingBanner narrative={narrative} mode={bannerMode} />
        <NarrativeBlocks narrative={narrative} />

        <DownloadSnapshotButton
          identifier={shareToken}
          narrative={narrative}
          filenamePrefix={bannerMode === "advisor" ? "ffq-advisor-snapshot" : "ffq-client-snapshot"}
          label={bannerMode === "advisor" ? "Download advisor snapshot" : "Download snapshot"}
        />

        <IntegrityFooter shareCard={shareCard} narrative={narrative} />
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Advisor / client ribbon — small, top-of-page context signal.
// ---------------------------------------------------------------------------
function AdvisorRibbon({ meta }) {
  if (!meta) return null;
  const mode = meta.mode === "client" ? "client" : "advisor";
  const label = mode === "advisor" ? "Shared with you by your client" : "Sent to you by your advisor";
  const expiryLabel = meta.expires_at
    ? `Available until ${new Date(meta.expires_at).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}`
    : "Available anytime";
  return (
    <section
      data-testid="v3-advisor-ribbon"
      data-mode={mode}
      className="rounded-xl border border-[#0F1E47]/25 bg-[#0F1E47]/[0.03] px-5 py-3 flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1"
    >
      <div className="text-[10px] uppercase tracking-[0.28em] font-bold text-[#0F1E47]">
        {label}
      </div>
      <div
        className="text-[10px] uppercase tracking-[0.24em] text-[#606D71]"
        data-testid="v3-advisor-ribbon-expiry"
      >
        {expiryLabel}
      </div>
    </section>
  );
}

// ---------------------------------------------------------------------------
// Error UI — fail-closed surfacing of share-link diagnostics.
// ---------------------------------------------------------------------------
function V3ShareError({ error }) {
  const msg = shareErrorMessage(error);
  return (
    <div
      className="min-h-screen bg-[#F9F8F6] flex items-center justify-center px-5"
      data-testid="v3-share-error"
    >
      <div className="max-w-md text-center">
        <div className="text-[11px] uppercase tracking-[0.28em] font-bold text-[#C6A052] mb-3">
          This link isn&apos;t open right now
        </div>
        <h1
          className="font-display font-black text-[#0F1E47] text-2xl md:text-3xl mb-4"
          data-testid="v3-share-error-heading"
        >
          {msg.title}
        </h1>
        <p className="text-sm text-[#606D71] mb-6" data-testid="v3-share-error-body">
          {msg.body}
        </p>
        {error.code && (
          <div
            className="text-xs text-[#A1A39D]"
            data-testid="v3-share-error-code"
          >
            Code: <code className="font-mono">{error.code}</code>
          </div>
        )}
        <div className="mt-8">
          <Link
            to="/v3"
            className="inline-flex items-center justify-center rounded-full border-2 border-[#0F1E47] text-[#0F1E47] px-8 py-3 font-bold tracking-wide hover:bg-[#0F1E47] hover:text-[#F9F8F6] transition-colors"
            data-testid="v3-share-error-home"
          >
            Take me home
          </Link>
        </div>
      </div>
    </div>
  );
}

function shareErrorMessage(error) {
  switch (error.code) {
    case "share_link_not_found":
      return {
        title: "We couldn't find this link.",
        body: "The link may have been mistyped, or it was never generated. Ask the person who sent it to double-check and share it again.",
      };
    case "share_link_revoked":
      return {
        title: "This link has been closed.",
        body: "The owner has pulled it back. Please ask them for a fresh link if you still need to view the reflection.",
      };
    case "share_link_expired":
      return {
        title: "This link has quietly expired.",
        body: "Share links have a lifetime for privacy. A quick note to the person who sent it will get you a new one.",
      };
    case "canonical_outputs_integrity_violation":
      return {
        title: "We can't verify this reflection right now.",
        body: "Something about the stored reflection doesn't match its signature. We won't show partial or untrusted content — please try again later or get in touch.",
      };
    case "no_pipeline_run_for_assessment":
      return {
        title: "The reflection behind this link isn't ready yet.",
        body: "The underlying assessment hasn't been finalised. Please try again in a moment.",
      };
    default:
      return {
        title: "Something went wrong.",
        body: error?.raw?.detail ?? "We couldn't load this reflection. Please try again in a moment.",
      };
  }
}
