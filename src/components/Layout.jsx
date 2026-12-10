import { useState } from "react";
import { Menu, ShieldCheck, X } from "lucide-react";
import { getStatus, useAsync } from "../services/api";
export default function Layout({ pages, page, setPage, children }) {
  const [open, setOpen] = useState(false);
  const st = useAsync(getStatus);
  const live = !st.loading && !st.error;
  return (
    <div className="min-h-screen lg:flex">
      <aside className={`fixed inset-y-0 left-0 z-30 w-64 border-r border-white/10 bg-ink/95 p-5 backdrop-blur transition-transform lg:static lg:translate-x-0 ${open ? "translate-x-0" : "-translate-x-full"}`}>
        <div className="mb-8 flex items-center gap-2 text-lg font-extrabold"><span className="grid h-9 w-9 place-items-center rounded-xl bg-gradient-to-br from-electric to-cyan text-ink"><ShieldCheck size={20} /></span>CYBERSHIELD</div>
        <nav className="space-y-1">
          {pages.map((p) => (
            <button key={p.id} onClick={() => { setPage(p.id); setOpen(false); }}
              className={`flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-semibold transition ${page === p.id ? "bg-electric/20 text-cyan shadow-glow" : "text-slate-400 hover:bg-white/5 hover:text-white"}`}>
              <p.icon size={18} />{p.label}</button>
          ))}
        </nav>
        <p className="absolute bottom-5 left-5 right-5 text-xs text-slate-500">Hackathon prototype. Demo and simulated data only.</p>
      </aside>
      {open && <div className="fixed inset-0 z-20 bg-black/60 lg:hidden" onClick={() => setOpen(false)} />}
      <div className="min-w-0 flex-1">
        <header className="sticky top-0 z-10 flex items-center justify-between border-b border-white/10 bg-ink/70 px-4 py-3 backdrop-blur lg:px-8">
          <button className="lg:hidden" aria-label="Menu" onClick={() => setOpen(!open)}>{open ? <X /> : <Menu />}</button>
          <span className="hidden text-sm text-slate-400 lg:block">Intelligent monitoring and verification</span>
          <span className={`flex items-center gap-2 rounded-full px-3 py-1 text-xs font-semibold ${live ? "bg-emerald-500/15 text-emerald-300" : "bg-amber-500/15 text-amber-300"}`}>
            <i className={`h-2 w-2 rounded-full ${live ? "bg-emerald-400" : "bg-amber-400"}`} />{st.loading ? "Checking backend..." : live ? "Backend online" : "Backend offline: simulated data"}</span>
        </header>
        <main className="p-4 lg:p-8">{children}</main>
      </div>
    </div>
  );
}
