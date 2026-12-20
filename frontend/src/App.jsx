import { useEffect, useState } from "react";
import { NavLink, Link, Navigate, Route, Routes } from "react-router-dom";
import { ShieldCheck, History as HistoryIcon, Users, LogIn, LogOut, Sun, Moon } from "lucide-react";
import { useAuth } from "./auth.jsx";
import { useT } from "./i18n.jsx";
import Scanner from "./components/Scanner.jsx";
import History from "./components/History.jsx";
import Community from "./components/Community.jsx";
import Admin from "./components/Admin.jsx";
import Analytics from "./components/Analytics.jsx";
import About from "./components/About.jsx";
import AuthPage from "./components/AuthPage.jsx";

const top = ({ isActive }) => `flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm transition ${isActive ? "bg-gradient-to-r from-indigo-500 to-fuchsia-500 text-white font-semibold shadow" : "text-slate-600 hover:bg-slate-100"}`;
const bottom = ({ isActive }) => `flex-1 flex flex-col items-center gap-0.5 py-2 text-[11px] ${isActive ? "text-fuchsia-600 font-semibold" : "text-slate-500"}`;

export default function App() {
  const { user, ready, logout } = useAuth(); const { t, lang, setLang } = useT();
  const [dark, setDark] = useState(() => localStorage.getItem("ss_theme") ? localStorage.getItem("ss_theme") === "dark" : window.matchMedia?.("(prefers-color-scheme: dark)").matches);
  useEffect(() => { document.documentElement.classList.toggle("dark", dark); localStorage.setItem("ss_theme", dark ? "dark" : "light"); }, [dark]);
  if (!ready) return null;
  const items = [["/", ShieldCheck, t("scan_n"), true], ["/community", Users, t("comm")], ...(user ? [["/history", HistoryIcon, t("hist")]] : [["/login", LogIn, t("signin")]])];
  return (
    <div className="min-h-screen flex flex-col">
      <header className="bg-white/80 backdrop-blur border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-7xl mx-auto w-full px-4 sm:px-8 py-2.5 flex items-center gap-3">
          <Link to="/" className="flex items-center gap-2 font-extrabold text-lg mr-2"><span className="grid place-items-center w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-600 to-violet-600 text-white"><ShieldCheck size={18} /></span>
            <span className="bg-gradient-to-r from-indigo-700 to-violet-600 bg-clip-text text-transparent">ScamShield</span></Link>
          <nav className="hidden md:flex gap-1 flex-1">{items.map(([to, I, l, end]) => <NavLink key={to} to={to} end={end} className={top}><I size={16} />{l}</NavLink>)}</nav>
          <div className="flex-1 md:hidden" />
          <button className="btn-ghost !px-2.5" onClick={() => setDark(!dark)} aria-label="Toggle dark mode">{dark ? <Sun size={15} /> : <Moon size={15} />}</button>
          <div className="flex rounded-lg border border-slate-300 overflow-hidden text-xs" role="group" aria-label="Language">
            {[["en", "EN"], ["hi", "हिन्दी"]].map(([k, l]) => <button key={k} onClick={() => setLang(k)} className={`px-2.5 py-1.5 ${lang === k ? "bg-indigo-600 text-white" : "bg-white text-slate-600"}`}>{l}</button>)}</div>
          {user && <button className="btn-ghost !px-2.5" onClick={logout} aria-label={t("out")}><LogOut size={15} /></button>}
        </div>
      </header>
      <main className="flex-1 w-full max-w-7xl mx-auto px-4 sm:px-8 py-6 pb-28 md:pb-10">
        <Routes>
          <Route path="/" element={<Scanner />} />
          <Route path="/community" element={<Community />} />
          <Route path="/about" element={<About />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/login" element={<AuthPage />} />
          <Route path="/history" element={user ? <History /> : <Navigate to="/login" />} />
          <Route path="/admin" element={user?.role === "admin" ? <Admin /> : <Navigate to="/" />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
        <footer className="text-center text-xs text-slate-400 mt-10 space-x-3">
          <span>Risk estimates, not guarantees · cybercrime.gov.in · 1930</span>
          <Link className="underline" to="/about">How it works</Link><Link className="underline" to="/analytics">{t("stats")}</Link>{user?.role === "admin" && <Link className="underline" to="/admin">{t("admin")}</Link>}
        </footer>
      </main>
      <nav className="md:hidden fixed bottom-0 inset-x-0 bg-white border-t border-slate-200 flex z-10 pb-[env(safe-area-inset-bottom)]">
        {items.map(([to, I, l, end]) => <NavLink key={to} to={to} end={end} className={bottom}><I size={22} />{l}</NavLink>)}</nav>
    </div>
  );
}
