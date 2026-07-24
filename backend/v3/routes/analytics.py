"""RC-1.1 · Product-analytics HTTP surface.

Deterministic event ingest + admin summary. No user PII stored, no
behavioural profiling.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse

from ..security import rate_limit, require_admin
from ..services import analytics as analytics_svc
from ..services import observability

router = APIRouter(tags=["v3-analytics"])


@router.post(
    "/analytics/event",
    dependencies=[Depends(rate_limit(key="analytics_event", limit=120, window_s=60))],
    summary="Record one product-analytics event (allow-listed names only)",
)
async def emit_event(request: Request) -> Dict[str, Any]:
    body: Dict[str, Any] = await request.json() if request.headers.get("content-length") else {}
    try:
        parsed = analytics_svc.RecordEventInput(**body)
    except Exception as e:
        raise HTTPException(status_code=422, detail={"code": "invalid_payload",
                                                     "message": str(e)[:200]})
    try:
        doc = await analytics_svc.record_event(
            event_name=parsed.event_name,
            session_id=parsed.session_id,
            assessment_id=parsed.assessment_id,
            user_agent=request.headers.get("user-agent"),
            meta=parsed.meta,
        )
    except ValueError as e:
        raise HTTPException(status_code=422, detail={"code": "invalid_event",
                                                     "message": str(e)})
    observability.increment(f"v3.analytics.{parsed.event_name}")
    return {"ok": True, "event_name": doc["event_name"], "ts_utc": doc["ts_utc"]}


@router.get(
    "/admin/analytics/summary",
    dependencies=[Depends(require_admin)],
    summary="Aggregate product analytics for the last N days (default 30)",
)
async def admin_analytics_summary(since_days: int = 30) -> Dict[str, Any]:
    if since_days < 1 or since_days > 365:
        raise HTTPException(status_code=422, detail={"code": "invalid_range"})
    return await analytics_svc.compute_summary(since_days=since_days)


@router.get(
    "/admin/analytics/dashboard",
    dependencies=[Depends(require_admin)],
    summary="Enriched analytics for the internal validation dashboard",
)
async def admin_analytics_dashboard(since_days: int = 30) -> Dict[str, Any]:
    if since_days < 1 or since_days > 365:
        raise HTTPException(status_code=422, detail={"code": "invalid_range"})
    return await analytics_svc.compute_dashboard(since_days=since_days)


@router.get(
    "/admin/analytics/recent",
    dependencies=[Depends(require_admin)],
    summary="Recent activity feed — event_name + ts_utc only, no PII",
)
async def admin_analytics_recent(limit: int = 20) -> Dict[str, Any]:
    if limit < 1 or limit > 100:
        raise HTTPException(status_code=422, detail={"code": "invalid_limit"})
    events = await analytics_svc.recent_events(limit=limit)
    return {"limit": limit, "events": events}


@router.get(
    "/admin/system-health",
    dependencies=[Depends(require_admin)],
    summary="Composite system-health snapshot for the internal dashboard",
)
async def admin_system_health() -> Dict[str, Any]:
    return await analytics_svc.system_health()


# ---------------------------------------------------------------------------
# Internal analytics dashboard — server-rendered HTML.
# Loaded WITHOUT auth (so the operator can reach the page), but all data
# fetches from within the page are admin-bearer-gated.
# ---------------------------------------------------------------------------
@router.get(
    "/dashboard",
    response_class=HTMLResponse,
    include_in_schema=False,
    summary="Internal analytics dashboard (Product Validation Mode)",
)
async def dashboard_page(_: Request) -> HTMLResponse:
    return HTMLResponse(_DASHBOARD_HTML, headers={"Cache-Control": "no-store"})


_DASHBOARD_HTML = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8"/>
  <title>FFQ V3 · Internal Validation Dashboard</title>
  <meta name="viewport" content="width=device-width,initial-scale=1"/>
  <meta name="robots" content="noindex,nofollow"/>
  <style>
    :root { --ink:#0F1E47; --gold:#C6A052; --muted:#606D71; --line:#D8D6D0; --bg:#F9F8F6; }
    * { box-sizing: border-box; }
    body { margin:0; font:14px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;
           color:var(--ink); background:var(--bg); padding:24px; }
    h1 { font-size:22px; font-weight:800; margin:0 0 4px; }
    .sub { color:var(--muted); font-size:13px; margin-bottom:24px; }
    .row { display:flex; flex-wrap:wrap; gap:8px; align-items:center; margin-bottom:16px; }
    label { font-size:11px; letter-spacing:.2em; text-transform:uppercase; color:var(--muted); }
    input, select, button { font:inherit; padding:6px 10px; border:1px solid var(--line);
                            border-radius:8px; background:white; color:var(--ink); }
    button { background:var(--ink); color:white; border-color:var(--ink); font-weight:600; cursor:pointer; }
    button:hover { background:#1a2e5e; }
    .grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(260px,1fr)); gap:12px; }
    .card { background:white; border:1px solid var(--line); border-radius:14px; padding:14px 16px; min-height:110px; }
    .k { font-size:10px; letter-spacing:.24em; text-transform:uppercase; color:var(--gold); font-weight:700; margin-bottom:6px; }
    .v { font-size:28px; font-weight:800; color:var(--ink); line-height:1.1; }
    .u { font-size:11px; color:var(--muted); margin-top:6px; }
    .pending { background:#FDF9EF; border-color:rgba(198,160,82,.35); }
    .section-title { font-size:11px; letter-spacing:.22em; text-transform:uppercase; color:var(--muted);
                     font-weight:700; margin:24px 0 8px; }
    table { width:100%; border-collapse:collapse; font-size:13px; }
    th, td { padding:6px 8px; text-align:left; border-bottom:1px dashed var(--line); }
    th { color:var(--muted); font-weight:600; font-size:11px; text-transform:uppercase; letter-spacing:.14em; }
    .err { color:#a01c1c; margin-top:8px; font-size:13px; }
    .tok-gate { max-width:400px; margin:8vh auto; padding:32px; background:white; border:1px solid var(--line); border-radius:14px; }
    code.mono { font-family:ui-monospace,SFMono-Regular,Menlo,monospace; background:var(--bg); padding:0 4px; border-radius:4px; }
    .footer { margin-top:32px; color:var(--muted); font-size:12px; }
    a { color:var(--ink); }
  </style>
</head>
<body>
  <div id="gate" class="tok-gate" style="display:none">
    <div style="font-size:11px;letter-spacing:.24em;text-transform:uppercase;color:var(--gold);font-weight:700;margin-bottom:8px">Internal</div>
    <h1>Analytics dashboard</h1>
    <p class="sub">This is not user-facing. Paste the production <code class="mono">V3_ADMIN_TOKEN</code> to continue. Stored in <code class="mono">sessionStorage</code> for this tab only.</p>
    <input id="tok" type="password" style="width:100%;margin-bottom:8px" placeholder="V3_ADMIN_TOKEN"/>
    <button id="go">Unlock</button>
    <div id="gate-err" class="err"></div>
  </div>

  <div id="app" style="display:none">
    <h1>FFQ V3 · Internal validation dashboard</h1>
    <div class="sub">Read-only. Freeze mode. <a href="#" id="signout">Sign out</a></div>

    <div class="row">
      <label for="since">Window</label>
      <select id="since">
        <option value="1">Last 24h</option>
        <option value="7">Last 7d</option>
        <option value="30" selected>Last 30d</option>
        <option value="90">Last 90d</option>
      </select>
      <button id="refresh">Refresh</button>
      <span class="sub" id="loaded-at" style="margin-left:auto"></span>
    </div>

    <div class="section-title">System health</div>
    <div class="grid" id="health"></div>
    <div class="card" style="margin-top:8px" id="health-artifacts"></div>

    <div class="section-title">Funnel</div>
    <div class="grid" id="funnel"></div>

    <div class="section-title">Advisor handoff</div>
    <div class="grid" id="advisor"></div>

    <div class="section-title">Downloads &amp; return</div>
    <div class="grid" id="downloads"></div>

    <div class="section-title">Question abandonment (last-answered index)</div>
    <div class="card"><table id="abandon"><tbody></tbody></table></div>

    <div class="section-title">Reminders (queue)</div>
    <div class="grid" id="reminders"></div>

    <div class="section-title">Integrity</div>
    <div class="grid" id="integrity"></div>

    <div class="section-title">Pending instrumentation</div>
    <div class="grid" id="pending"></div>

    <div class="section-title">Recent activity (last 20 · event name + timestamp only)</div>
    <div class="card"><table id="recent"><tbody></tbody></table></div>

    <div class="section-title">Errors &amp; feedback (external sources)</div>
    <div class="grid" id="ext"></div>

    <div class="footer">
      RC-1 · Product Validation Mode · this page and its endpoints are internal-only and admin-gated.
      Feedback themes are captured manually in <code class="mono">/app/memory/rc1/RC1_FEEDBACK_LOG.md</code>.
    </div>
  </div>

<script>
(function () {
  const TOK_KEY = "v3_admin_dashboard_tok";
  const $ = (id) => document.getElementById(id);
  const el = (tag, cls) => { const e = document.createElement(tag); if (cls) e.className = cls; return e; };

  function tok() { try { return sessionStorage.getItem(TOK_KEY) || ""; } catch { return ""; } }
  function setTok(v) { try { sessionStorage.setItem(TOK_KEY, v); } catch {} }
  function clearTok() { try { sessionStorage.removeItem(TOK_KEY); } catch {} }

  async function api(path) {
    const r = await fetch(path, { headers: { Authorization: "Bearer " + tok() }, cache: "no-store" });
    if (r.status === 401 || r.status === 503) {
      clearTok(); showGate("Token invalid or admin surface sealed. Reload after fixing V3_ADMIN_TOKEN.");
      throw new Error("auth");
    }
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }

  function showGate(msg) {
    $("gate").style.display = "block";
    $("app").style.display = "none";
    $("gate-err").textContent = msg || "";
  }
  function showApp() {
    $("gate").style.display = "none";
    $("app").style.display = "block";
  }

  $("go").onclick = async () => {
    const v = $("tok").value.trim();
    if (!v) { $("gate-err").textContent = "Token required."; return; }
    setTok(v);
    try { await api("/api/v3/admin/observability"); showApp(); load(); }
    catch (e) { /* showGate already called */ }
  };
  $("signout").onclick = (e) => { e.preventDefault(); clearTok(); showGate(""); };

  function tile(container, k, v, u, opts) {
    const c = el("div", "card" + (opts && opts.pending ? " pending" : ""));
    const kk = el("div", "k"); kk.textContent = k;
    const vv = el("div", "v"); vv.textContent = (v === null || v === undefined) ? "—" : v;
    c.appendChild(kk); c.appendChild(vv);
    if (u) { const uu = el("div", "u"); uu.textContent = u; c.appendChild(uu); }
    container.appendChild(c);
  }

  function fmt(n) { return (n === null || n === undefined) ? "—" : n.toLocaleString(); }
  function pct(n) { return (n === null || n === undefined) ? "—" : (n + "%"); }
  function secs(n) { if (n === null || n === undefined) return "—"; return (n < 60) ? (n + "s") : (Math.round(n / 6) / 10 + "m"); }

  async function load() {
    const since = $("since").value;
    $("loaded-at").textContent = "Loading…";
    try {
      const [dash, remind, integ, health, recent] = await Promise.all([
        api("/api/v3/admin/analytics/dashboard?since_days=" + since),
        api("/api/v3/admin/reminders/pending"),
        api("/api/v3/admin/integrity-audit"),
        api("/api/v3/admin/system-health"),
        api("/api/v3/admin/analytics/recent?limit=20"),
      ]);
      renderHealth(health);
      renderFunnel(dash);
      renderAdvisor(dash);
      renderDownloads(dash);
      renderAbandon(dash);
      renderReminders(remind);
      renderIntegrity(integ);
      renderPending(dash);
      renderRecent(recent);
      renderExt();
      $("loaded-at").textContent = "Loaded at " + new Date().toLocaleString();
    } catch (e) {
      $("loaded-at").textContent = "Load failed: " + e.message;
    }
  }

  function renderFunnel(d) {
    const c = $("funnel"); c.innerHTML = "";
    const co = d.counts || {};
    tile(c, "Assessments started",     fmt(co.questionnaire_started),   "unique sessions with start event");
    tile(c, "Assessments completed",   fmt(co.questionnaire_completed), "session finalize event");
    tile(c, "Completion rate",         pct((d.rates || {}).completion_pct), "completed / started");
    tile(c, "Avg completion time",     secs(d.avg_completion_seconds),  "median filtered 30s–3h");
  }

  function renderAdvisor(d) {
    const c = $("advisor"); c.innerHTML = "";
    const co = d.counts || {};
    tile(c, "Advisor links created",   fmt(co.advisor_link_created));
    tile(c, "Advisor links opened",    fmt(co.advisor_link_opened));
    tile(c, "Open rate",               pct((d.rates || {}).advisor_link_open_pct), "opened / created");
  }

  function renderDownloads(d) {
    const c = $("downloads"); c.innerHTML = "";
    const co = d.counts || {};
    tile(c, "PDF downloads",           fmt(co.pdf_downloaded));
    tile(c, "PDF rate",                pct((d.rates || {}).pdf_download_pct), "pdf / completed");
    tile(c, "Return after 7 days",     fmt(d.return_after_7d_count), "gap ≥ 7d between events");
    tile(c, "Return visit events",     fmt(co.return_visit), "all gaps ≥ 30 min");
  }

  function renderAbandon(d) {
    const t = $("abandon").querySelector("tbody"); t.innerHTML = "";
    const h = d.abandonment_histogram || {};
    const order = ["Q0 (never answered)","Q1-6","Q7-12","Q13-18","Q19-23","Q24 (finished)"];
    const total = Object.values(h).reduce((a,b) => a+b, 0);
    for (const k of order) {
      const n = h[k] || 0;
      const tr = el("tr");
      const td1 = el("td"); td1.textContent = k;
      const td2 = el("td"); td2.textContent = fmt(n) + (total ? "  (" + Math.round(100*n/total) + "%)" : "");
      tr.appendChild(td1); tr.appendChild(td2);
      t.appendChild(tr);
    }
    if (!total) {
      const tr = el("tr"); const td = el("td"); td.colSpan = 2; td.className = "sub";
      td.textContent = "No abandoned sessions in this window.";
      tr.appendChild(td); t.appendChild(tr);
    }
  }

  function renderReminders(r) {
    const c = $("reminders"); c.innerHTML = "";
    const co = r.counts || {};
    tile(c, "Scheduled", fmt(co.scheduled));
    tile(c, "Sent",      fmt(co.sent));
    tile(c, "Skipped",   fmt(co.skipped));
    tile(c, "Failed",    fmt(co.failed));
    tile(c, "Due now",   fmt((r.due_now || []).length), "≤ current UTC and still scheduled");
  }

  function renderIntegrity(i) {
    const c = $("integrity"); c.innerHTML = "";
    const co = i.counts || {};
    tile(c, "Verified rows", fmt(co.verified));
    tile(c, "Pre-hash rows", fmt(co.pre_hash_infrastructure), "legacy pre-RC-1 rows");
    tile(c, "Tampered rows", fmt(co.canonical_outputs_integrity_violation), "MUST be 0 in production");
    tile(c, "Total pipeline_runs", fmt(i.total_rows));
  }

  function renderPending(d) {
    const c = $("pending"); c.innerHTML = "";
    const p = d.pending_instrumentation || {};
    tile(c, "Reminder open rate",  "requires Resend webhook", p.reminder_open_rate,  { pending: true });
    tile(c, "Reminder click rate", "requires click-tracker",  p.reminder_click_rate, { pending: true });
  }

  function renderExt() {
    const c = $("ext"); c.innerHTML = "";
    const t1 = el("div", "card pending");
    t1.innerHTML = "<div class='k'>Most common errors</div><div class='v' style='font-size:14px;font-weight:600'>See Sentry</div>" +
                   "<div class='u'>Backend + frontend Sentry dashboards are the source of truth for uncaught errors + stack traces.</div>";
    c.appendChild(t1);
    const t2 = el("div", "card pending");
    t2.innerHTML = "<div class='k'>Sentry summary</div><div class='v' style='font-size:14px;font-weight:600'>External</div>" +
                   "<div class='u'>Release tag: <code class='mono'>ffq-v3-rc1</code>. This dashboard does not proxy Sentry data.</div>";
    c.appendChild(t2);
    const t3 = el("div", "card pending");
    t3.innerHTML = "<div class='k'>Top user feedback themes</div><div class='v' style='font-size:14px;font-weight:600'>Manual triage</div>" +
                   "<div class='u'>Captured verbatim in <code class='mono'>/app/memory/rc1/RC1_FEEDBACK_LOG.md</code>. Themes emerge post-freeze from real entries — do not auto-categorise during Validation Mode.</div>";
    c.appendChild(t3);
  }

  // ── System health ────────────────────────────────────────────────────
  function statusTile(container, k, subsystem) {
    const c = el("div", "card" + (subsystem.ok === false ? " pending" : ""));
    const kk = el("div", "k"); kk.textContent = k;
    const vv = el("div", "v"); vv.style.fontSize = "16px"; vv.style.fontWeight = "700";
    vv.textContent = subsystem.ok === false ? "DEGRADED" : "OK";
    vv.style.color = subsystem.ok === false ? "#a01c1c" : "var(--ink)";
    const uu = el("div", "u"); uu.textContent = subsystem.message || "";
    c.appendChild(kk); c.appendChild(vv); c.appendChild(uu);
    container.appendChild(c);
  }

  function configuredTile(container, k, cfg, extra) {
    const c = el("div", "card" + (cfg.configured ? "" : " pending"));
    const kk = el("div", "k"); kk.textContent = k;
    const vv = el("div", "v"); vv.style.fontSize = "16px"; vv.style.fontWeight = "700";
    vv.textContent = cfg.configured ? "CONFIGURED" : "NOT CONFIGURED";
    vv.style.color = cfg.configured ? "var(--ink)" : "#a01c1c";
    const uu = el("div", "u"); uu.textContent = extra || "";
    c.appendChild(kk); c.appendChild(vv); c.appendChild(uu);
    container.appendChild(c);
  }

  function renderHealth(h) {
    const c = $("health"); c.innerHTML = "";
    statusTile(c, "Backend",           h.backend           || { ok: false });
    statusTile(c, "Database",          h.database          || { ok: false });
    statusTile(c, "Config integrity",  h.config_integrity  || { ok: false });
    configuredTile(c, "Sentry",  h.sentry  || { configured: false });
    configuredTile(c, "Resend",  h.resend  || { configured: false },
                   (h.resend && h.resend.sender) ? ("sender: " + h.resend.sender) : "SENDER_EMAIL unset");
    const rq = (h.reminder_queue && h.reminder_queue.ok !== false)
      ? { ok: true, message: "queue reachable · " + JSON.stringify(h.reminder_queue.counts) }
      : { ok: false, message: (h.reminder_queue && h.reminder_queue.message) || "queue unreachable" };
    statusTile(c, "Reminder queue", rq);

    const a = $("health-artifacts"); a.innerHTML = "";
    const kk = el("div", "k"); kk.textContent = "Certified artifacts";
    a.appendChild(kk);
    const list = h.certified_artifacts || [];
    if (!list.length) {
      const p = el("div", "u"); p.textContent = "None — this pod would refuse to serve real assessments.";
      a.appendChild(p);
    } else {
      const tbl = el("table");
      const body = el("tbody");
      for (const art of list) {
        const tr = el("tr");
        const t1 = el("td"); t1.textContent = art.name;
        const t2 = el("td"); t2.textContent = art.version;
        const t3 = el("td"); t3.textContent = art.status;
        tr.appendChild(t1); tr.appendChild(t2); tr.appendChild(t3);
        body.appendChild(tr);
      }
      tbl.appendChild(body);
      a.appendChild(tbl);
    }
  }

  // ── Recent activity feed ─────────────────────────────────────────────
  function renderRecent(r) {
    const t = $("recent").querySelector("tbody"); t.innerHTML = "";
    const events = (r && r.events) || [];
    if (!events.length) {
      const tr = el("tr");
      const td = el("td"); td.colSpan = 2; td.className = "sub";
      td.textContent = "No analytics events recorded in this deployment yet.";
      tr.appendChild(td); t.appendChild(tr);
      return;
    }
    for (const ev of events) {
      const tr = el("tr");
      const td1 = el("td"); td1.textContent = ev.ts_utc;
      td1.style.fontFamily = "ui-monospace,SFMono-Regular,Menlo,monospace";
      td1.style.fontSize = "12px"; td1.style.color = "var(--muted)";
      td1.style.width = "220px";
      const td2 = el("td"); td2.textContent = ev.event_name;
      td2.style.fontWeight = "600";
      tr.appendChild(td1); tr.appendChild(td2);
      t.appendChild(tr);
    }
  }


  $("refresh").onclick = load;
  $("since").onchange = load;

  if (!tok()) { showGate(""); } else { showApp(); load(); }
})();
</script>
</body>
</html>
"""
