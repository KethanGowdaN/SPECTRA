import { useState } from "react";
import { CheckCircle2, Download, Play, XCircle } from "lucide-react";
import { Btn, Card, PageHead, SimTag, Spinner } from "../components/ui.jsx";
import { CHECKS } from "../data/sim.js";
import { getStatus } from "../services/api.js";
import { download } from "../utils.js";
const wait = (ms) => new Promise((r) => setTimeout(r, ms));

export default function SecurityTesting({ addEvent }) {
  const [results, setResults] = useState([]), [running, setRunning] = useState(false), [done, setDone] = useState(false);
  async function run() {
    setRunning(true); setDone(false); setResults([]);
    for (const c of CHECKS) {
      await wait(450);
      let pass = c.pass;
      if (c.real) pass = await getStatus().then(() => true).catch(() => false);   // the only real call: our own local backend
      setResults((r) => [...r, { ...c, pass }]);
    }
    setRunning(false); setDone(true);
  }
  const failed = results.filter((r) => !r.pass);
  function report() {
    const lines = ["CYBERSHIELD DEMO SECURITY REPORT", `Generated: ${new Date().toLocaleString()}`, "Scope: local demo application only. Most checks are simulated.", "",
      `Passed: ${results.length - failed.length}  Failed: ${failed.length}`, "", ...results.map((r) => `[${r.pass ? "PASS" : "FAIL"}] ${r.name}${r.real ? "" : " (simulated)"}${r.pass ? "" : "\n       Fix: " + r.rec}`)];
    download("cybershield_demo_security_report.txt", lines.join("\n"));
    addEvent("Report", `Demo security report generated (${failed.length} failed checks)`, failed.length ? "medium" : "low");
  }
  return (
    <>
      <PageHead title="Security Testing" sub="Runs checks against our own local demo application only"><SimTag label="Mostly simulated checks" /></PageHead>
      <Card>
        <div className="flex flex-wrap items-center gap-2"><Btn onClick={run} disabled={running}><Play size={16} />{running ? "Running..." : "Run demo security check"}</Btn>
          <Btn variant="ghost" onClick={report} disabled={!done}><Download size={16} />Generate report</Btn>
          {done && <span className="ml-auto text-sm text-slate-300"><b className="text-emerald-300">{results.length - failed.length} passed</b> / <b className="text-red-300">{failed.length} failed</b></span>}</div>
        <p className="mt-3 text-xs text-slate-500">Only "Backend service reachable" makes a real request, to your own FastAPI server. The other checks are scripted for demonstration.</p>
      </Card>
      <div className="mt-4 space-y-3">
        {results.map((r) => (
          <Card key={r.id} className="!p-4"><div className="flex items-start gap-3">
            {r.pass ? <CheckCircle2 className="mt-0.5 text-emerald-400" size={20} /> : <XCircle className="mt-0.5 text-red-400" size={20} />}
            <div className="flex-1"><div className="font-semibold">{r.name} {!r.real && <span className="text-xs font-normal text-slate-500">(simulated)</span>}</div>
              {!r.pass && <p className="mt-1 text-sm text-slate-400">Recommendation: {r.rec}</p>}</div>
            <span className={`text-xs font-bold ${r.pass ? "text-emerald-300" : "text-red-300"}`}>{r.pass ? "PASSED" : "FAILED"}</span></div></Card>))}
        {running && <Spinner text="Running checks..." />}
        {!running && !results.length && <p className="text-sm text-slate-500">No results yet. Click the button above.</p>}
      </div>
    </>
  );
}
