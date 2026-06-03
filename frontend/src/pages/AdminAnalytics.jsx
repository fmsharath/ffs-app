import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { motion } from "framer-motion";
import {
  BarChart, Bar, XAxis, YAxis, ResponsiveContainer, PieChart, Pie, Cell, Tooltip, LineChart, Line, CartesianGrid,
} from "recharts";
import { Download, ArrowLeft, BarChart3 } from "lucide-react";
import { api, formatApiErrorDetail } from "../lib/api";
import Header from "../components/Header";
import { toast } from "sonner";

const COLORS = ["#0F1E47", "#C6A052", "#606D71", "#A1A39D", "#D8D6D0", "#EFECE5"];

export default function AdminAnalytics() {
  const navigate = useNavigate();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.get("/admin/analytics")
      .then((r) => setData(r.data))
      .catch((err) => {
        if (err.response?.status === 401) {
          navigate("/admin/login", { replace: true });
        } else {
          toast.error(formatApiErrorDetail(err.response?.data?.detail) || "Failed to load");
        }
      })
      .finally(() => setLoading(false));
  }, [navigate]);

  function exportCsv() {
    const url = `${process.env.REACT_APP_BACKEND_URL}/api/admin/leads.csv`;
    window.location.href = url;
  }

  return (
    <div className="min-h-screen bg-[#F9F8F6]" data-testid="admin-analytics-page">
      <Header minimal />
      <div className="px-5 sm:px-6 md:px-12 max-w-7xl mx-auto py-12">
        <button
          onClick={() => navigate("/admin/leads")}
          className="inline-flex items-center gap-2 text-sm text-[#606D71] hover:text-[#0F1E47] mb-6"
        >
          <ArrowLeft className="h-4 w-4" /> Back to leads
        </button>

        <div className="flex items-start justify-between gap-6 flex-wrap">
          <div>
            <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#0F1E47] flex items-center gap-2">
              <BarChart3 className="h-3.5 w-3.5" /> Admin · Analytics
            </div>
            <h1 className="font-display text-3xl md:text-5xl font-black text-[#0F1E47] tracking-tight mt-2">
              Insights
            </h1>
          </div>
          <button
            onClick={exportCsv}
            data-testid="export-csv-button"
            className="inline-flex items-center gap-2 rounded-full bg-[#0F1E47] text-white px-5 py-2.5 text-sm font-medium hover:bg-[#0F1E47]/90"
          >
            <Download className="h-4 w-4" /> Export CSV
          </button>
        </div>

        {loading && <div className="mt-10 text-sm text-[#A1A39D]">Loading…</div>}

        {!loading && data && (
          <div className="mt-10 grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Leads over time */}
            <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5 md:p-6" data-testid="chart-leads-by-day">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-1">Leads over time</div>
              <div className="font-display text-2xl font-bold text-[#0F1E47]">Last 60 days</div>
              <div className="h-64 mt-4">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={data.leads_by_day}>
                    <CartesianGrid stroke="#D8D6D0" strokeDasharray="3 3" />
                    <XAxis dataKey="day" tick={{ fill: "#A1A39D", fontSize: 10 }} />
                    <YAxis tick={{ fill: "#A1A39D", fontSize: 10 }} />
                    <Tooltip />
                    <Line type="monotone" dataKey="count" stroke="#0F1E47" strokeWidth={2} dot={{ fill: "#C6A052", r: 3 }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Score distribution */}
            <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5 md:p-6" data-testid="chart-score-distribution">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-1">Score distribution</div>
              <div className="font-display text-2xl font-bold text-[#0F1E47]">{data.total_leads} respondents</div>
              <div className="h-64 mt-4">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.score_distribution}>
                    <CartesianGrid stroke="#D8D6D0" strokeDasharray="3 3" />
                    <XAxis dataKey="bucket" tick={{ fill: "#A1A39D", fontSize: 11, fontWeight: 700 }} />
                    <YAxis tick={{ fill: "#A1A39D", fontSize: 10 }} />
                    <Tooltip />
                    <Bar dataKey="count" fill="#C6A052" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            {/* Archetype mix */}
            <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5 md:p-6" data-testid="chart-archetype-mix">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-1">Archetype mix</div>
              <div className="font-display text-2xl font-bold text-[#0F1E47]">Who's taking the test</div>
              <div className="h-64 mt-4">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={data.archetype_mix} dataKey="count" nameKey="archetype" innerRadius={50} outerRadius={90}>
                      {data.archetype_mix.map((slice, i) => <Cell key={slice.archetype || `slice-${i}`} fill={COLORS[i % COLORS.length]} />)}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="grid grid-cols-2 gap-1.5 mt-3 text-xs">
                {data.archetype_mix.map((a, i) => (
                  <div key={a.archetype} className="flex items-center gap-2">
                    <span className="h-2 w-2 rounded-full inline-block" style={{ background: COLORS[i % COLORS.length] }} />
                    <span className="text-[#606D71] truncate flex-1">{a.archetype}</span>
                    <span className="font-bold text-[#0F1E47]">{a.count}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Age + Profession mix */}
            <div className="rounded-2xl bg-[#EFECE5] border border-[#D8D6D0] p-5 md:p-6" data-testid="chart-age-mix">
              <div className="text-xs uppercase tracking-[0.2em] font-bold text-[#A1A39D] mb-1">Age & Profession</div>
              <div className="font-display text-2xl font-bold text-[#0F1E47]">Audience</div>
              <div className="mt-4 grid grid-cols-2 gap-4">
                <div>
                  <div className="text-xs uppercase tracking-widest font-bold text-[#A1A39D] mb-2">Age bracket</div>
                  <div className="space-y-1.5">
                    {data.age_mix.slice(0, 6).map((a) => (
                      <div key={a.age} className="flex items-center justify-between text-xs">
                        <span className="text-[#606D71] truncate">{a.age}</span>
                        <span className="font-bold text-[#0F1E47]">{a.count}</span>
                      </div>
                    ))}
                  </div>
                </div>
                <div>
                  <div className="text-xs uppercase tracking-widest font-bold text-[#A1A39D] mb-2">Profession</div>
                  <div className="space-y-1.5">
                    {data.profession_mix.slice(0, 6).map((p) => (
                      <div key={p.profession} className="flex items-center justify-between text-xs">
                        <span className="text-[#606D71] truncate">{p.profession}</span>
                        <span className="font-bold text-[#0F1E47]">{p.count}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
