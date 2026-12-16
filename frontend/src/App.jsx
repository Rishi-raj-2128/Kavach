import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { ShieldCheck, History as HistoryIcon, Users, BarChart3, Lock, LogOut, LogIn } from "lucide-react";
import { useAuth } from "./auth.jsx";
import Scanner from "./components/Scanner.jsx";
import History from "./components/History.jsx";
import Community from "./components/Community.jsx";
import Admin from "./components/Admin.jsx";
import Analytics from "./components/Analytics.jsx";
import AuthPage from "./components/AuthPage.jsx";

const link = ({ isActive }) => `flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-sm transition ${isActive ? "bg-indigo-100 text-indigo-700 font-semibold" : "text-slate-600 hover:bg-slate-100"}`;

export default function App() {
  const { user, ready, logout } = useAuth();
  if (!ready) return null;
  return (
    <div className="min-h-screen">
      <header className="bg-white/80 backdrop-blur border-b border-slate-200 sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 py-3 flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 font-extrabold text-lg mr-4"><span className="grid place-items-center w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-600 to-violet-600 text-white"><ShieldCheck size={18} /></span><span className="bg-gradient-to-r from-indigo-700 to-violet-600 bg-clip-text text-transparent">ScamShield</span></div>
          <nav className="flex flex-wrap gap-1 flex-1">
            <NavLink to="/" end className={link}><ShieldCheck size={16} />Scan</NavLink>
            <NavLink to="/community" className={link}><Users size={16} />Community</NavLink>
            <NavLink to="/analytics" className={link}><BarChart3 size={16} />Analytics</NavLink>
            {user && <NavLink to="/history" className={link}><HistoryIcon size={16} />History</NavLink>}
            {user?.role === "admin" && <NavLink to="/admin" className={link}><Lock size={16} />Admin</NavLink>}
          </nav>
          {user ? (
            <div className="flex items-center gap-2 text-sm text-slate-600">{user.username} ({user.role})
              <button className="btn-ghost" onClick={logout}><LogOut size={14} />Logout</button></div>
          ) : (
            <NavLink to="/login" className="btn"><LogIn size={14} />Sign in</NavLink>
          )}
        </div>
      </header>
      <main className="max-w-5xl mx-auto px-4 py-6">
        <Routes>
          <Route path="/" element={<Scanner />} />
          <Route path="/community" element={<Community />} />
          <Route path="/analytics" element={<Analytics />} />
          <Route path="/login" element={<AuthPage />} />
          <Route path="/history" element={user ? <History /> : <Navigate to="/login" />} />
          <Route path="/admin" element={user?.role === "admin" ? <Admin /> : <Navigate to="/" />} />
          <Route path="*" element={<Navigate to="/" />} />
        </Routes>
      </main>
      <footer className="text-center text-xs text-slate-400 pb-6">ScamShield gives risk estimates, not guarantees. Report fraud: cybercrime.gov.in · 1930 (India)</footer>
    </div>
  );
}
