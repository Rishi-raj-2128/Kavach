import { useEffect, useState } from "react";
import { PieChart, Pie, Cell, BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer, Legend } from "recharts";
import { api } from "../api";

const COL = { Safe: "#059669", Suspicious: "#d97706", "High Risk": "#dc2626" };
const Stat = ({ label, value, g }) => <div className={`rounded-2xl p-4 text-center text-white shadow bg-gradient-to-br ${g}`}><div className="text-3xl font-extrabold">{value}</div><div className="text-xs text-white/90">{label}</div></div>;

export default function Analytics() {
  const [d, setD] = useState(null); const [err, setErr] = useState("");
  useEffect(() => { api("/analytics/summary").then(setD).catch((e) => setErr(e.message)); }, []);
  if (err) return <p className="text-red-600">{err}</p>;
  if (!d) return <p>Loading…</p>;
  return (
    <div className="space-y-5"><h2 className="text-xl font-bold">Platform analytics</h2>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3"><Stat g="from-indigo-500 to-blue-500" label="Total scans" value={d.total_scans} /><Stat g="from-rose-500 to-orange-500" label="Blacklisted threats" value={d.blacklist_size} /><Stat g="from-emerald-500 to-teal-500" label="Verified community alerts" value={d.approved_reports} /><Stat g="from-fuchsia-500 to-pink-500" label="High-risk found" value={d.verdicts.find((v) => v.name === "High Risk")?.value ?? 0} /></div>
      <div className="grid md:grid-cols-2 gap-5">
        <div className="card"><h3 className="font-semibold mb-2 text-sm">Verdict distribution</h3><div style={{ height: 240 }}><ResponsiveContainer><PieChart>
          <Pie data={d.verdicts} dataKey="value" nameKey="name" outerRadius={85} label>{d.verdicts.map((v) => <Cell key={v.name} fill={COL[v.name]} />)}</Pie><Tooltip /><Legend /></PieChart></ResponsiveContainer></div></div>
        <div className="card"><h3 className="font-semibold mb-2 text-sm">Top scam categories</h3><div style={{ height: 240 }}>{d.top_categories.length === 0 ? <p className="text-sm text-slate-500">No data yet.</p> :
          <ResponsiveContainer><BarChart data={d.top_categories} layout="vertical" margin={{ left: 40 }}><XAxis type="number" allowDecimals={false} /><YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} tickFormatter={(v) => v.replaceAll("_", " ")} /><Tooltip /><Bar dataKey="value" fill="#d946ef" radius={[0, 6, 6, 0]} /></BarChart></ResponsiveContainer>}</div></div>
        <div className="card md:col-span-2"><h3 className="font-semibold mb-2 text-sm">Scans, last 7 days</h3><div style={{ height: 200 }}><ResponsiveContainer><BarChart data={d.last_7_days}><XAxis dataKey="name" /><YAxis allowDecimals={false} /><Tooltip /><Bar dataKey="value" fill="#f97316" radius={[6, 6, 0, 0]} /></BarChart></ResponsiveContainer></div></div>
      </div></div>
  );
}
