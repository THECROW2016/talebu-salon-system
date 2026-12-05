import { createContext, useContext, useEffect, useState } from "react";
import { api } from "./api";
const Ctx = createContext();
export const useAuth = () => useContext(Ctx);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null), [ready, setReady] = useState(false);
  useEffect(() => { localStorage.getItem("token") ? api.get("/auth/me").then(r => setUser(r.data)).catch(() => {}).finally(() => setReady(true)) : setReady(true); }, []);
  const login = async (email, password) => { const r = await api.post("/auth/login", { email, password }); localStorage.setItem("token", r.data.access_token); setUser((await api.get("/auth/me")).data); };
  const logout = () => { localStorage.removeItem("token"); setUser(null); };
  const can = p => !!user && (user.permissions.includes("*") || user.permissions.includes(p));
  return <Ctx.Provider value={{ user, ready, login, logout, can }}>{children}</Ctx.Provider>;
}
