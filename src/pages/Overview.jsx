import { Activity, BellRing, Building2, HeartPulse, UserCheck, Wifi } from "lucide-react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Badge, Btn, Card, ErrorBox, PageHead, SimTag, Spinner, Stat } from "../components/ui.jsx";
import { getDashboard, useAsync } from "../services/api.js";
import { normalizeDashboard } from "../data/sim.js";
import { fmt } from "../utils.js";
const tip = { contentStyle: { background: "#0a1128", border: "1px solid #ffffff22", borderRadius: 12 } };

export default function Overview({ events, setPage }) {
  const { data, error, loading, reload } = useAsync(getDashboard);
  if (loading) return <Spinner text="Loading dashboard..." />;
  const d = normalizeDashboard(data);
  return (
    <>
      <PageHead title="Security Overview" sub="Live status of centres, approvals and alerts">
        <div className="flex items-center gap-2">{d.source !== "live" && <SimTag label={d.source === "partial" ? "Partly simulated" : "Simulated data"} />}<Btn variant="ghost" onClick={reload}>Refresh</Btn></div>
      </PageHead>
      {error && <div className="mb-4"><ErrorBox message={`${error} Showing simulated data instead.`} onRetry={reload} /></div>}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        <Stat icon={Building2} label="Security centres" value={d.total_centres} hint="Registered centres" />
        <Stat icon={Wifi} tone="text-emerald-400" label="Online centres" value={d.online_centres} hint={`${Math.round((d.online_centres / d.total_centres) * 100)}% reachable`} />
        <Stat icon={UserCheck} tone="text-cyan" label="Trustee approvals" value={`${d.approvals} / 5`} hint={d.approvals >= 3 ? "Release unlocked" : "Need 3 to release"} />
        <Stat icon={BellRing} tone="text-amber-400" label="Active alerts" value={d.alerts} hint="Needs review" />
        <Stat icon={HeartPulse} tone="text-emerald-400" label="System health" value={`${d.health}%`} hint="All core services" />
        <Stat icon={Activity} tone="text-electric" label="Events logged" value={events.length} hint="This session" />
      </div>
      <div className="mt-6 grid gap-4 xl:grid-cols-3">
        <Card className="xl:col-span-2"><h2 className="mb-3 font-bold">Security activity (24h)</h2>
          <div className="h-64"><ResponsiveContainer><AreaChart data={d.activity_chart}><defs><linearGradient id="g" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#2b7fff" stopOpacity={0.5} /><stop offset="100%" stopColor="#2b7fff" stopOpacity={0} /></linearGradient></defs>
            <CartesianGrid stroke="#ffffff12" /><XAxis dataKey="hour" stroke="#94a3b8" fontSize={12} /><YAxis stroke="#94a3b8" fontSize={12} /><Tooltip {...tip} />
            <Area dataKey="events" stroke="#2b7fff" fill="url(#g)" strokeWidth={2} /><Area dataKey="alerts" stroke="#22d3ee" fill="none" strokeWidth={2} /></AreaChart></ResponsiveContainer></div></Card>
        <Card><h2 className="mb-3 font-bold">Alerts by severity</h2>
          <div className="h-64"><ResponsiveContainer><BarChart data={d.severity_chart}><CartesianGrid stroke="#ffffff12" /><XAxis dataKey="name" stroke="#94a3b8" fontSize={12} /><YAxis stroke="#94a3b8" fontSize={12} /><Tooltip {...tip} /><Bar dataKey="count" fill="#22d3ee" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></Card>
      </div>
      <Card className="mt-6"><div className="mb-3 flex items-center justify-between"><h2 className="font-bold">Recent security activity</h2><Btn variant="ghost" onClick={() => setPage("reports")}>View all</Btn></div>
        <ul className="divide-y divide-white/10">{events.slice(0, 6).map((e) => (
          <li key={e.id} className="flex flex-wrap items-center gap-3 py-2.5 text-sm"><Badge sev={e.sev}>{e.sev}</Badge><span className="flex-1">{e.msg}</span><span className="text-xs text-slate-500">{fmt(e.time)}</span></li>))}</ul></Card>
    </>
  );
}
