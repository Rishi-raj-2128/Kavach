import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ClipboardPaste, QrCode, Search, Loader2, Lock } from "lucide-react";
import { api } from "../api";
import { useT } from "../i18n.jsx";
import ResultCard from "./ResultCard.jsx";
import QRScanner from "./QRScanner.jsx";

const EX = [["Fake KYC", "Dear customer your SBI account will be blocked today. Update KYC immediately: http://sbi-kyc.xyz/u"], ["Look-alike link", "http://paypa1-secure-login.xyz/verify"],
  ["Refund trap", "Your refund of Rs 4,999 is ready. Share the OTP you just received to receive the amount."], ["Real OTP", "Your OTP for login is 582913. Do not share it with anyone. -ICICI Bank"], ["UPI collect", "upi://collect?pa=refund.helpdesk@ybl&pn=Amazon%20Refund&am=8999&tn=refund"]];

// One smart box: decide which engine to call from what was pasted.
export const detect = (v) => /^upi:\/\//i.test(v) ? "qr" : !/\s/.test(v) && (/^(https?:\/\/|www\.)/i.test(v) || /^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(v)) ? "url" : "sms";

export default function Scanner() {
  const { t } = useT(); const nav = useNavigate();
  const [text, setText] = useState(""); const [showQr, setShowQr] = useState(false);
  const [result, setResult] = useState(null); const [shown, setShown] = useState(""); const [kind, setKind] = useState("url"); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);

  const run = async (k, value) => {
    setBusy(true); setErr(""); setResult(null);
    try { setResult(await api(`/scan/${k}`, { method: "POST", body: k === "url" ? { url: value } : k === "sms" ? { text: value } : { payload: value } })); setShown(value); setKind(k); }
    catch (e) { setErr(e.message); } finally { setBusy(false); }
  };
  const paste = async () => { try { setText((await navigator.clipboard.readText()).slice(0, 5000)); } catch { setErr("Clipboard blocked — long-press the box and paste instead."); } };
  const report = () => nav("/community", { state: { prefill: { kind: kind === "url" ? "url" : result.details?.qr_type === "upi" ? "upi" : result.details?.qr_type === "url" ? "url" : "sms", content: shown.slice(0, 500) } } });

  return (
    <div className="space-y-5">
      <section className="text-center pt-2 fade-in">
        <h1 className="text-3xl sm:text-4xl font-extrabold tracking-tight">{t("h1a")} <span className="bg-gradient-to-r from-indigo-600 to-violet-600 bg-clip-text text-transparent">{t("h1b")}</span></h1>
        <p className="text-slate-600 mt-2 max-w-xl mx-auto">{t("sub")}</p>
      </section>
      <div className="card space-y-3 fade-in">
        <form onSubmit={(e) => { e.preventDefault(); const v = text.trim(); v && run(detect(v), v); }} className="space-y-3">
          <textarea className="input h-28 resize-y text-base" value={text} onChange={(e) => setText(e.target.value)} placeholder={t("ph")} maxLength={5000} aria-label={t("ph")} />
          <div className="flex gap-2">
            <button type="button" className="btn-ghost" onClick={paste}><ClipboardPaste size={16} />{t("paste")}</button>
            <button type="button" className={`btn-ghost ${showQr ? "!bg-indigo-50 !border-indigo-300" : ""}`} onClick={() => setShowQr(!showQr)}><QrCode size={16} />{t("qr")}</button>
            <button className="btn flex-1" disabled={busy || !text.trim()}>{busy ? <Loader2 className="animate-spin" size={16} /> : <Search size={16} />}{busy ? t("scanning") : t("scan")}</button>
          </div>
        </form>
        {showQr && <QRScanner onDecoded={(p) => run("qr", p)} onError={setErr} />}
        <div className="flex flex-wrap items-center gap-1.5"><span className="text-xs text-slate-400">{t("try")}</span>
          {EX.map(([l, v]) => <button key={l} type="button" onClick={() => setText(v)} className="text-xs rounded-full border border-slate-200 bg-slate-50 px-3 py-1.5 text-slate-600 hover:bg-indigo-50 hover:border-indigo-300">{l}</button>)}</div>
        <p className="text-xs text-slate-500 flex items-center gap-1.5"><Lock size={12} className="text-emerald-600" />{t("trust")}</p>
        {err && <p role="alert" className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-xl p-3">{err}</p>}
      </div>
      {busy && <div className="card animate-pulse space-y-3"><div className="h-10 w-1/2 bg-slate-200 rounded" /><div className="h-4 w-3/4 bg-slate-100 rounded" /><div className="h-16 bg-slate-100 rounded-xl" /></div>}
      {result && <div className="fade-in"><ResultCard result={result} input={shown} onReport={report} /></div>}
    </div>
  );
}
