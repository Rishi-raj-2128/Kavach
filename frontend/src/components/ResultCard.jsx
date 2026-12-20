import { useState } from "react";
import { ShieldCheck, ShieldAlert, ShieldX, ShieldQuestion, Flag, ChevronDown } from "lucide-react";
import { useT } from "../i18n.jsx";

const STYLE = {
  Safe: { head: "from-emerald-500 to-teal-500", I: ShieldCheck, ik: "i_Safe" },
  Suspicious: { head: "from-amber-500 to-orange-500", I: ShieldAlert, ik: "i_Suspicious" },
  "High Risk": { head: "from-red-500 to-rose-600", I: ShieldX, ik: "i_High" },
};
const sev = (p) => (p >= 25 ? "border-l-red-500 bg-red-50/60" : p >= 10 ? "border-l-amber-400 bg-amber-50/60" : "border-l-slate-300 bg-slate-50");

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
  const { t } = useT(); const d = result.details || {};
  const unverified = result.verdict === "Safe" && d.host && !d.allowlisted;   // clean link, but unknown domain: don't reassure
  const s = unverified ? { head: "from-sky-500 to-blue-600", I: ShieldQuestion, ik: "i_NoSigns" } : STYLE[result.verdict]; const Icon = s.I;
  const [all, setAll] = useState(false); const shown = d.decoded_payload ?? input;
  const top3 = result.flags.slice(0, 3); const rest = result.flags.slice(3);
  const Flags = ({ list }) => <ul className="space-y-2">{list.map((f, i) => (
    <li key={i} className={`border-l-4 rounded-lg p-3 text-sm ${sev(f.points)}`}><b>{f.title}</b><p className="text-slate-600 mt-0.5">{f.explanation}</p></li>))}</ul>;
  return (
    <div className="card !p-0 overflow-hidden">
      <div className={`bg-gradient-to-r ${s.head} text-white px-5 py-5 sm:px-6`} role="status">
        <div className="flex items-center gap-3"><Icon size={40} strokeWidth={2.2} /><h2 className="text-2xl sm:text-3xl font-extrabold leading-tight">{t(unverified ? "NoSigns" : result.verdict)}</h2></div>
        <p className="mt-2 text-white/95 text-sm sm:text-base">{t(s.ik)}</p>
      </div>
      <div className="p-5 sm:p-6 space-y-5">
        {result.flags.length > 0 ? <div><h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-2">{t("why")}</h3><Flags list={top3} /></div>
          : <p className="text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-xl p-3">✓ {t("none")}{d.allowlisted && " (verified domain)"}</p>}
        {shown && <div><h3 className="text-xs font-semibold uppercase tracking-wide text-slate-500 mb-1.5">{t("looked")}</h3><Highlighted text={shown} highlights={result.highlights || []} /></div>}
        <details className="group border border-slate-200 rounded-xl">
          <summary className="flex items-center justify-between cursor-pointer list-none px-4 py-3 text-sm font-medium text-slate-700">{t("tech")} · {result.score}/100<ChevronDown size={16} className="transition group-open:rotate-180" /></summary>
          <div className="px-4 pb-4 space-y-3">
            {rest.length > 0 && <div><button className="text-xs text-indigo-600 underline mb-2" onClick={() => setAll(!all)}>{t("more")} (+{rest.length})</button>{all && <Flags list={rest} />}</div>}
            <div className="text-xs text-slate-500 space-y-0.5">
              <div>Risk score: {result.score}/100 · {result.categories.map((c) => c.replaceAll("_", " ")).join(", ") || "—"}</div>
              {d.domain_age_days != null && <div>Domain age: ~{d.domain_age_days} days</div>}
              {d.domain_age_note && <div>{d.domain_age_note}</div>}
              {d.redirect_chain?.length > 1 && <div className="break-all">Redirects: {d.redirect_chain.join(" → ")}</div>}
              {d.ml_probability != null && <div>ML scam-likelihood: {Math.round(d.ml_probability * 100)}%</div>}
              {d.upi && <div>UPI payee: {d.upi.payee_name || "—"} ({d.upi.payee_vpa || "—"}) {d.upi.amount && `· ₹${d.upi.amount}`}</div>}
              {d.payee_vpa && <div>UPI payee: {d.payee_name || "—"} ({d.payee_vpa}) {d.amount && `· ₹${d.amount}`} {d.note && `· note: ${d.note}`}</div>}
              {d.urls?.map((u, i) => <div key={i} className="break-all">Link: {u.url} → {u.verdict} ({u.score})</div>)}
            </div>
          </div>
        </details>
        {onReport && result.verdict !== "Safe" && <button className="btn-ghost" onClick={onReport}><Flag size={14} />{t("report")}</button>}
      </div>
    </div>
  );
}
