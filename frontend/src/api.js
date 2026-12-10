import axios from "axios";
export const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || "/api" });
api.interceptors.request.use(c => { const t = localStorage.getItem("token"); if (t) c.headers.Authorization = `Bearer ${t}`; return c; });
api.interceptors.response.use(r => r, e => {
  if (e.response?.status === 401 && !e.config.url.includes("/auth/login")) { localStorage.removeItem("token"); location.href = "/login"; }
  return Promise.reject(e);
});
export const err = e => { const d = e.response?.data?.detail; return Array.isArray(d) ? d.map(x => x.msg).join("; ") : d || e.message; };
export const kes = n => { const v = Number(n || 0); return (v < 0 ? "-" : "") + "KES " + Math.abs(v).toLocaleString("en-KE", { maximumFractionDigits: 2 }); };
export const dt = s => s ? new Date(s).toLocaleString("en-KE", { timeZone: "Africa/Nairobi", dateStyle: "medium", timeStyle: "short" }) : "";
