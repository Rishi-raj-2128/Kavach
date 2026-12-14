import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";

export default function AuthPage() {
  const { authenticate } = useAuth(); const nav = useNavigate();
  const [mode, setMode] = useState("login"); const [u, setU] = useState(""); const [p, setP] = useState(""); const [err, setErr] = useState("");
  const submit = async (e) => { e.preventDefault(); setErr(""); try { await authenticate(mode, u, p); nav("/"); } catch (x) { setErr(x.message); } };
  return (
    <form onSubmit={submit} className="card max-w-sm mx-auto space-y-3">
      <h2 className="text-xl font-bold">{mode === "login" ? "Sign in" : "Create account"}</h2>
      <input className="input" placeholder="Username (3-32 letters/numbers/_)" value={u} onChange={(e) => setU(e.target.value)} autoComplete="username" />
      <input className="input" type="password" placeholder="Password (min 8 chars)" value={p} onChange={(e) => setP(e.target.value)} autoComplete={mode === "login" ? "current-password" : "new-password"} />
      {err && <p role="alert" className="text-sm text-red-600">{err}</p>}
      <button className="btn w-full justify-center">{mode === "login" ? "Sign in" : "Register"}</button>
      <button type="button" className="text-sm text-indigo-600 underline" onClick={() => setMode(mode === "login" ? "register" : "login")}>
        {mode === "login" ? "No account? Register" : "Have an account? Sign in"}</button>
    </form>
  );
}
