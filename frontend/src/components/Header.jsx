import { Link, useLocation } from "react-router-dom";

const HERO_IMG =
  "https://static.prod-images.emergentagent.com/jobs/5a99630b-6e7c-49bd-8ba3-d35e2ddbe626/images/057bfe6c91ea75e507a98452466316e2e2d746144dddaf72d4f5697f369e945f.png";

export const HERO_BG_URL = HERO_IMG;

export default function Header({ minimal = false }) {
  const loc = useLocation();
  return (
    <header
      className="w-full px-6 md:px-12 py-6 flex items-center justify-between"
      data-testid="site-header"
    >
      <Link to="/" className="flex items-center gap-2" data-testid="logo-link">
        <span
          className="inline-block h-8 w-8 rounded-full"
          style={{ backgroundColor: "var(--ff-forest)" }}
          aria-hidden
        />
        <span className="font-display text-2xl font-bold text-[#1A3626]">
          FynFit<span className="text-[#C86B53]">.</span>
        </span>
      </Link>
      {!minimal && (
        <nav className="flex items-center gap-4 md:gap-6 text-sm">
          <Link
            to="/leaderboard"
            data-testid="header-leaderboard-link"
            className="hidden md:inline-flex items-center text-[#4A4D4A] hover:text-[#1A3626] font-medium transition-colors"
          >
            Leaderboard
          </Link>
          {loc.pathname !== "/quiz" && (
            <Link
              to="/quiz"
              data-testid="header-start-quiz"
              className="inline-flex items-center rounded-full bg-[#1A3626] text-white px-5 py-2.5 font-medium hover:bg-[#1A3626]/90 transition-colors"
            >
              Take the test
            </Link>
          )}
        </nav>
      )}
    </header>
  );
}
