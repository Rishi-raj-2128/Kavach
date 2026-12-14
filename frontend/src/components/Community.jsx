import { useEffect, useState } from "react";
import { useLocation, Link } from "react-router-dom";
import { ThumbsUp, Send } from "lucide-react";
import { api } from "../api";
import { useAuth } from "../auth.jsx";

const CATS = ["phishing_url", "typosquatting", "kyc_scam", "courier_scam", "electricity_scam", "otp_refund_trap", "impersonation", "prize_lottery", "job_investment", "authority_threat", "upi_fraud", "other"];

export default function Community() {
  const { user } = useAuth(); const { state } = useLocation();
  const [feed, setFeed] = useState([]); const [mine, setMine] = useState([]); const [msg, setMsg] = useState("");
  const [f, setF] = useState({ kind: state?.prefill?.kind || "url", content: state?.prefill?.content || "", category: "phishing_url", description: "" });
  const load = () => { api("/reports").then(setFeed).catch((e) => setMsg(e.message)); if (user) api("/reports/mine").then(setMine).catch(() => {}); };
  useEffect(load, [user]);
  const submit = async (e) => { e.preventDefault(); setMsg("");
    try { await api("/reports", { method: "POST", body: f }); setMsg("Thanks! Your report is pending moderator review."); setF({ ...f, content: "", description: "" }); load(); } catch (x) { setMsg(x.message); } };
  const vote = async (id) => { try { await api(`/reports/${id}/upvote`, { method: "POST" }); load(); } catch (x) { setMsg(x.message); } };
  return (
    <div className="grid md:grid-cols-2 gap-5">
      <div className="space-y-3"><h2 className="text-xl font-bold">Community threat feed</h2>
        {feed.length === 0 && <p className="text-sm text-slate-500">No verified alerts yet.</p>}
        {feed.map((r) => (<div key={r.id} className="card !p-4"><div className="flex justify-between gap-2"><span className="text-xs uppercase bg-slate-100 rounded px-2 py-0.5">{r.kind}</span>
          <button className="btn-ghost" onClick={() => vote(r.id)} disabled={!user} title={user ? "Upvote" : "Sign in to upvote"}><ThumbsUp size={14} />{r.upvotes}</button></div>
          <p className="font-mono text-sm break-all mt-2">{r.content}</p><p className="text-xs text-slate-500 mt-1">{r.category.replaceAll("_", " ")}</p>
          {r.description && <p className="text-sm text-slate-600 mt-1">{r.description}</p>}</div>))}</div>
      <div className="space-y-3"><h2 className="text-xl font-bold">Report a scam</h2>
        {!user ? <p className="card text-sm"><Link className="text-indigo-600 underline" to="/login">Sign in</Link> to submit reports and upvote alerts.</p> : (
          <form onSubmit={submit} className="card space-y-2">
            <select className="input" value={f.kind} onChange={(e) => setF({ ...f, kind: e.target.value })}><option value="url">URL</option><option value="upi">UPI ID / QR</option><option value="sms">SMS / message text</option></select>
            <textarea className="input h-20" required maxLength={500} placeholder="The link, UPI ID or message" value={f.content} onChange={(e) => setF({ ...f, content: e.target.value })} />
            <select className="input" value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}>{CATS.map((c) => <option key={c} value={c}>{c.replaceAll("_", " ")}</option>)}</select>
            <textarea className="input h-16" maxLength={1000} placeholder="What happened? (optional)" value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} />
            <button className="btn"><Send size={14} />Submit report</button></form>)}
        {msg && <p className="text-sm text-indigo-700" role="status">{msg}</p>}
        {mine.length > 0 && <div className="card !p-4"><h3 className="font-semibold text-sm mb-2">Your reports</h3>{mine.map((r) => <div key={r.id} className="text-xs flex justify-between border-t py-1"><span className="truncate max-w-[70%] font-mono">{r.content}</span><span>{r.status}</span></div>)}</div>}
      </div>
    </div>
  );
}
