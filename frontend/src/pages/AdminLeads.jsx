import { useEffect, useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import { LogOut, Users, BarChart3, Mail, Phone, Search, Download } from "lucide-react";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

export default function AdminLeads() {
  const navigate = useNavigate();
  const [leads, setLeads] = useState([]);
  const [stats, setStats] = useState({ total_leads: 0, avg_score: 0 });
  const [loading, setLoading] = useState(true);
  const [q, setQ] = useState("");

  useEffect(() => {
    Promise.all([api.get("/admin/leads"), api.get("/admin/stats")])
      .then(([l, s]) => {
        setLeads(l.data.leads || []);
        setStats(s.data || {});
      })
      .catch((err) => {
        if (err.response?.status === 401) {
          navigate("/admin/login", { replace: true });
        } else {
          toast.error(formatApiErrorDetail(err.response?.data?.detail) || "Failed to load");
        }
      })
      .finally(() => setLoading(false));
  }, [navigate]);

  async function logout() {
    try {
      await api.post("/auth/logout");
    } catch {
      // Intentional: even if server-side logout fails (offline / already expired),
      // the client must still navigate away. There is no useful UX action here.
    }
    navigate("/admin/login", { replace: true });
  }

  const filtered = leads.filter((l) => {
    if (!q.trim()) return true;
    const needle = q.toLowerCase();
    return (
      (l.name || "").toLowerCase().includes(needle) ||
      (l.email || "").toLowerCase().includes(needle) ||
      (l.phone || "").toLowerCase().includes(needle)
    );
  });

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="admin-leads-page">
      <Header minimal />
      <div className="px-6 md:px-12 max-w-7xl mx-auto py-12">
        <div className="flex items-start justify-between gap-6 flex-wrap">
          <div>
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47]">Admin</div>
            <h1 className="font-display text-4xl md:text-5xl font-black text-[#0F1E47] tracking-tight mt-2">Leads</h1>
          </div>
          <button
            onClick={logout}
            data-testid="admin-logout-button"
            className="inline-flex items-center gap-2 rounded-full border border-[#0F1E47] text-[#0F1E47] px-5 py-2.5 text-sm hover:bg-[#EFECE5]"
          >
            <LogOut className="h-4 w-4" /> Sign out
          </button>
        </div>

        <div className="mt-6 flex flex-wrap gap-3">
          <Link
            to="/admin/analytics"
            data-testid="admin-analytics-link"
            className="inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-5 py-2.5 text-sm font-medium hover:bg-[#0F1E47]/90"
          >
            <BarChart3 className="h-4 w-4" /> Analytics dashboard
          </Link>
          <a
            href={`${process.env.REACT_APP_BACKEND_URL}/api/admin/leads.csv`}
            data-testid="admin-csv-link"
            className="inline-flex items-center gap-2 rounded-full border-2 border-[#0F1E47] text-[#0F1E47] px-5 py-2.5 text-sm font-medium hover:bg-[#EFECE5]"
          >
            <Download className="h-4 w-4" /> Export CSV
          </a>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-4 gap-5 mt-10">
          <div className="rounded-2xl border border-[#D8D6D0] bg-[#EFECE5] p-6" data-testid="stat-total-leads">
            <div className="flex items-center gap-2 text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">
              <Users className="h-3.5 w-3.5" /> Total leads
            </div>
            <div className="font-display text-4xl font-black text-[#0F1E47] mt-3">{stats.total_leads}</div>
          </div>
          <div className="rounded-2xl border border-[#D8D6D0] bg-[#EFECE5] p-6" data-testid="stat-avg-score">
            <div className="flex items-center gap-2 text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D]">
              <BarChart3 className="h-3.5 w-3.5" /> Avg score
            </div>
            <div className="font-display text-4xl font-black text-[#0F1E47] mt-3">{stats.avg_score}/100</div>
          </div>
          <div className="rounded-2xl border border-[#D8D6D0] bg-[#0F1E47] text-[#F9F8F6] p-6 md:col-span-2 flex items-center justify-between">
            <div>
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#EFECE5]/70">Live link</div>
              <div className="font-mono-fynfit mt-2 text-sm break-all">{typeof window !== "undefined" ? window.location.origin : ""}/quiz</div>
            </div>
            <Link
              to="/quiz"
              className="inline-flex items-center rounded-full bg-[#C6A052] px-5 py-2.5 text-sm font-medium hover:bg-[#C6A052]/85"
            >
              View funnel
            </Link>
          </div>
        </div>

        <div className="mt-10">
          <div className="flex items-center gap-3 max-w-md rounded-full bg-[#EFECE5] border border-[#D8D6D0] px-4 py-2.5">
            <Search className="h-4 w-4 text-[#A1A39D]" strokeWidth={1.5} />
            <input
              data-testid="leads-search-input"
              type="text"
              placeholder="Search by name, email, phone…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              className="flex-1 bg-transparent outline-none text-sm text-[#0F1E47] placeholder-[#A1A39D]"
            />
          </div>
        </div>

        <div className="mt-6 rounded-2xl border border-[#D8D6D0] overflow-hidden bg-[#F9F8F6]" data-testid="leads-table-wrap">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-[#EFECE5]">
                <tr className="text-left text-xs uppercase tracking-[0.15em] text-[#A1A39D]">
                  <th className="px-5 py-4 font-bold">Name</th>
                  <th className="px-5 py-4 font-bold">Email</th>
                  <th className="px-5 py-4 font-bold">Phone</th>
                  <th className="px-5 py-4 font-bold">Score</th>
                  <th className="px-5 py-4 font-bold">Verdict</th>
                  <th className="px-5 py-4 font-bold">Date</th>
                </tr>
              </thead>
              <tbody>
                {loading && (
                  <tr><td colSpan={6} className="px-5 py-8 text-center text-[#A1A39D]">Loading…</td></tr>
                )}
                {!loading && filtered.length === 0 && (
                  <tr><td colSpan={6} className="px-5 py-12 text-center text-[#A1A39D]" data-testid="leads-empty">
                    No leads yet — share your quiz link to start collecting.
                  </td></tr>
                )}
                {filtered.map((l) => (
                  <tr key={l.id} className="border-t border-[#D8D6D0] hover:bg-[#EFECE5]/50" data-testid={`lead-row-${l.id}`}>
                    <td className="px-5 py-4 text-[#0F1E47] font-medium">{l.name}</td>
                    <td className="px-5 py-4 text-[#606D71]"><a href={`mailto:${l.email}`} className="inline-flex items-center gap-1 hover:text-[#0F1E47]"><Mail className="h-3.5 w-3.5" />{l.email}</a></td>
                    <td className="px-5 py-4 text-[#606D71]">{l.phone || <span className="text-[#D8D6D0]">—</span>}</td>
                    <td className="px-5 py-4 font-display font-bold text-[#0F1E47]">{l.result?.overall_percent ?? "—"}/100</td>
                    <td className="px-5 py-4 text-[#0F1E47] font-medium text-xs uppercase tracking-widest">{l.result?.verdict || "—"}</td>
                    <td className="px-5 py-4 text-[#A1A39D] font-mono-fynfit text-xs">
                      {l.created_at ? new Date(l.created_at).toLocaleString() : "—"}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}
