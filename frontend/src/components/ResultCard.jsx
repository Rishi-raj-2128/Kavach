import { ShieldCheck, ShieldAlert, ShieldX, Flag } from "lucide-react";

const STYLE = {
  Safe: { c: "text-emerald-600", bg: "bg-emerald-50 border-emerald-200", bar: "#059669", I: ShieldCheck },
  Suspicious: { c: "text-amber-600", bg: "bg-amber-50 border-amber-200", bar: "#d97706", I: ShieldAlert },
  "High Risk": { c: "text-red-600", bg: "bg-red-50 border-red-200", bar: "#dc2626", I: ShieldX },
};

// Renders text with highlighted spans. React escapes everything: no dangerouslySetInnerHTML.
export function Highlighted({ text, highlights }) {
  const parts = []; let pos = 0;
  [...highlights].sort((a, b) => a.start - b.start).forEach((h, i) => {
    if (h.start < pos) return;
    parts.push(text.slice(pos, h.start));
    parts.push(<mark key={i} title={h.reason} className="bg-red-200 text-red-900 rounded px-0.5">{text.slice(h.start, h.end)}</mark>);
    pos = h.end;
  });
  parts.push(text.slice(pos));
  return <p className="font-mono text-sm break-all whitespace-pre-wrap bg-slate-50 border border-slate-200 rounded-lg p-3">{parts}</p>;
}

export default function ResultCard({ result, input, onReport }) {
  const s = STYLE[result.verdict]; const Icon = s.I; const d = result.details || {};
  const shown = d.decoded_payload ?? input;
  return (
    <div className={`card border ${s.bg} space-y-4`}>
      <div className="flex items-center gap-4">
        <div className="relative w-24 h-24 shrink-0">
          <svg viewBox="0 0 36 36" className="w-24 h-24 -rotate-90">
            <circle cx="18" cy="18" r="15.9" fill="none" stroke="#e2e8f0" strokeWidth="3.5" />
            <circle cx="18" cy="18" r="15.9" fill="none" stroke={s.bar} strokeWidth="3.5" strokeLinecap="round" strokeDasharray={`${result.score} 100`} />
          </svg>
          <div className="absolute inset-0 flex flex-col items-center justify-center"><span className="text-2xl font-bold">{result.score}</span><span className="text-[10px] text-slate-500">/ 100</span></div>
        </div>
        <div>
          <div className={`flex items-center gap-2 text-xl font-bold ${s.c}`}><Icon />{result.verdict}</div>
          <p className="text-sm text-slate-700 mt-1">{result.advice}</p>
          {result.categories?.length > 0 && <div className="flex flex-wrap gap-1 mt-2">{result.categories.map((c) => <span key={c} className="text-xs bg-white border border-slate-300 rounded-full px-2 py-0.5">{c.replaceAll("_", " ")}</span>)}</div>}
        </div>
      </div>

      {shown && <div><h4 className="text-xs font-semibold uppercase text-slate-500 mb-1">What we looked at {result.highlights?.length > 0 && "(suspicious parts highlighted)"}</h4>
        <Highlighted text={shown} highlights={d.decoded_payload ? result.highlights : result.highlights} /></div>}

      {result.flags.length > 0 ? (
        <div><h4 className="text-xs font-semibold uppercase text-slate-500 mb-2">Why this score</h4>
          <ul className="space-y-2">{result.flags.map((f, i) => (
            <li key={i} className="bg-white border border-slate-200 rounded-lg p-3 text-sm">
              <div className="flex justify-between gap-2"><b>{f.title}</b><span className="text-xs text-slate-500 whitespace-nowrap">+{f.points} pts</span></div>
              <p className="text-slate-600 mt-0.5">{f.explanation}</p></li>))}</ul></div>
      ) : <p className="text-sm text-slate-600">No red flags were triggered.{d.allowlisted && " This domain is on our verified allowlist."}</p>}

      <div className="text-xs text-slate-500 space-y-0.5">
        {d.domain_age_days != null && <div>Domain age: ~{d.domain_age_days} days</div>}
        {d.domain_age_note && <div>{d.domain_age_note}</div>}
        {d.redirect_chain?.length > 1 && <div>Redirect chain: {d.redirect_chain.join(" → ")}</div>}
        {d.ml_probability != null && <div>ML model scam-likelihood: {Math.round(d.ml_probability * 100)}%</div>}
        {d.upi && <div>UPI payee: {d.upi.payee_name || "—"} ({d.upi.payee_vpa || "—"}) {d.upi.amount && `· ₹${d.upi.amount}`}</div>}
        {d.payee_vpa && <div>UPI payee: {d.payee_name || "—"} ({d.payee_vpa}) {d.amount && `· ₹${d.amount}`} {d.note && `· note: ${d.note}`}</div>}
        {d.urls?.map((u, i) => <div key={i}>Link in message: {u.url} → {u.verdict} ({u.score})</div>)}
      </div>
      {onReport && result.verdict !== "Safe" && <button className="btn-ghost" onClick={onReport}><Flag size={14} />Report this to the community</button>}
    </div>
  );
}
