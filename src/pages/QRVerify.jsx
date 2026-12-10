import { useEffect, useRef, useState } from "react";
import QRCode from "qrcode";
import { Camera, CameraOff, CheckCircle2, RefreshCw, ScanLine, ShieldX } from "lucide-react";
import { Btn, Card, PageHead, SimTag, Spinner } from "../components/ui.jsx";
const newToken = () => `CYBERSHIELD|CENTRE-042|${Date.now().toString(36)}`;

export default function QRVerify({ addEvent }) {
  const [token, setToken] = useState(newToken);
  const [img, setImg] = useState("");
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [cam, setCam] = useState({ on: false, error: "" });
  const video = useRef(null), stream = useRef(null), timer = useRef(null);

  useEffect(() => { QRCode.toDataURL(token, { width: 240, margin: 1, color: { dark: "#050914", light: "#ffffff" } }).then(setImg); }, [token]);
  useEffect(() => stop, []);

  function verify(text) {
    setBusy(true); setResult(null);
    setTimeout(() => {   // simulated verification delay
      const ok = text === token;
      const r = ok ? { ok, msg: "Token matches the issued code for Centre 042. Access approved." } : { ok, msg: text.startsWith("CYBERSHIELD|") ? "Token was not issued by this system or has been replaced. Access rejected." : "Not a CYBERSHIELD token. Access rejected." };
      setResult(r); setBusy(false);
      addEvent("QR", `QR verification ${ok ? "approved" : "rejected"} (simulated)`, ok ? "info" : "high");
    }, 900);
  }
  async function start() {
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { facingMode: "environment" } });
      setCam({ on: true, error: "" });
      setTimeout(() => {
        video.current.srcObject = stream.current; video.current.play();
        if ("BarcodeDetector" in window) {
          const det = new window.BarcodeDetector({ formats: ["qr_code"] });
          timer.current = setInterval(async () => { const c = await det.detect(video.current).catch(() => []); if (c[0]) { stop(); verify(c[0].rawValue); } }, 600);
        }
      }, 50);
    } catch (e) { setCam({ on: false, error: e.name === "NotAllowedError" ? "Camera permission was denied. Allow camera access in the browser, or use the simulated scan buttons." : "No camera available. Use the simulated scan buttons." }); }
  }
  function stop() { clearInterval(timer.current); stream.current?.getTracks().forEach((t) => t.stop()); stream.current = null; setCam((c) => ({ ...c, on: false })); }

  return (
    <>
      <PageHead title="QR Verification" sub="Issue a code, then scan or simulate a scan to verify it"><SimTag label="Simulated verification" /></PageHead>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card><h2 className="mb-3 font-bold">Issued QR code</h2>
          <div className="grid place-items-center rounded-xl bg-white/5 p-4">{img && <img src={img} alt="Issued QR code" className="rounded-lg" width={240} height={240} />}</div>
          <p className="mt-3 break-all font-mono text-xs text-slate-400">{token}</p>
          <div className="mt-3 flex flex-wrap gap-2"><Btn variant="ghost" onClick={() => { setToken(newToken()); setResult(null); }}><RefreshCw size={16} />New code</Btn>
            <Btn onClick={() => verify(token)} disabled={busy}><ScanLine size={16} />Simulate valid scan</Btn>
            <Btn variant="ghost" onClick={() => verify(token + "x")} disabled={busy}>Simulate tampered scan</Btn></div></Card>
        <Card><h2 className="mb-3 font-bold">Scanner</h2>
          <div className="grid aspect-video place-items-center overflow-hidden rounded-xl border border-white/10 bg-black/40">
            {cam.on ? <video ref={video} muted playsInline className="h-full w-full object-cover" /> : <div className="text-center text-sm text-slate-500"><Camera className="mx-auto mb-2" />Camera is off</div>}</div>
          {cam.error && <p role="alert" className="mt-3 text-sm text-amber-300">{cam.error}</p>}
          {cam.on && !("BarcodeDetector" in window) && <p className="mt-3 text-xs text-slate-400">This browser cannot decode QR codes from video. Use the simulated scan buttons.</p>}
          <div className="mt-3">{cam.on ? <Btn variant="ghost" onClick={stop}><CameraOff size={16} />Stop camera</Btn> : <Btn onClick={start}><Camera size={16} />Start camera</Btn>}</div>
          <div className="mt-5" aria-live="polite">
            {busy && <Spinner text="Verifying token..." />}
            {result && <div className={`flex items-start gap-3 rounded-xl border p-4 ${result.ok ? "border-emerald-400/40 bg-emerald-500/10 text-emerald-200" : "border-red-400/40 bg-red-500/10 text-red-200"}`}>
              {result.ok ? <CheckCircle2 /> : <ShieldX />}<div><b>{result.ok ? "APPROVED" : "REJECTED"}</b><p className="text-sm">{result.msg}</p></div></div>}
            {!busy && !result && <p className="text-sm text-slate-500">No verification yet.</p>}</div></Card>
      </div>
    </>
  );
}
