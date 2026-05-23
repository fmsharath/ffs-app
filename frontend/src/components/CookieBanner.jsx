import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Cookie, X } from "lucide-react";

const KEY = "ffq_cookie_consent_v1";

export default function CookieBanner() {
  const [show, setShow] = useState(false);

  useEffect(() => {
    if (typeof window === "undefined") return;
    if (!localStorage.getItem(KEY)) setShow(true);
  }, []);

  function accept() {
    localStorage.setItem(KEY, JSON.stringify({ accepted: true, at: new Date().toISOString() }));
    setShow(false);
  }
  function reject() {
    localStorage.setItem(KEY, JSON.stringify({ accepted: false, at: new Date().toISOString() }));
    setShow(false);
  }

  if (!show) return null;
  return (
    <div
      className="fixed bottom-3 left-3 right-3 md:left-auto md:right-6 md:bottom-6 md:max-w-md z-50 rounded-2xl bg-[#0A1A35] text-[#F9F8F6] p-5 shadow-2xl border border-[#0A1A35]"
      data-testid="cookie-banner"
    >
      <div className="flex items-start gap-3">
        <Cookie className="h-5 w-5 mt-0.5 text-[#0A1A35] shrink-0" strokeWidth={1.8} />
        <div className="flex-1 text-sm">
          <div className="font-bold mb-1">We respect your privacy</div>
          <p className="text-[#EFECE5]/85 text-xs leading-relaxed">
            We use essential cookies to remember your progress and analyse anonymous usage to improve the test. We comply with India's DPDP Act 2023 and the EU GDPR. Read our{" "}
            <Link to="/privacy" className="underline hover:text-[#0A1A35]">Privacy Policy</Link>.
          </p>
          <div className="mt-3 flex gap-2">
            <button
              onClick={accept}
              data-testid="cookie-accept"
              className="rounded-full bg-[#F5C518] text-[#0A1A35] px-4 py-1.5 text-xs font-medium hover:bg-[#F5C518]/85"
            >
              Accept
            </button>
            <button
              onClick={reject}
              data-testid="cookie-reject"
              className="rounded-full border border-[#EFECE5]/30 text-[#EFECE5] px-4 py-1.5 text-xs font-medium hover:bg-[#F9F8F6]/10"
            >
              Essentials only
            </button>
          </div>
        </div>
        <button onClick={reject} aria-label="Close" className="text-[#EFECE5]/60 hover:text-[#EFECE5]">
          <X className="h-4 w-4" />
        </button>
      </div>
    </div>
  );
}
