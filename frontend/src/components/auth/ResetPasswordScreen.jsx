import React, { useState } from 'react';
import { confirmPasswordReset } from '../../services/api';

const inputCls = 'w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2.5 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-teal-500';

export default function ResetPasswordScreen() {
  const token = new URLSearchParams(window.location.search).get('token') || '';
  const [pw, setPw] = useState('');
  const [again, setAgain] = useState('');
  const [msg, setMsg] = useState(null);
  const [done, setDone] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    if (pw !== again) return setMsg('The passwords do not match.');
    const r = await confirmPasswordReset(token, pw);
    if (r.success) setDone(true); else setMsg(r.error);
  };

  return (
    <div className="min-h-screen bg-slate-900 flex items-center justify-center p-6">
      <form onSubmit={submit} className="w-full max-w-sm bg-slate-800 border border-slate-700 rounded-2xl p-6 space-y-3">
        <h1 className="text-lg font-bold text-white">Choose a new password</h1>
        {done ? (<><p className="text-xs text-teal-300">Password changed.</p><a className="text-xs underline text-teal-300" href="/">Go to sign in</a></>) : (<>
          <label className="block text-xs font-semibold text-slate-300">New password<input type="password" autoComplete="new-password" required value={pw} onChange={(e) => setPw(e.target.value)} className={inputCls} /></label>
          <label className="block text-xs font-semibold text-slate-300">Repeat password<input type="password" autoComplete="new-password" required value={again} onChange={(e) => setAgain(e.target.value)} className={inputCls} /></label>
          {msg && <div role="alert" className="text-xs text-rose-300">{msg}</div>}
          <button disabled={!token} className="w-full py-2.5 rounded-xl bg-teal-500 hover:bg-teal-600 disabled:opacity-50 text-white text-xs font-bold">Change password</button></>)}
      </form>
    </div>
  );
}
