// ALL DATA IN THIS FILE IS SIMULATED (synthetic, for demonstration only).
const ago = (m) => new Date(Date.now() - m * 60000).toISOString();
export const SIM = {
  total_centres: 500, online_centres: 401, approvals: 3, alerts: 7, health: 96,
  activity_chart: ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00"].map((hour, i) => ({ hour, events: [12, 8, 31, 54, 47, 29][i], alerts: [1, 0, 3, 5, 4, 2][i] })),
  severity_chart: [{ name: "Low", count: 18 }, { name: "Medium", count: 9 }, { name: "High", count: 5 }, { name: "Critical", count: 2 }],
};
export function normalizeDashboard(d) {
  let fallback = false;
  const pick = (k) => (d && d[k] != null ? d[k] : ((fallback = true), SIM[k]));
  const out = Object.fromEntries(Object.keys(SIM).map((k) => [k, pick(k)]));
  out.source = !d ? "simulated" : fallback ? "partial" : "live";
  return out;
}
export const seedEvents = [
  ["Login", "Failed login burst from unknown device", "high", 8], ["Release", "Trustee 3 approved release", "info", 21],
  ["QR", "QR token verified for Centre 042", "info", 35], ["Network", "Centre 117 went offline", "medium", 52],
  ["Scan", "Scheduled demo security check completed", "low", 90], ["Login", "Privileged login outside business hours", "critical", 140],
  ["Release", "Release blocked: only 2 of 3 approvals", "medium", 190], ["System", "Backup completed", "low", 260],
].map(([type, msg, sev, m], i) => ({ id: i, time: ago(m), type, msg, sev, simulated: true }));

// Synthetic login/access records for the risk analyzer
export const SAMPLE_ROWS = Array.from({ length: 12 }, (_, i) => ({
  user: `user${i + 1}`, failed_logins: [0, 1, 0, 8, 2, 0, 12, 0, 1, 0, 5, 0][i],
  geo_anomaly: [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0][i], off_hours: [0, 0, 1, 1, 0, 0, 1, 0, 0, 1, 0, 0][i],
  privileged: [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1][i], data_mb: [20, 35, 15, 480, 60, 25, 900, 40, 18, 22, 210, 30][i],
}));
export function parseUpload(text, name) {
  if (name.endsWith(".json")) { const j = JSON.parse(text); if (!Array.isArray(j)) throw new Error("JSON must be an array of records"); return j; }
  const [head, ...lines] = text.trim().split(/\r?\n/);
  const keys = head.split(",").map((k) => k.trim());
  return lines.filter(Boolean).map((l) => Object.fromEntries(l.split(",").map((v, i) => [keys[i], isNaN(v) ? v.trim() : Number(v)])));
}
export function analyzeRisk(rows) {
  if (!rows.length) throw new Error("No records found");
  const n = (v) => Number(v) || 0;
  const scores = rows.map((r) => Math.min(100, Math.min(n(r.failed_logins) * 6, 30) + n(r.geo_anomaly) * 25 + n(r.off_hours) * 15 + n(r.privileged) * 15 + Math.min(n(r.data_mb) / 20, 15)));
  const score = Math.round(0.5 * Math.max(...scores) + 0.5 * (scores.reduce((a, b) => a + b, 0) / scores.length));
  const level = score < 25 ? "Low" : score < 50 ? "Medium" : score < 75 ? "High" : "Critical";
  const c = (k) => rows.filter((r) => n(r[k]) > 0).length;
  const brute = rows.filter((r) => n(r.failed_logins) >= 5).length, heavy = rows.filter((r) => n(r.data_mb) >= 200).length;
  const findings = [], actions = [];
  if (brute) { findings.push(`${brute} account(s) with 5+ failed logins (possible brute force)`); actions.push("Enable account lockout and MFA for affected users."); }
  if (c("geo_anomaly")) { findings.push(`${c("geo_anomaly")} login(s) from unusual locations`); actions.push("Require step-up verification for new locations."); }
  if (c("off_hours")) { findings.push(`${c("off_hours")} access event(s) outside business hours`); actions.push("Review off-hours access and alert on privileged activity."); }
  if (heavy) { findings.push(`${heavy} account(s) transferred 200 MB or more`); actions.push("Inspect large transfers for possible data exfiltration."); }
  if (!findings.length) { findings.push("No notable risk indicators found"); actions.push("Keep monitoring and review logs weekly."); }
  return { score, level, findings, actions, count: rows.length };
}
export const CHECKS = [
  { id: "api", name: "Backend service reachable", real: true, rec: "Start the FastAPI backend: uvicorn main:app --reload" },
  { id: "auth", name: "Release requires 3-of-5 trustee approval", pass: true },
  { id: "qr", name: "QR tokens carry an expiry time", pass: true },
  { id: "log", name: "Audit logging enabled", pass: true },
  { id: "hdr", name: "Security headers on demo app", pass: false, rec: "Add Content-Security-Policy and X-Content-Type-Options headers." },
  { id: "rate", name: "Login rate limiting", pass: false, rec: "Add rate limiting (for example slowapi) on auth endpoints." },
  { id: "cors", name: "CORS limited to known origins", pass: false, rec: "Replace allow_origins=['*'] with the frontend origin." },
];
