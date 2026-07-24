import { useEffect, useState } from "react";
import { useParams, Link } from "react-router-dom";
import { fetchShareCard, fetchNarrative, createShareLink } from "../lib/v3api";
import { trackEvent, markVisitAndDetectReturn } from "../lib/v3analytics";
import {
  ShareCardSlots,
  OnboardingBanner,
  NarrativeBlocks,
  DownloadSnapshotButton,
  IntegrityFooter,
} from "../components/V3Reflection";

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
          trackEvent("results_viewed", { assessmentId });
          markVisitAndDetectReturn(assessmentId);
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

        <ResultsActionRow assessmentId={assessmentId} narrative={narrative} />

        <IntegrityFooter shareCard={shareCard} narrative={narrative} />
      </main>
    </div>
  );
}

// ---------------------------------------------------------------------------
// Action row — download snapshot + share with advisor.
// ---------------------------------------------------------------------------
function ResultsActionRow({ assessmentId, narrative }) {
  const [shareOpen, setShareOpen] = useState(false);
  return (
    <>
      <div className="mt-8 flex flex-wrap justify-end gap-3 items-center" data-testid="v3-results-action-row">
        <button
          type="button"
          onClick={() => setShareOpen(true)}
          data-testid="v3-share-with-advisor-btn"
          className="inline-flex items-center gap-2 rounded-lg border border-[#C6A052] text-[#0F1E47] px-4 py-2 text-xs uppercase tracking-[0.22em] font-bold hover:bg-[#C6A052] hover:text-white transition-colors"
        >
          Send to my advisor
        </button>
        <DownloadSnapshotButton
          identifier={assessmentId}
          narrative={narrative}
        />
      </div>
      {shareOpen && (
        <ShareWithAdvisorModal
          assessmentId={assessmentId}
          onClose={() => setShareOpen(false)}
        />
      )}
    </>
  );
}

