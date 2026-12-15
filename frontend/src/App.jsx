import { useState, useEffect } from "react";
import { Routes, Route, NavLink, Navigate, Outlet, useLocation } from "react-router-dom";
import { LayoutDashboard, Users, CalendarDays, ShoppingCart, UserRound, Scissors, Package, Truck, Receipt, BarChart3, UserCog, Shield, ScrollText, Settings, LogOut, Menu, X, KeyRound } from "lucide-react";
import { useAuth } from "./auth";
import Logo from "./Logo";
import Login from "./pages/Login"; import Dashboard from "./pages/Dashboard"; import Clients from "./pages/Clients"; import ClientProfile from "./pages/ClientProfile";
import Appointments from "./pages/Appointments"; import POS from "./pages/POS"; import Staff from "./pages/Staff"; import Services from "./pages/Services";
import Inventory from "./pages/Inventory"; import Suppliers from "./pages/Suppliers"; import Expenses from "./pages/Expenses"; import Reports from "./pages/Reports";
import Account from "./pages/Account"; import UsersPage from "./pages/UsersPage"; import Roles from "./pages/Roles"; import Audit from "./pages/Audit"; import SettingsPage from "./pages/SettingsPage";
import PublicBooking from "./pages/PublicBooking";

const NAV = [["/", "Dashboard", "reports.read", LayoutDashboard, Dashboard], ["/clients", "Clients", "clients.read", Users, Clients],
  ["/appointments", "Appointments", "appointments.read", CalendarDays, Appointments], ["/pos", "Point of sale", "pos.sell", ShoppingCart, POS],
  ["/staff", "Staff", "staff.read", UserRound, Staff], ["/services", "Services", "services.read", Scissors, Services],
  ["/inventory", "Inventory", "inventory.read", Package, Inventory], ["/suppliers", "Suppliers", "inventory.read", Truck, Suppliers],
  ["/expenses", "Expenses", "expenses.read", Receipt, Expenses], ["/reports", "Reports", "reports.read", BarChart3, Reports],
  ["/users", "Users", "users.manage", UserCog, UsersPage], ["/roles", "Roles", "users.manage", Shield, Roles],
  ["/audit", "Audit logs", "audit.read", ScrollText, Audit], ["/settings", "Settings", "settings.write", Settings, SettingsPage],
  ["/account", "My account", null, KeyRound, Account]];  // null = every signed-in user

function Layout() {
  const { user, ready, can, logout } = useAuth(), [open, setOpen] = useState(false), loc = useLocation();
  useEffect(() => setOpen(false), [loc.pathname]);
  useEffect(() => { const k = e => e.key === "Escape" && setOpen(false); addEventListener("keydown", k); return () => removeEventListener("keydown", k); }, []);
  if (!ready) return <p className="p-6">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <div className="md:flex min-h-screen">
    <header className="no-print md:hidden sticky top-0 z-30 flex items-center gap-3 bg-navy text-white px-3 pb-2 pt-[calc(0.5rem+env(safe-area-inset-top))]">
      <button aria-label="Open menu" aria-expanded={open} onClick={() => setOpen(true)} className="p-2 rounded-lg active:bg-white/10"><Menu size={22} /></button><span className="font-semibold">Talehu Beauty Parlour</span></header>
    {open && <div className="no-print fixed inset-0 z-40 bg-black/50 md:hidden" onClick={() => setOpen(false)} />}
    <nav aria-label="Main" className={`no-print bg-navy text-neutral-100 w-64 md:w-56 p-3 pt-[calc(0.75rem+env(safe-area-inset-top))] flex flex-col gap-1 overflow-y-auto fixed md:sticky top-0 bottom-0 md:h-screen md:shrink-0 z-50 transition-transform duration-200 ${open ? "translate-x-0" : "-translate-x-full md:translate-x-0"}`}>
      <div className="flex justify-end md:hidden"><button aria-label="Close menu" onClick={() => setOpen(false)} className="p-2 rounded-lg active:bg-white/10"><X size={20} /></button></div>
      <div className="bg-white rounded-xl p-2 mb-3"><Logo /></div>
      {NAV.filter(n => (!n[2] || can(n[2]))).map(([to, label, , Icon]) => <NavLink key={to} to={to} end={to === "/"} onClick={() => setOpen(false)} className={({ isActive }) => `flex items-center gap-2 px-3 py-2.5 rounded-lg text-sm whitespace-nowrap ${isActive ? "bg-white/15" : "hover:bg-white/10"}`}><Icon size={16} />{label}</NavLink>)}
      <button onClick={logout} className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm mt-auto hover:bg-white/10"><LogOut size={16} />Sign out ({user.name})</button></nav>
    <main className="flex-1 min-w-0 w-full p-4 md:p-6 pb-[calc(1.5rem+env(safe-area-inset-bottom))] max-w-6xl"><Outlet /></main></div>;
}
function Home() { const { can } = useAuth(); const first = NAV.find(n => (!n[2] || can(n[2]))); return <Navigate to={first ? first[0] : "/login"} replace />; }
export default function App() {
  const { can } = useAuth();
  return <Routes><Route path="/login" element={<Login />} /><Route path="/book" element={<PublicBooking />} />
    <Route element={<Layout />}>
      {NAV.map(([to, , perm, , C]) => <Route key={to} path={to} element={(!perm || can(perm)) ? <C /> : <Home />} />)}
      <Route path="/clients/:id" element={<ClientProfile />} /></Route>
    <Route path="*" element={<Home />} /></Routes>;
}
