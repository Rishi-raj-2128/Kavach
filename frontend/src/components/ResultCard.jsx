import { useEffect, useState } from "react";
import { ShieldCheck, ShieldAlert, ShieldX, Flag } from "lucide-react";

const STYLE = {
  Safe: { c: "text-emerald-700", head: "from-emerald-500 to-teal-500", bar: "#10b981", I: ShieldCheck },
  Suspicious: { c: "text-amber-700", head: "from-amber-500 to-orange-500", bar: "#f59e0b", I: ShieldAlert },
  "High Risk": { c: "text-red-700", head: "from-red-500 to-rose-600", bar: "#ef4444", I: ShieldX },
};
const sev = (p) => (p >= 25 ? "border-l-red-500 bg-red-50/50" : p >= 10 ? "border-l-amber-400 bg-amber-50/50" : "border-l-slate-300 bg-slate-50");

// Renders text with highlighted spans. React escapes everything: no dangerouslySetInnerHTML.
export function Highlighted({ text, highlights }) {
  const parts = []; let pos = 0;
  [...highlights].sort((a, b) => a.start - b.start).forEach((h, i) => {
    if (h.start < pos) return;
    parts.push(text.slice(pos, h.start));
    parts.push(<mark key={i} title={h.reason} className="bg-red-200/80 text-red-900 rounded px-1 py-0.5 underline decoration-red-400 decoration-wavy underline-offset-2">{text.slice(h.start, h.end)}</mark>);
    pos = h.end;
  });
  parts.push(text.slice(pos));
  return <p className="font-mono text-sm break-all whitespace-pre-wrap bg-slate-50 border border-slate-200 rounded-xl p-3 leading-relaxed">{parts}</p>;
}

export default function ResultCard({ result, input, onReport }) {
  const s = STYLE[result.verdict]; const Icon = s.I; const d = result.details || {};
  const shown = d.decoded_payload ?? input;
  const [fill, setFill] = useState(0);
  useEffect(() => { setFill(0); const t = setTimeout(() => setFill(result.score), 60); return () => clearTimeout(t); }, [result]);
  return (
    <div className="card !p-0 overflow-hidden">
      <div className={`bg-gradient-to-r ${s.head} text-white px-6 py-4 flex items-center gap-3`}>
        <Icon size={28} /><div><div className="text-xl font-extrabold leading-tight">{result.verdict}</div><div className="text-xs text-white/85">Risk score {result.score} / 100</div></div>
      </div>
      <div className="p-5 sm:p-6 space-y-5">
        <div className="flex items-center gap-5">
          <div className="relative w-28 h-28 shrink-0">
            <svg viewBox="0 0 36 36" className="w-28 h-28 -rotate-90"><circle cx="18" cy="18" r="15.9" fill="none" stroke="#e2e8f0" strokeWidth="3.2" />
              <circle cx="18" cy="18" r="15.9" fill="none" stroke={s.bar} strokeWidth="3.2" strokeLinecap="round" strokeDasharray={`${fill} 100`} style={{ transition: "stroke-dasharray .9s ease-out" }} /></svg>
            <div className="absolute inset-0 grid place-items-center"><span className={`text-3xl font-extrabold ${s.c}`}>{result.score}</span></div>
          </div>
          <div className="min-w-0"><p className="text-sm text-slate-700">{result.advice}</p>
            {result.categories?.length > 0 && <div className="flex flex-wrap gap-1.5 mt-2">{result.categories.map((c) => <span key={c} className="text-xs bg-slate-100 border border-slate-200 rounded-full px-2.5 py-0.5 capitalize">{c.replaceAll("_", " ")}</span>)}</div>}</div>
        </div>

        {shown && <div><h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">What we looked at {result.highlights?.length > 0 && <span className="normal-case text-red-600">· suspicious parts underlined (hover for why)</span>}</h4>
          <Highlighted text={shown} highlights={result.highlights || []} /></div>}

        {result.flags.length > 0 ? (
          <div><h4 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">Why this score</h4>
            <ul className="space-y-2">{result.flags.map((f, i) => (
              <li key={i} className={`border-l-4 rounded-lg p-3 text-sm ${sev(f.points)}`}>
                <div className="flex justify-between gap-2"><b>{f.title}</b><span className="text-xs font-semibold text-slate-600 bg-white border rounded-full px-2 py-0.5 h-fit whitespace-nowrap">+{f.points}</span></div>
                <p className="text-slate-600 mt-0.5">{f.explanation}</p></li>))}</ul></div>
        ) : <p className="text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-xl p-3">✓ No red flags were triggered.{d.allowlisted && " This domain is on our verified allowlist."}</p>}

        <div className="text-xs text-slate-500 space-y-0.5 border-t pt-3">
          {d.domain_age_days != null && <div>Domain age: ~{d.domain_age_days} days</div>}
          {d.domain_age_note && <div>{d.domain_age_note}</div>}
          {d.redirect_chain?.length > 1 && <div className="break-all">Redirect chain: {d.redirect_chain.join(" → ")}</div>}
          {d.ml_probability != null && <div>ML scam-likelihood: {Math.round(d.ml_probability * 100)}%</div>}
          {d.upi && <div>UPI payee: {d.upi.payee_name || "—"} ({d.upi.payee_vpa || "—"}) {d.upi.amount && `· ₹${d.upi.amount}`}</div>}
          {d.payee_vpa && <div>UPI payee: {d.payee_name || "—"} ({d.payee_vpa}) {d.amount && `· ₹${d.amount}`} {d.note && `· note: ${d.note}`}</div>}
          {d.urls?.map((u, i) => <div key={i} className="break-all">Link in message: {u.url} → {u.verdict} ({u.score})</div>)}
        </div>
        {onReport && result.verdict !== "Safe" && <button className="btn-ghost" onClick={onReport}><Flag size={14} />Report this to the community</button>}
      </div>
    </div>
  );
}
