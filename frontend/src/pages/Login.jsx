import { useState } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import { useAuth } from "../auth";
import Logo from "../Logo";
import { err } from "../api";
import { Btn, Input, Msg } from "../ui";
export default function Login() {
  const { login, user } = useAuth(), nav = useNavigate(), [email, setE] = useState(""), [pw, setP] = useState(""), [m, setM] = useState();
  if (user) return <Navigate to="/" replace />;
  const go = async e => { e.preventDefault(); try { await login(email, pw); nav("/"); } catch (x) { setM({ text: err(x) }); } };
  return <div className="min-h-screen grid place-items-center p-4 pt-[calc(1rem+env(safe-area-inset-top))] pb-[calc(1rem+env(safe-area-inset-bottom))] bg-cover bg-center" style={{ backgroundImage: "url(/login-bg.jpg)" }}><form onSubmit={go} className="w-full max-w-sm bg-white/90 dark:bg-navy/90 backdrop-blur-md shadow-2xl rounded-2xl p-6 space-y-3 border border-white/60 dark:border-blue-950">
    <div className="bg-white rounded-xl p-2"><Logo className="mx-auto w-48" /></div>
    <h1 className="text-xl font-semibold">Salon team sign in</h1>
    <label className="block text-sm">Email<Input type="email" required value={email} onChange={e => setE(e.target.value)} autoComplete="username" /></label>
    <label className="block text-sm">Password<Input type="password" required value={pw} onChange={e => setP(e.target.value)} autoComplete="current-password" /></label>
    <Btn type="submit" className="w-full">Sign in</Btn><Msg m={m} />
    <p className="text-center text-sm text-neutral-500 pt-2">Looking for an appointment? <Link to="/book" className="font-medium text-brand underline underline-offset-4">Book online</Link></p>
  </form></div>;
}
