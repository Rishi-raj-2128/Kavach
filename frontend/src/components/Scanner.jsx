import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Link2, MessageSquareWarning, QrCode, Search, Loader2, Lock, Cpu, Eye } from "lucide-react";
import { api } from "../api";
import ResultCard from "./ResultCard.jsx";
import QRScanner from "./QRScanner.jsx";

const TABS = [
  { id: "url", label: "Link", Icon: Link2, ph: "Paste a link, e.g. https://example.com/login",
    ex: [["Fake bank KYC", "http://sbi-kyc-update.top/login"], ["Look-alike brand", "http://paypa1-secure-login.xyz/verify"], ["Legit site", "https://github.com/pallets/flask"]] },
  { id: "sms", label: "Message / UPI", Icon: MessageSquareWarning, ph: "Paste an SMS or WhatsApp message, or a upi://pay string…",
    ex: [["KYC threat", "Dear customer your SBI account will be blocked today. Update KYC immediately: http://sbi-kyc.xyz/u"], ["Refund trap", "Your refund of Rs 4,999 is ready. Share the OTP you just received to receive the amount."], ["Real OTP", "Your OTP for login is 582913. Do not share it with anyone. -ICICI Bank"], ["UPI collect", "upi://collect?pa=refund.helpdesk@ybl&pn=Amazon%20Refund&am=8999&tn=refund"]] },
  { id: "qr", label: "QR code", Icon: QrCode },
];
const TRUST = [[Eye, "Explains every flag"], [Cpu, "Rules + ML hybrid"], [Lock, "QR decoded on your device"]];

export default function Scanner() {
  const [tab, setTab] = useState("url"); const [text, setText] = useState("");
  const [result, setResult] = useState(null); const [shown, setShown] = useState(""); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const nav = useNavigate();

  const run = async (kind, value) => {
    setBusy(true); setErr(""); setResult(null);
    try {
      const body = kind === "url" ? { url: value } : kind === "sms" ? { text: value } : { payload: value };
      setResult(await api(`/scan/${kind}`, { method: "POST", body })); setShown(value);
    } catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  const t = TABS.find((x) => x.id === tab);
  const report = () => nav("/community", { state: { prefill: { kind: tab === "url" ? "url" : result.details?.qr_type === "upi" || result.kind === "upi" ? "upi" : tab === "qr" && result.details?.qr_type === "url" ? "url" : "sms", content: shown.slice(0, 500) } } });

  return (
    <div className="space-y-6">
      <section className="text-center pt-4 pb-2 fade-in">
        <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight">Check before you <span className="bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent">click, reply or pay</span></h1>
        <p className="text-slate-600 mt-2 max-w-xl mx-auto">One scanner for suspicious links, scam messages, UPI requests and QR codes — with plain-English reasons, not cryptic scores.</p>
        <div className="flex flex-wrap justify-center gap-2 mt-4">{TRUST.map(([I, l]) => <span key={l} className="inline-flex items-center gap-1.5 text-xs bg-white border border-slate-200 rounded-full px-3 py-1 text-slate-600"><I size={13} className="text-indigo-500" />{l}</span>)}</div>
      </section>

      <div className="card space-y-4 fade-in">
        <div className="grid grid-cols-3 gap-1 p-1 bg-slate-100 rounded-xl">{TABS.map(({ id, label, Icon }) => (
          <button key={id} onClick={() => { setTab(id); setResult(null); setErr(""); setText(""); }}
            className={`flex items-center justify-center gap-2 rounded-lg py-2 text-sm font-medium transition ${tab === id ? "bg-white shadow text-indigo-700" : "text-slate-500 hover:text-slate-700"}`}><Icon size={16} /><span className="truncate">{label}</span></button>))}</div>

        {tab === "qr" ? <QRScanner onDecoded={(p) => run("qr", p)} onError={setErr} /> : (
          <form onSubmit={(e) => { e.preventDefault(); text.trim() && run(tab, text.trim()); }} className="space-y-3">
            {tab === "url" ? <input className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder={t.ph} maxLength={2048} aria-label="Link to scan" />
              : <textarea className="input h-32 resize-y" value={text} onChange={(e) => setText(e.target.value)} placeholder={t.ph} maxLength={5000} aria-label="Message to scan" />}
            <div className="flex flex-wrap items-center gap-2">
              <button className="btn" disabled={busy || !text.trim()}>{busy ? <Loader2 className="animate-spin" size={16} /> : <Search size={16} />}{busy ? "Scanning…" : "Scan now"}</button>
              <span className="text-xs text-slate-400 ml-1">Try:</span>
              {t.ex.map(([l, v]) => <button type="button" key={l} onClick={() => setText(v)} className="text-xs rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-slate-600 hover:bg-indigo-50 hover:border-indigo-300 hover:text-indigo-700">{l}</button>)}
            </div>
          </form>)}
        {tab === "qr" && busy && <p className="text-sm text-slate-500 flex items-center gap-2"><Loader2 className="animate-spin" size={14} />Analysing…</p>}
        {err && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">{err}</p>}
      </div>

      {busy && tab !== "qr" && <div className="card animate-pulse space-y-3"><div className="h-6 w-1/3 bg-slate-200 rounded" /><div className="h-4 w-2/3 bg-slate-100 rounded" /><div className="h-16 bg-slate-100 rounded-xl" /></div>}
      {result && <div className="fade-in"><ResultCard result={result} input={shown} onReport={report} /></div>}
    </div>
  );
}
