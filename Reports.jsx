import { useMemo, useState } from "react";
import { Download, FilePlus2, Search } from "lucide-react";
import { Badge, Btn, Card, PageHead, SimTag } from "../components/ui.jsx";
import { download, fmt, toCSV } from "../utils.js";

export default function Reports({ events, addEvent }) {
  const [q, setQ] = useState(""), [sev, setSev] = useState("all"), [reports, setReports] = useState([]);
  const list = useMemo(() => events.filter((e) => (sev === "all" || e.sev === sev) && `${e.type} ${e.msg}`.toLowerCase().includes(q.toLowerCase())), [events, q, sev]);
  const rows = (l) => l.map(({ time, type, sev, msg }) => ({ time, type, severity: sev, message: msg, simulated: "yes" }));
  function generate() {
    const counts = list.reduce((a, e) => ((a[e.sev] = (a[e.sev] || 0) + 1), a), {});
    const r = { id: Date.now(), name: `Activity report ${new Date().toLocaleTimeString()}`, total: list.length, counts, data: rows(list) };
    setReports((x) => [r, ...x]); addEvent("Report", `Activity report generated (${list.length} events)`, "low");
  }
  return (
    <>
      <PageHead title="Reports & Activity" sub="Search the event timeline and export reports"><SimTag label="Simulated events" /></PageHead>
      <Card>
        <div className="flex flex-wrap items-center gap-2">
          <div className="relative min-w-48 flex-1"><Search size={16} className="absolute left-3 top-3 text-slate-500" /><input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search events" aria-label="Search events" className="w-full rounded-xl border border-white/15 bg-white/5 py-2.5 pl-9 pr-3 text-sm outline-none focus:border-cyan" /></div>
          <select value={sev} onChange={(e) => setSev(e.target.value)} aria-label="Filter by severity" className="rounded-xl border border-white/15 bg-navy px-3 py-2.5 text-sm">
            {["all", "info", "low", "medium", "high", "critical"].map((s) => <option key={s} value={s}>{s === "all" ? "All severities" : s}</option>)}</select>
          <Btn onClick={generate}><FilePlus2 size={16} />Generate report</Btn>
          <Btn variant="ghost" onClick={() => download("cybershield_events.csv", toCSV(rows(list)), "text/csv")} disabled={!list.length}><Download size={16} />CSV</Btn>
          <Btn variant="ghost" onClick={() => download("cybershield_events.json", JSON.stringify(rows(list), null, 2), "application/json")} disabled={!list.length}><Download size={16} />JSON</Btn>
        </div>
      </Card>
      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2"><h2 className="mb-3 font-bold">Event timeline <span className="text-sm font-normal text-slate-500">({list.length})</span></h2>
          {!list.length ? <p className="py-6 text-center text-sm text-slate-500">No events match your filters.</p> :
            <ol className="relative space-y-4 border-l border-white/15 pl-5">{list.map((e) => (
              <li key={e.id}><i className="absolute -left-1.5 mt-1.5 h-3 w-3 rounded-full bg-electric shadow-glow" />
                <div className="flex flex-wrap items-center gap-2 text-sm"><Badge sev={e.sev}>{e.sev}</Badge><span className="text-xs text-slate-500">{e.type} · {fmt(e.time)}</span></div>
                <p className="mt-1 text-sm">{e.msg}</p></li>))}</ol>}</Card>
        <Card><h2 className="mb-3 font-bold">Generated reports</h2>
          {!reports.length ? <p className="text-sm text-slate-500">None yet. Click "Generate report".</p> :
            <ul className="space-y-3">{reports.map((r) => (
              <li key={r.id} className="rounded-xl border border-white/10 p-3 text-sm"><b>{r.name}</b><p className="text-xs text-slate-400">{r.total} events · {Object.entries(r.counts).map(([k, v]) => `${v} ${k}`).join(", ") || "empty"}</p>
                <Btn variant="ghost" className="mt-2 !px-3 !py-1.5" onClick={() => download(`report_${r.id}.json`, JSON.stringify(r, null, 2), "application/json")}><Download size={14} />Download</Btn></li>))}</ul>}</Card>
      </div>
    </>
  );
}
