import { Link, useLocation } from "react-router-dom";

const HERO_IMG =
  "https://static.prod-images.emergentagent.com/jobs/5a99630b-6e7c-49bd-8ba3-d35e2ddbe626/images/057bfe6c91ea75e507a98452466316e2e2d746144dddaf72d4f5697f369e945f.png";

export const HERO_BG_URL = HERO_IMG;
export const BRAND_NAME = "The Financial Fitness Quotient";
export const BRAND_TAGLINE = "Measure the strength of your financial life.";
export const BRAND_AUTHOR = "Sharath Mascarenhas";

export default function Header({ minimal = false }) {
  const loc = useLocation();
  return (
    <header
      className="w-full px-5 sm:px-6 md:px-12 py-5 md:py-6 flex items-center justify-between"
      data-testid="site-header"
    >
      <Link to="/" className="flex items-center gap-2.5 min-w-0" data-testid="logo-link">
        <span
          className="inline-block h-8 w-8 rounded-full shrink-0"
          style={{ backgroundColor: "var(--ff-forest)" }}
          aria-hidden
        />
        <span className="font-display text-base sm:text-lg md:text-xl font-bold text-[#0F1E47] tracking-tight leading-none truncate">
          The Financial Fitness Quotient<span className="text-[#0F1E47]">.</span>
        </span>
      </Link>
      {!minimal && (
        <nav className="flex items-center gap-3 md:gap-6 text-sm shrink-0">
          <Link
            to="/leaderboard"
            data-testid="header-leaderboard-link"
            className="hidden sm:inline-flex items-center text-[#606D71] hover:text-[#C6A052] font-medium transition-colors"
          >
            Leaderboard
          </Link>
          {loc.pathname !== "/quiz" && (
            <Link
              to="/quiz"
              data-testid="header-start-quiz"
              className="inline-flex items-center rounded-full bg-[#0F1E47] text-[#C6A052] hover:text-[#0F1E47] hover:bg-[#C6A052] border border-[#C6A052] px-4 md:px-5 py-2 md:py-2.5 text-sm font-bold tracking-wide transition-colors whitespace-nowrap"
            >
              Take the test
            </Link>
          )}
        </nav>
      )}
    </header>
  );
}
