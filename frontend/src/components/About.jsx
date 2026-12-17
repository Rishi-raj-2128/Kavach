import { Link } from "react-router-dom";
import { Link2, MessageSquareWarning, QrCode, Eye, Gauge, Users, ArrowRight } from "lucide-react";

const GAPS = [
  ["Tools only check URLs", "One scanner for links, SMS/WhatsApp text, UPI strings and QR codes", Link2],
  ["Blacklists miss brand-new scams", "Look-alike detection, domain age, redirect inspection and a lightweight ML model", Gauge],
  ["Cryptic scores for analysts", "A plain verdict, highlighted words and a reason for every flag", Eye],
  ["Nothing for local scams", "Fake KYC, courier/customs fees, electricity threats, OTP/refund traps and UPI collect requests", MessageSquareWarning],
  ["No feedback loop", "Community reports are moderated, then feed a verified blacklist", Users],
];
const STEPS = [["Paste or scan", "Drop in a link, message or UPI string, or upload a QR image. QR codes are decoded in your browser."],
  ["We inspect, never open", "Lexical features, brand look-alikes, domain age and safe redirect checks combine with scam-pattern rules and a small ML model."],
  ["You get a clear answer", "Safe, Suspicious or High Risk, with the suspicious parts highlighted and explained."]];

export default function About() {
  return (
    <div className="space-y-6">
      <section className="text-center fade-in"><h1 className="text-3xl font-extrabold">How ScamShield works</h1>
        <p className="text-slate-600 mt-2 max-w-xl mx-auto">A pre-click safety check for the scams people actually receive in India and worldwide.</p>
        <Link to="/" className="btn mt-4">Try the live demo <ArrowRight size={16} /></Link></section>
      <div className="grid sm:grid-cols-3 gap-3">{STEPS.map(([h, p], i) => <div key={h} className="card !p-4"><div className="w-7 h-7 grid place-items-center rounded-full bg-indigo-600 text-white text-sm font-bold mb-2">{i + 1}</div><b>{h}</b><p className="text-sm text-slate-600 mt-1">{p}</p></div>)}</div>
      <div className="card"><h2 className="text-lg font-bold mb-3">The problem, and our answer</h2>
        <ul className="divide-y divide-slate-200">{GAPS.map(([g, a, I]) => <li key={g} className="py-3 flex gap-3"><I size={20} className="text-indigo-500 shrink-0 mt-0.5" /><div><p className="text-sm text-slate-500 line-through">{g}</p><p className="text-sm font-medium">{a}</p></div></li>)}</ul></div>
      <div className="card text-sm text-slate-600 space-y-2"><h2 className="text-lg font-bold text-slate-800">Built with</h2>
        <p>React · Vite · Tailwind · Recharts · jsQR — FastAPI · scikit-learn · SQLAlchemy · JWT.</p>
        <h2 className="text-lg font-bold text-slate-800 pt-2">Honest limits</h2>
        <p>ScamShield gives a risk estimate, not a guarantee. Its ML models are trained on synthetic pattern data, so treat results as a helpful second opinion and always confirm through your bank's official app or website.</p></div>
    </div>
  );
}
