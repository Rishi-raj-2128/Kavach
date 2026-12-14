import { createContext, useContext, useEffect, useState } from "react";
import { api, getToken } from "./api";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    if (!getToken()) return setReady(true);
    api("/auth/me").then(setUser).catch(() => localStorage.removeItem("ss_token")).finally(() => setReady(true));
  }, []);
  const authenticate = async (mode, username, password) => {
    const r = await api(`/auth/${mode}`, { method: "POST", body: { username, password } });
    localStorage.setItem("ss_token", r.token);
    setUser(r.user);
  };
  const logout = () => { localStorage.removeItem("ss_token"); setUser(null); };
  return <Ctx.Provider value={{ user, ready, authenticate, logout }}>{children}</Ctx.Provider>;
}
