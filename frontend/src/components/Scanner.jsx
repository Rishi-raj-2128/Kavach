import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Link2, MessageSquareWarning, QrCode, Search, Loader2 } from "lucide-react";
import { api } from "../api";
import ResultCard from "./ResultCard.jsx";
import QRScanner from "./QRScanner.jsx";

const TABS = [
  { id: "url", label: "URL", Icon: Link2, ph: "https://example.com/login", ex: "http://sbi-kyc-update.top/login" },
  { id: "sms", label: "SMS / WhatsApp / UPI", Icon: MessageSquareWarning, ph: "Paste the message text, or a upi://pay string…", ex: "Dear customer your SBI account will be blocked today. Update KYC immediately: http://sbi-kyc.xyz/u" },
  { id: "qr", label: "QR code", Icon: QrCode },
];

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
    <div className="space-y-5">
      <div><h1 className="text-2xl font-bold">Check before you click, reply or pay</h1>
        <p className="text-slate-600 text-sm">One scanner for suspicious links, scam messages, UPI requests and QR codes — with plain-English reasons.</p></div>
      <div className="card space-y-4">
        <div className="flex flex-wrap gap-2">{TABS.map(({ id, label, Icon }) => (
          <button key={id} onClick={() => { setTab(id); setResult(null); setErr(""); }} className={`btn-ghost ${tab === id ? "!bg-indigo-600 !text-white !border-indigo-600" : ""}`}><Icon size={15} />{label}</button>))}</div>
        {tab === "qr" ? <QRScanner onDecoded={(p) => run("qr", p)} onError={setErr} /> : (
          <form onSubmit={(e) => { e.preventDefault(); text.trim() && run(tab, text.trim()); }} className="space-y-3">
            {tab === "url" ? <input className="input" value={text} onChange={(e) => setText(e.target.value)} placeholder={t.ph} maxLength={2048} />
              : <textarea className="input h-32" value={text} onChange={(e) => setText(e.target.value)} placeholder={t.ph} maxLength={5000} />}
            <div className="flex gap-2 items-center">
              <button className="btn" disabled={busy || !text.trim()}>{busy ? <Loader2 className="animate-spin" size={16} /> : <Search size={16} />}Scan</button>
              <button type="button" className="text-xs text-indigo-600 underline" onClick={() => setText(t.ex)}>Try an example</button></div>
          </form>)}
        {tab === "qr" && busy && <p className="text-sm text-slate-500 flex items-center gap-2"><Loader2 className="animate-spin" size={14} />Analysing…</p>}
        {err && <p role="alert" className="text-sm text-red-600 bg-red-50 border border-red-200 rounded p-2">{err}</p>}
      </div>
      {result && <ResultCard result={result} input={shown} onReport={report} />}
    </div>
  );
}
