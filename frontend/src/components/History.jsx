import { useEffect, useState } from "react";
import { api } from "../api";

const COLOR = { Safe: "bg-emerald-100 text-emerald-700", Suspicious: "bg-amber-100 text-amber-700", "High Risk": "bg-red-100 text-red-700" };
export default function History() {
  const [rows, setRows] = useState(null); const [err, setErr] = useState("");
  useEffect(() => { api("/scan/history").then(setRows).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="text-red-600">{err}</p>;
  if (!rows) return <p>Loading…</p>;
  return (
    <div className="card"><h2 className="text-xl font-bold mb-3">Your scan history</h2>
      {rows.length === 0 ? <p className="text-slate-500 text-sm">No scans yet while signed in.</p> : (
        <div className="overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-slate-500"><th className="py-1">Type</th><th>Input</th><th>Score</th><th>Verdict</th><th>When</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.id} className="border-t"><td className="py-2 uppercase text-xs">{r.kind}</td><td className="max-w-xs truncate font-mono" title={r.input}>{r.input}</td><td>{r.score}</td>
            <td><span className={`px-2 py-0.5 rounded-full text-xs ${COLOR[r.verdict]}`}>{r.verdict}</span></td><td className="text-slate-500">{new Date(r.created_at + "Z").toLocaleString()}</td></tr>)}</tbody></table></div>)}
    </div>
  );
}