// ---------------------------------------------------------------------------
// Share-with-advisor modal — mint a share-link + copy-to-clipboard.
// ---------------------------------------------------------------------------
function ShareWithAdvisorModal({ assessmentId, onClose }) {
  const [mode, setMode] = useState("advisor");
  const [expiryDays, setExpiryDays] = useState(30);
  const [busy, setBusy] = useState(false);
  const [minted, setMinted] = useState(null); // { share_token, share_path, expires_at, mode }
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState(null);

  async function handleMint() {
    if (busy) return;
    setBusy(true);
    setError(null);
    try {
      const out = await createShareLink(assessmentId, { mode, expiry_days: expiryDays });
      setMinted(out);
      trackEvent("advisor_link_created", {
        assessmentId,
        meta: { mode, expiry_days: expiryDays },
      });
    } catch (e) {
      const detail = e?.response?.data?.detail;
      setError(typeof detail === "object" ? detail?.code : (detail ?? "share_link_error"));
    } finally {
      setBusy(false);
    }
  }

  // The shareable URL points at the backend preview bridge so social/messenger
  // scrapers (WhatsApp, Slack, LinkedIn, Twitter, iMessage, Teams) get proper
  // OG tags — humans get an instant client-side redirect to the React app.
  const shareUrl = (m) => `${process.env.REACT_APP_BACKEND_URL}/api/v3/share/${m.share_token}/preview`;

  async function handleCopy() {
    if (!minted) return;
    try {
      await navigator.clipboard.writeText(shareUrl(minted));
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch (_e) {
      setCopied(false);
    }
  }

  const url = minted ? shareUrl(minted) : "";

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 px-5"
      data-testid="v3-share-modal"
      role="dialog"
      aria-modal="true"
      onClick={onClose}
    >
      <div
        className="w-full max-w-md rounded-2xl bg-[#F9F8F6] border border-[#D8D6D0] shadow-lg p-6"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between">
          <div>
            <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#C6A052]">
              A quiet handoff
            </div>
            <h2 className="font-display font-black text-[#0F1E47] text-xl mt-1">
              Send this to your advisor
            </h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close share dialog"
            data-testid="v3-share-modal-close"
            className="text-[#606D71] hover:text-[#0F1E47] text-xl leading-none"
          >
            ×
          </button>
        </div>

        {!minted && (
          <>
            <p className="text-sm text-[#606D71] leading-relaxed mt-4">
              We&apos;ll make a private, read-only link. Your advisor sees the same
              reflection you&apos;re looking at now — nothing raw, nothing generic.
            </p>

            <div className="mt-5">
              <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D] mb-2">
                Who&apos;s this for?
              </div>
              <div className="flex gap-2">
                <ModeChoice value="advisor" active={mode === "advisor"} onClick={() => setMode("advisor")}>
                  I want my advisor to see this
                </ModeChoice>
                <ModeChoice value="client" active={mode === "client"} onClick={() => setMode("client")}>
                  I&apos;m sending this to my client
                </ModeChoice>
              </div>
            </div>

            <div className="mt-5">
              <div className="text-[10px] uppercase tracking-[0.24em] font-bold text-[#A1A39D] mb-2">
                Link stays open for
              </div>
              <div className="flex gap-2">
                {[7, 30, 90].map((d) => (
                  <button
                    key={d}
                    type="button"
                    data-testid={`v3-share-expiry-${d}`}
                    onClick={() => setExpiryDays(d)}
                    className={
                      "rounded-lg px-3 py-1.5 text-xs uppercase tracking-[0.2em] font-bold border transition-colors " +
                      (expiryDays === d
                        ? "border-[#0F1E47] bg-[#0F1E47] text-white"
                        : "border-[#D8D6D0] text-[#606D71] hover:border-[#0F1E47] hover:text-[#0F1E47]")
                    }
                  >
                    {d === 7 ? "A week" : d === 30 ? "A month" : "Three months"}
                  </button>
                ))}
              </div>
            </div>

            {error && (
              <div
                data-testid="v3-share-modal-error"
                className="mt-4 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-700"
              >
                We couldn&apos;t create the link just now: {error}
              </div>
            )}

            <div className="mt-6 flex justify-end gap-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg border border-[#D8D6D0] px-4 py-2 text-xs uppercase tracking-[0.22em] text-[#606D71] hover:border-[#0F1E47] hover:text-[#0F1E47]"
              >
                Not now
              </button>
              <button
                type="button"
                onClick={handleMint}
                disabled={busy}
                data-testid="v3-share-modal-mint-btn"
                className={
                  "rounded-lg px-4 py-2 text-xs uppercase tracking-[0.22em] font-bold border " +
                  (busy
                    ? "border-[#D8D6D0] text-[#A1A39D] cursor-not-allowed"
                    : "border-[#0F1E47] bg-[#0F1E47] text-white hover:bg-[#1a2e5e]")
                }
              >
                {busy ? "Preparing your link…" : "Create the link"}
              </button>
            </div>
          </>
        )}

        {minted && (
          <>
            <p className="text-sm text-[#606D71] leading-relaxed mt-4">
              Copy the link and send it however you like — WhatsApp, email, iMessage, wherever feels right.
              {minted.expires_at && (
                <> It quietly expires <span className="text-[#0F1E47] font-medium">{formatIsoDate(minted.expires_at)}</span>.</>
              )}
            </p>
            <div className="mt-4 rounded-lg border border-[#D8D6D0] bg-white px-3 py-2 overflow-hidden">
              <code
                className="text-xs font-mono text-[#0F1E47] break-all"
                data-testid="v3-share-modal-url"
              >
                {url}
              </code>
            </div>
            <div className="mt-4 flex justify-end gap-2">
              <button
                type="button"
                onClick={onClose}
                className="rounded-lg border border-[#D8D6D0] px-4 py-2 text-xs uppercase tracking-[0.22em] text-[#606D71] hover:border-[#0F1E47] hover:text-[#0F1E47]"
              >
                All done
              </button>
              <button
                type="button"
                onClick={handleCopy}
                data-testid="v3-share-modal-copy-btn"
                className="rounded-lg border border-[#0F1E47] bg-[#0F1E47] text-white px-4 py-2 text-xs uppercase tracking-[0.22em] font-bold hover:bg-[#1a2e5e]"
              >
                {copied ? "Copied — good to go" : "Copy the link"}
              </button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}

function ModeChoice({ active, onClick, children, value }) {
  return (
    <button
      type="button"
      onClick={onClick}
      data-testid={`v3-share-mode-${value}`}
      className={
        "flex-1 rounded-lg border px-3 py-2 text-xs text-left leading-snug transition-colors " +
        (active
          ? "border-[#0F1E47] bg-[#0F1E47]/5 text-[#0F1E47] font-semibold"
          : "border-[#D8D6D0] text-[#606D71] hover:border-[#0F1E47]")
      }
    >
      {children}
    </button>
  );
}

function formatIsoDate(iso) {
  try {
    return new Date(iso).toLocaleDateString();
  } catch (_e) {
    return iso;
  }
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
