import React, { useState } from 'react';
import { registerPatient } from '../../services/api';

const inputCls = 'w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:ring-2 focus:ring-teal-500';

export default function PatientRegisterForm({ onDone }) {
  const [f, setF] = useState({ username: '', password: '', full_name: '', phone_number: '', gender: 'M', age: '', email: '' });
  const [error, setError] = useState(null);
  const [busy, setBusy] = useState(false);
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    setBusy(true); setError(null);
    const r = await registerPatient({ ...f, age: f.age || 0 });
    setBusy(false);
    if (r.success) onDone(f.username); else setError(r.error);
  };

  return (
    <form onSubmit={submit} className="space-y-2 pt-3" aria-label="Patient registration">
      {[['full_name', 'Full name', 'text'], ['phone_number', 'Mobile number', 'text'], ['email', 'Email (optional)', 'email'], ['username', 'Choose a username', 'text'], ['password', 'Password (8+ characters)', 'password']].map(([k, label, type]) => (
        <label key={k} className="block text-[11px] font-semibold text-slate-300">{label}
          <input type={type} required={k !== 'email'} value={f[k]} onChange={set(k)} className={inputCls} /></label>))}
      <div className="grid grid-cols-2 gap-2">
        <label className="block text-[11px] font-semibold text-slate-300">Gender<select value={f.gender} onChange={set('gender')} className={inputCls}><option value="M">Male</option><option value="F">Female</option><option value="O">Other</option></select></label>
        <label className="block text-[11px] font-semibold text-slate-300">Age<input type="number" min="0" max="120" required value={f.age} onChange={set('age')} className={inputCls} /></label>
      </div>
      {error && <div role="alert" className="text-[11px] text-rose-300">{error}</div>}
      <button disabled={busy} className="w-full py-2 rounded-xl bg-teal-500 hover:bg-teal-600 disabled:opacity-50 text-white text-xs font-bold">{busy ? 'Creating account...' : 'Create patient account'}</button>
    </form>
  );
}
