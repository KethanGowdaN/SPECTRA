import { useState } from "react";
import { FileText, FlaskConical, LayoutDashboard, QrCode, Radar } from "lucide-react";
import Layout from "./components/Layout.jsx";
import Overview from "./pages/Overview.jsx";
import QRVerify from "./pages/QRVerify.jsx";
import RiskAnalysis from "./pages/RiskAnalysis.jsx";
import SecurityTesting from "./pages/SecurityTesting.jsx";
import Reports from "./pages/Reports.jsx";
import { seedEvents } from "./data/sim.js";

const PAGES = [
  { id: "overview", label: "Overview", icon: LayoutDashboard, C: Overview },
  { id: "qr", label: "QR Verification", icon: QrCode, C: QRVerify },
  { id: "risk", label: "Risk Analysis", icon: Radar, C: RiskAnalysis },
  { id: "testing", label: "Security Testing", icon: FlaskConical, C: SecurityTesting },
  { id: "reports", label: "Reports & Activity", icon: FileText, C: Reports },
];
export default function App() {
  const [page, setPage] = useState("overview");
  const [events, setEvents] = useState(seedEvents);
  const addEvent = (type, msg, sev = "info") => setEvents((e) => [{ id: Date.now() + Math.random(), time: new Date().toISOString(), type, msg, sev, simulated: true }, ...e]);
  const Page = PAGES.find((p) => p.id === page).C;
  return <Layout pages={PAGES} page={page} setPage={setPage}><Page events={events} addEvent={addEvent} setPage={setPage} /></Layout>;
}
