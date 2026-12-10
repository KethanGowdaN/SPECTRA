import { useRef, useState } from "react";
import { Lightbulb, Play, Upload } from "lucide-react";
import { Badge, Btn, Card, ErrorBox, PageHead, SimTag, Spinner } from "../components/ui.jsx";
import { analyzeRisk, parseUpload, SAMPLE_ROWS } from "../data/sim.js";
import { download, toCSV } from "../utils.js";
const TONE = { Low: ["low", "#34d399"], Medium: ["medium", "#fbbf24"], High: ["high", "#fb923c"], Critical: ["critical", "#f87171"] };

export default function RiskAnalysis({ addEvent }) {
  const [rows, setRows] = useState(null), [name, setName] = useState("");
  const [res, setRes] = useState(null), [err, setErr] = useState(""), [busy, setBusy] = useState(false);
  const file = useRef(null);
  const load = (r, n) => { setRows(r); setName(n); setRes(null); setErr(""); };
  function onFile(e) {
    const f = e.target.files[0]; if (!f) return;
    f.text().then((t) => load(parseUpload(t, f.name.toLowerCase()), f.name)).catch((x) => setErr(`Could not read file: ${x.message}`));
    e.target.value = "";
  }
  function run() {
    setBusy(true); setErr("");
    setTimeout(() => {
      try { const r = analyzeRisk(rows); setRes(r); addEvent("Risk", `Risk analysis: ${r.level} (${r.score}/100) on ${r.count} synthetic records`, TONE[r.level][0]); }
      catch (x) { setErr(x.message); }
      setBusy(false);
    }, 800);
  }
  const [sev, color] = res ? TONE[res.level] : [];
  return (
    <>
      <PageHead title="Risk Analysis" sub="Upload synthetic access records and score the risk"><SimTag label="Synthetic sample data only" /></PageHead>
      <Card>
        <div className="flex flex-wrap items-center gap-2">
          <input ref={file} type="file" accept=".csv,.json" className="hidden" onChange={onFile} />
          <Btn variant="ghost" onClick={() => file.current.click()}><Upload size={16} />Upload CSV or JSON</Btn>
          <Btn variant="ghost" onClick={() => load(SAMPLE_ROWS, "sample_access_log (synthetic)")}>Load sample data</Btn>
          <Btn variant="ghost" onClick={() => download("sample_access_log.csv", toCSV(SAMPLE_ROWS), "text/csv")}>Download sample CSV</Btn>
          <Btn onClick={run} disabled={!rows || busy} className="ml-auto"><Play size={16} />Analyze</Btn>
        </div>
        <p className="mt-3 text-sm text-slate-400">{rows ? `${name}: ${rows.length} records loaded` : "Columns: user, failed_logins, geo_anomaly, off_hours, privileged, data_mb"}</p>
        {err && <div className="mt-3"><ErrorBox message={err} /></div>}
      </Card>
      {busy && <Spinner text="Analyzing records..." />}
      {res && !busy && (
        <div className="mt-4 grid gap-4 lg:grid-cols-3">
          <Card className="text-center"><h2 className="font-bold">Risk score</h2>
            <div className="relative mx-auto my-3 h-40 w-40"><svg viewBox="0 0 120 120" className="-rotate-90"><circle cx="60" cy="60" r="52" fill="none" stroke="#ffffff15" strokeWidth="10" />
              <circle cx="60" cy="60" r="52" fill="none" stroke={color} strokeWidth="10" strokeLinecap="round" strokeDasharray={`${(res.score / 100) * 327} 327`} /></svg>
              <div className="absolute inset-0 grid place-items-center text-4xl font-extrabold">{res.score}</div></div>
            <Badge sev={sev}>{res.level}</Badge>
            <div className="mt-4 flex justify-center gap-1 text-[10px] text-slate-400">{["Low", "Medium", "High", "Critical"].map((l) => <span key={l} className={`rounded px-2 py-1 ${l === res.level ? "bg-white/15 font-bold text-white" : "bg-white/5"}`}>{l}</span>)}</div></Card>
          <Card><h2 className="mb-3 font-bold">Detected risks</h2><ul className="list-disc space-y-2 pl-5 text-sm text-slate-300">{res.findings.map((f) => <li key={f}>{f}</li>)}</ul></Card>
          <Card><h2 className="mb-3 flex items-center gap-2 font-bold"><Lightbulb size={16} className="text-cyan" />Recommended actions</h2><ul className="list-disc space-y-2 pl-5 text-sm text-slate-300">{res.actions.map((f) => <li key={f}>{f}</li>)}</ul></Card>
        </div>
      )}
    </>
  );
}
