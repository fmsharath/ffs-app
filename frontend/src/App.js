import "@/App.css";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Landing from "./pages/Landing";
import Quiz from "./pages/Quiz";
import Results from "./pages/Results";
import AdminLogin from "./pages/AdminLogin";
import AdminLeads from "./pages/AdminLeads";
import AdminAnalytics from "./pages/AdminAnalytics";
import Leaderboard from "./pages/Leaderboard";
import Couple from "./pages/Couple";
import Privacy from "./pages/Privacy";
import ArchetypePage from "./pages/ArchetypePage";
import V3Landing from "./v3/pages/V3Landing";
import V3AssessStart from "./v3/pages/V3AssessStart";
import V3AssessShell from "./v3/pages/V3AssessShell";
import V3Done from "./v3/pages/V3Done";
import V3ResultsScaffold from "./v3/pages/V3ResultsScaffold";
import V3AdvisorShare from "./v3/pages/V3AdvisorShare";
import { Toaster } from "sonner";
import CookieBanner from "./components/CookieBanner";

function App() {
  return (
    <div className="App">
      <BrowserRouter>
        <Routes>
          {/* RC-1: V3 is the live product. Root `/` renders V3 landing so real
              traffic reaches the governed V3 flow and V3 analytics fire. */}
          <Route path="/" element={<V3Landing />} />
          {/* Legacy V1 kept reachable at explicit paths for old bookmarks/links */}
          <Route path="/v1" element={<Landing />} />
          <Route path="/quiz" element={<Quiz />} />
          <Route path="/results/:resultId" element={<Results />} />
          <Route path="/couples/:coupleId" element={<Couple />} />
          <Route path="/leaderboard" element={<Leaderboard />} />
          <Route path="/privacy" element={<Privacy />} />
          <Route path="/archetype/:slug" element={<ArchetypePage />} />
          <Route path="/admin/login" element={<AdminLogin />} />
          <Route path="/admin/leads" element={<AdminLeads />} />
          <Route path="/admin/analytics" element={<AdminAnalytics />} />
          {/* FFQ-DESIGN-V3 — canonical V3 namespace retained as alias */}
          <Route path="/v3" element={<V3Landing />} />
          <Route path="/v3/assess" element={<V3AssessStart />} />
          <Route path="/v3/assess/q" element={<V3AssessShell />} />
          <Route path="/v3/done" element={<V3Done />} />
          <Route path="/v3/results/:assessmentId" element={<V3ResultsScaffold />} />
          <Route path="/v3/share/:shareToken" element={<V3AdvisorShare />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
        <CookieBanner />
      </BrowserRouter>
      <Toaster position="top-center" richColors />
    </div>
  );
}

export default App;
