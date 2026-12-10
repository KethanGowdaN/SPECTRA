import { useCallback, useEffect, useState } from "react";
export const BASE = import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

async function request(path) {
  const ctl = new AbortController();
  const timer = setTimeout(() => ctl.abort(), 5000);
  try {
    const r = await fetch(BASE + path, { signal: ctl.signal });
    if (!r.ok) throw new Error(`Server returned ${r.status} for ${path}`);
    return await r.json();
  } catch (e) {
    if (e.name === "AbortError") throw new Error("Request timed out after 5s");
    if (e instanceof TypeError) throw new Error(`Cannot reach backend at ${BASE}. Is it running, and is CORS enabled?`);
    throw e;
  } finally { clearTimeout(timer); }
}
export const getDashboard = () => request("/api/dashboard");
export const getStatus = () => request("/api/status");

// Small hook: { data, error, loading, reload }. Pass a module-level function.
export function useAsync(fn) {
  const [s, set] = useState({ data: null, error: null, loading: true });
  const run = useCallback(() => {
    set((x) => ({ ...x, loading: true }));
    fn().then((data) => set({ data, error: null, loading: false }))
        .catch((e) => set({ data: null, error: e.message, loading: false }));
  }, [fn]);
  useEffect(() => { run(); }, [run]);
  return { ...s, reload: run };
}
