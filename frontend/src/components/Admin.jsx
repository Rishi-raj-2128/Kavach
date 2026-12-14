import { useEffect, useState } from "react";
import { Check, X } from "lucide-react";
import { api } from "../api";

export default function Admin() {
  const [pending, setPending] = useState([]); const [bl, setBl] = useState([]); const [msg, setMsg] = useState("");
  const load = () => { api("/admin/reports").then(setPending).catch((e) => setMsg(e.message)); api("/admin/blacklist").then(setBl).catch(() => {}); };
  useEffect(load, []);
  const act = async (id, a) => { setMsg(""); try { const r = await api(`/admin/reports/${id}/${a}`, { method: "POST" }); setMsg(a === "approve" ? `Approved${r.blacklisted_indicator ? ` — blacklisted ${r.blacklisted_indicator}` : ""}` : "Rejected"); } catch (e) { setMsg(e.message); } load(); };
  return (
    <div className="space-y-5">
      <div className="card"><h2 className="text-xl font-bold mb-3">Pending reports ({pending.length})</h2>
        {msg && <p className="text-sm text-indigo-700 mb-2" role="status">{msg}</p>}
        {pending.length === 0 ? <p className="text-sm text-slate-500">Queue is empty 🎉</p> : pending.map((r) => (
          <div key={r.id} className="border-t py-3 flex flex-wrap gap-3 justify-between">
            <div className="min-w-0"><span className="text-xs uppercase bg-slate-100 rounded px-2 py-0.5">{r.kind}</span> <span className="text-xs text-slate-500">{r.category.replaceAll("_", " ")}</span>
              <p className="font-mono text-sm break-all">{r.content}</p>{r.description && <p className="text-sm text-slate-600">{r.description}</p>}</div>
            <div className="flex gap-2"><button className="btn" onClick={() => act(r.id, "approve")}><Check size={14} />Approve</button><button className="btn-ghost" onClick={() => act(r.id, "reject")}><X size={14} />Reject</button></div></div>))}</div>
      <div className="card"><h2 className="text-xl font-bold mb-3">Threat blacklist ({bl.length})</h2>
        {bl.map((b) => <div key={b.id} className="text-sm border-t py-1 flex justify-between"><span className="font-mono">{b.indicator}</span><span className="text-slate-500">{b.kind} · {b.category.replaceAll("_", " ")}</span></div>)}</div>
    </div>
  );
}
