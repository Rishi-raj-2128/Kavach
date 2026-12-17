import { useEffect, useState } from "react";
import { api } from "../api";
import { useT } from "../i18n.jsx";

const COLOR = { Safe: "bg-emerald-100 text-emerald-700", Suspicious: "bg-amber-100 text-amber-700", "High Risk": "bg-red-100 text-red-700" };
const Pill = ({ v, t }) => <span className={`px-2.5 py-0.5 rounded-full text-xs font-medium whitespace-nowrap ${COLOR[v]}`}>{t(v)}</span>;

export default function History() {
  const { t } = useT(); const [rows, setRows] = useState(null); const [err, setErr] = useState("");
  useEffect(() => { api("/scan/history").then(setRows).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="text-red-600">{err}</p>;
  if (!rows) return <p className="text-slate-500">…</p>;
  const when = (r) => new Date(r.created_at + "Z").toLocaleString();
  return (
    <div className="space-y-3"><h2 className="text-xl font-bold">{t("h_title")}</h2>
      {rows.length === 0 ? <div className="card text-center text-sm text-slate-500 py-10">{t("h_empty")}</div> : (<>
        {/* phones: stacked cards */}
        <div className="space-y-2 md:hidden">{rows.map((r) => (
          <div key={r.id} className="card !p-4"><div className="flex items-center justify-between gap-2"><Pill v={r.verdict} t={t} /><span className="text-xs text-slate-500">{r.kind.toUpperCase()} · {r.score}/100</span></div>
            <p className="font-mono text-sm break-all mt-2 line-clamp-3">{r.input}</p><p className="text-xs text-slate-400 mt-1">{when(r)}</p></div>))}</div>
        {/* desktop: table */}
        <div className="card hidden md:block overflow-x-auto"><table className="w-full text-sm"><thead><tr className="text-left text-slate-500"><th className="py-1">Type</th><th>Input</th><th>Score</th><th>Verdict</th><th>{t("h_when")}</th></tr></thead>
          <tbody>{rows.map((r) => <tr key={r.id} className="border-t"><td className="py-2 uppercase text-xs">{r.kind}</td><td className="max-w-xs truncate font-mono" title={r.input}>{r.input}</td><td>{r.score}</td><td><Pill v={r.verdict} t={t} /></td><td className="text-slate-500">{when(r)}</td></tr>)}</tbody></table></div></>)}
    </div>
  );
}
