import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { Lock, Mail, ArrowRight } from "lucide-react";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

export default function AdminLogin() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleLogin(e) {
    e.preventDefault();
    setLoading(true);
    try {
      await api.post("/auth/login", { email, password });
      toast.success("Welcome back");
      navigate("/admin/leads", { replace: true });
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || "Login failed");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="admin-login-page">
      <Header minimal />
      <div className="max-w-md mx-auto px-6 py-20">
        <Link to="/" className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] hover:text-[#0F1E47]">
          ← Back to site
        </Link>
        <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] mt-10 mb-3">Admin</div>
        <h1 className="font-display text-4xl font-black text-[#0F1E47] tracking-tight">Sign in</h1>
        <p className="mt-3 text-[#606D71]">Access the leads dashboard.</p>

        <form onSubmit={handleLogin} className="mt-10 space-y-8" data-testid="admin-login-form">
          <div>
            <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] flex items-center gap-2">
              <Mail className="h-3.5 w-3.5" strokeWidth={1.5} /> Email
            </label>
            <input
              data-testid="admin-email-input"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#0F1E47] px-0 py-3 text-lg text-[#0F1E47] placeholder-[#D8D6D0] transition-colors"
              placeholder="admin@fynfit.com"
            />
          </div>
          <div>
            <label className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] flex items-center gap-2">
              <Lock className="h-3.5 w-3.5" strokeWidth={1.5} /> Password
            </label>
            <input
              data-testid="admin-password-input"
              type="password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="mt-3 w-full bg-transparent border-b-2 border-[#A1A39D] focus:border-[#0F1E47] px-0 py-3 text-lg text-[#0F1E47] placeholder-[#D8D6D0] transition-colors"
              placeholder="••••••••"
            />
          </div>
          <button
            data-testid="admin-login-submit"
            type="submit"
            disabled={loading}
            className="inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-8 py-4 font-medium hover:bg-[#0F1E47]/90 transition-colors disabled:opacity-60"
          >
            {loading ? "Signing in…" : "Sign in"} <ArrowRight className="h-4 w-4" />
          </button>
        </form>
      </div>
    </div>
  );
}
