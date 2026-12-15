import { useState } from "react";
import { api, err } from "../api";
import { useAuth } from "../auth";
import { Card, Btn, Input, Msg, Title } from "../ui";
export default function Account() {
  const { user } = useAuth(), [f, setF] = useState({ current: "", next: "", again: "" }), [m, setM] = useState();
  const go = async e => {
    e.preventDefault();
    if (f.next.length < 10) return setM({ text: "Use at least 10 characters. A few random words make a strong, memorable password." });
    if (f.next !== f.again) return setM({ text: "The two new passwords do not match." });
    try { await api.post("/auth/change-password", { current_password: f.current, new_password: f.next }); setF({ current: "", next: "", again: "" }); setM({ ok: 1, text: "Password changed. Use it the next time you sign in." }); }
    catch (x) { setM({ text: err(x) }); }
  };
  return <div className="max-w-md space-y-4"><Title>My account</Title>
    <Card><p className="text-sm text-neutral-500">Signed in as</p><p className="font-semibold">{user.name}</p><p className="text-sm">{user.email} · {user.role}</p></Card>
    <Card><h2 className="font-semibold mb-3">Change password</h2><form onSubmit={go} className="space-y-3">
      <label className="block text-sm">Current password<Input type="password" autoComplete="current-password" required value={f.current} onChange={e => setF({ ...f, current: e.target.value })} /></label>
      <label className="block text-sm">New password<Input type="password" autoComplete="new-password" required value={f.next} onChange={e => setF({ ...f, next: e.target.value })} /></label>
      <label className="block text-sm">Repeat new password<Input type="password" autoComplete="new-password" required value={f.again} onChange={e => setF({ ...f, again: e.target.value })} /></label>
      <Btn type="submit">Change password</Btn><Msg m={m} /></form></Card></div>;
}
