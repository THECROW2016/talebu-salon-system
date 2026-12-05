import { Routes, Route, NavLink, Navigate, Outlet } from "react-router-dom";
import { LayoutDashboard, Users, CalendarDays, ShoppingCart, UserRound, Scissors, Package, Truck, Receipt, BarChart3, UserCog, Shield, ScrollText, Settings, LogOut } from "lucide-react";
import { useAuth } from "./auth";
import Logo from "./Logo";
import Login from "./pages/Login"; import Dashboard from "./pages/Dashboard"; import Clients from "./pages/Clients"; import ClientProfile from "./pages/ClientProfile";
import Appointments from "./pages/Appointments"; import POS from "./pages/POS"; import Staff from "./pages/Staff"; import Services from "./pages/Services";
import Inventory from "./pages/Inventory"; import Suppliers from "./pages/Suppliers"; import Expenses from "./pages/Expenses"; import Reports from "./pages/Reports";
import UsersPage from "./pages/UsersPage"; import Roles from "./pages/Roles"; import Audit from "./pages/Audit"; import SettingsPage from "./pages/SettingsPage";
import PublicBooking from "./pages/PublicBooking";

const NAV = [["/", "Dashboard", "reports.read", LayoutDashboard, Dashboard], ["/clients", "Clients", "clients.read", Users, Clients],
  ["/appointments", "Appointments", "appointments.read", CalendarDays, Appointments], ["/pos", "Point of sale", "pos.sell", ShoppingCart, POS],
  ["/staff", "Staff", "staff.read", UserRound, Staff], ["/services", "Services", "services.read", Scissors, Services],
  ["/inventory", "Inventory", "inventory.read", Package, Inventory], ["/suppliers", "Suppliers", "inventory.read", Truck, Suppliers],
  ["/expenses", "Expenses", "expenses.read", Receipt, Expenses], ["/reports", "Reports", "reports.read", BarChart3, Reports],
  ["/users", "Users", "users.manage", UserCog, UsersPage], ["/roles", "Roles", "users.manage", Shield, Roles],
  ["/audit", "Audit logs", "audit.read", ScrollText, Audit], ["/settings", "Settings", "settings.write", Settings, SettingsPage]];

function Layout() {
  const { user, ready, can, logout } = useAuth();
  if (!ready) return <p className="p-6">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  return <div className="md:flex min-h-screen">
    <nav aria-label="Main" className="no-print bg-navy text-neutral-100 md:w-56 md:min-h-screen p-3 flex md:flex-col gap-1 overflow-x-auto md:overflow-visible">
      <div className="bg-white rounded-xl p-2 mb-3 hidden md:block"><Logo /></div>
      {NAV.filter(n => can(n[2])).map(([to, label, , Icon]) => <NavLink key={to} to={to} end={to === "/"} className={({ isActive }) => `flex items-center gap-2 px-3 py-2 rounded-lg text-sm whitespace-nowrap ${isActive ? "bg-white/15" : "hover:bg-white/10"}`}><Icon size={16} />{label}</NavLink>)}
      <button onClick={logout} className="flex items-center gap-2 px-3 py-2 rounded-lg text-sm md:mt-auto hover:bg-white/10"><LogOut size={16} />Sign out ({user.name})</button></nav>
    <main className="flex-1 p-4 md:p-6 max-w-6xl"><Outlet /></main></div>;
}
function Home() { const { can } = useAuth(); const first = NAV.find(n => can(n[2])); return <Navigate to={first ? first[0] : "/login"} replace />; }
export default function App() {
  const { can } = useAuth();
  return <Routes><Route path="/login" element={<Login />} /><Route path="/book" element={<PublicBooking />} />
    <Route element={<Layout />}>
      {NAV.map(([to, , perm, , C]) => <Route key={to} path={to} element={can(perm) ? <C /> : <Home />} />)}
      <Route path="/clients/:id" element={<ClientProfile />} /></Route>
    <Route path="*" element={<Home />} /></Routes>;
}
