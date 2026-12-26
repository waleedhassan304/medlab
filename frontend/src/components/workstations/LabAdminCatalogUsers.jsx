import React, { useState, useEffect, useCallback } from 'react';
import { getUsers, createUser, updateUser, deactivateUser, setUserPassword, getProfiles, createProfile, updateProfile, updateProfileDiscountPolicy, getDepartments, getAnalytes, createAnalyte } from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-sky-500';
const btnCls = 'px-3 py-1.5 bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const ghostCls = 'px-2 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const box = 'bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3';
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
// Super Administrator is deliberately missing: only a Super Administrator can create one.
const ROLES = [['LAB_ADMIN', 'Lab Administrator / Manager'], ['PATHOLOGIST', 'Consultant Pathologist'], ['TECHNOLOGIST', 'Medical Technologist'], ['TECHNICIAN', 'Lab Technician'],
  ['RECEPTIONIST', 'Receptionist / Front Desk'], ['PHLEBOTOMIST', 'Phlebotomist'], ['FINANCE', 'Finance'], ['REFERRING_DOCTOR', 'Referring Doctor']];

export function LabUsers({ say }) {
  const [rows, setRows] = useState([]);
  const empty = { username: '', first_name: '', last_name: '', email: '', role: 'TECHNICIAN', employee_id: '', phone_number: '', password: '' };
  const [f, setF] = useState(empty);
  const load = useCallback(() => getUsers().then(setRows), []);
  useEffect(() => { load(); }, [load]);
  const add = async (e) => {
    e.preventDefault();
    const r = await createUser({ ...f, employee_id: f.employee_id || null });
    r.success ? (say(true, `User ${f.username} created in your branch.`), setF(empty), load()) : say(false, r.error);
  };
  const toggle = async (u) => { const r = u.is_active ? await deactivateUser(u.id) : await updateUser(u.id, { is_active: true }); r.success ? (say(true, u.is_active ? 'User deactivated.' : 'User reactivated.'), load()) : say(false, r.error); };
  const reset = async (u) => { const p = window.prompt(`New password for ${u.username} (min 8 characters):`); if (!p) return; const r = await setUserPassword(u.id, p); r.success ? say(true, 'Password changed. The user must sign in again.') : say(false, r.error); };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  return (
    <div className={box}><h3 className="font-bold text-base">Staff in your branch</h3>
      <form onSubmit={add} className="grid grid-cols-1 md:grid-cols-4 gap-2 items-end bg-slate-50 border rounded-xl p-3">
        <Field label="Username"><input required className={inputCls} value={f.username} onChange={set('username')} /></Field>
        <Field label="First name"><input className={inputCls} value={f.first_name} onChange={set('first_name')} /></Field>
        <Field label="Last name"><input className={inputCls} value={f.last_name} onChange={set('last_name')} /></Field>
        <Field label="Email"><input type="email" className={inputCls} value={f.email} onChange={set('email')} /></Field>
        <Field label="Role"><select className={inputCls} value={f.role} onChange={set('role')}>{ROLES.map(([c, n]) => <option key={c} value={c}>{n}</option>)}</select></Field>
        <Field label="Employee ID"><input className={inputCls} value={f.employee_id} onChange={set('employee_id')} /></Field>
        <Field label="Phone"><input className={inputCls} value={f.phone_number} onChange={set('phone_number')} /></Field>
        <Field label="Initial password (min 8)"><input required minLength={8} type="password" className={inputCls} value={f.password} onChange={set('password')} /></Field>
        <button className={btnCls}>Create user</button>
      </form>
      <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b font-semibold"><tr><th className="py-2 px-3">Username</th><th className="py-2 px-3">Name</th><th className="py-2 px-3">Role</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Actions</th></tr></thead>
        <tbody className="divide-y">{rows.map((u) => (<tr key={u.id}><td className="py-2 px-3 font-mono font-bold">{u.username}</td><td className="py-2 px-3">{u.first_name} {u.last_name}</td><td className="py-2 px-3">{(ROLES.find(([c]) => c === u.role) || [])[1] || u.role}</td><td className="py-2 px-3"><span className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${u.is_active ? 'bg-emerald-500/10 text-emerald-700' : 'bg-slate-400/15 text-slate-500'}`}>{u.is_active ? 'Active' : 'Inactive'}</span></td>
          <td className="py-2 px-3 flex gap-2">{u.role !== 'SUPER_ADMIN' && (<><button className={ghostCls} onClick={() => reset(u)}>Reset password</button><button className={ghostCls} onClick={() => toggle(u)}>{u.is_active ? 'Deactivate' : 'Reactivate'}</button></>)}</td></tr>))}</tbody></table>
      <p className="text-xs text-slate-500">New users always belong to your branch. Only a Super Administrator can create another Super Administrator.</p></div>
  );
}

export function LabCatalog({ say }) {
  const [profiles, setProfiles] = useState([]);
  const [depts, setDepts] = useState([]);
  const [analytes, setAnalytes] = useState([]);
  const empty = { code: '', name: '', department: '', standard_price: '', cost_price: '', max_discount_percentage: '', specimen_type: 'EDTA Whole Blood' };
  const [f, setF] = useState(empty);
  const [edit, setEdit] = useState({});
  const [a, setA] = useState({ code: '', name: '', unit: '', department: '', profile: '' });
  const load = useCallback(() => { getProfiles().then(setProfiles); getAnalytes().then(setAnalytes); }, []);
  useEffect(() => { load(); getDepartments().then(setDepts); }, [load]);
  const add = async (e) => {
    e.preventDefault();
    const r = await createProfile(f);
    r.success ? (say(true, `Test ${f.name} added. Front desk can discount it by at most ${f.max_discount_percentage}%.`), setF(empty), load()) : say(false, r.error);
  };
  const save = async (p) => {
    const v = edit[p.id] || {};
    if (v.price !== undefined && v.price !== '') { const r = await updateProfile(p.id, { standard_price: v.price }); if (!r.success) { say(false, r.error); return; } }
    if (v.cost !== undefined && v.cost !== '') { const r = await updateProfile(p.id, { cost_price: v.cost }); if (!r.success) { say(false, r.error); return; } }
    if (v.max !== undefined && v.max !== '') { const r = await updateProfileDiscountPolicy(p.id, v.max); if (!r.success) { say(false, r.error); return; } }
    say(true, `${p.name} updated.`); setEdit({ ...edit, [p.id]: {} }); load();
  };
  const addAnalyte = async (e) => { e.preventDefault(); const r = await createAnalyte({ ...a, profile: a.profile || null }); r.success ? (say(true, `Parameter ${a.name} added.`), setA({ code: '', name: '', unit: '', department: '', profile: '' }), load()) : say(false, r.error); };
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const seta = (k) => (e) => setA({ ...a, [k]: e.target.value });
  const ed = (id, k, v) => setEdit({ ...edit, [id]: { ...(edit[id] || {}), [k]: v } });
  return (
    <div className="space-y-4">
      <div className={box}><h3 className="font-bold text-base">Add a test</h3>
        <form onSubmit={add} className="grid grid-cols-1 md:grid-cols-4 gap-2 items-end bg-slate-50 border rounded-xl p-3">
          <Field label="Code"><input required className={inputCls} value={f.code} onChange={set('code')} /></Field>
          <Field label="Test name"><input required className={inputCls} value={f.name} onChange={set('name')} /></Field>
          <Field label="Department"><select required className={inputCls} value={f.department} onChange={set('department')}><option value="">Select</option>{depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></Field>
          <Field label="Tube"><input className={inputCls} value={f.specimen_type} onChange={set('specimen_type')} /></Field>
          <Field label="Price (PKR)"><input required type="number" min="0" step="0.01" className={inputCls} value={f.standard_price} onChange={set('standard_price')} /></Field>
          <Field label="Cost to us (PKR)"><input required type="number" min="0" step="0.01" className={inputCls} value={f.cost_price} onChange={set('cost_price')} /></Field>
          <Field label="Maximum discount (%), required"><input required type="number" min="0" max="100" step="0.01" className={inputCls} value={f.max_discount_percentage} onChange={set('max_discount_percentage')} /></Field>
          <button className={btnCls}>Add test</button>
        </form>
        <p className="text-xs text-slate-500">The maximum discount is shown to the front desk next to the test. The server rejects any order above it, so it cannot be bypassed. Use 0 for no discount.</p></div>
      <div className={box}><h3 className="font-bold text-base">Tests, prices and discount limits</h3>
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b font-semibold"><tr><th className="py-2 px-3">Test</th><th className="py-2 px-3">Price</th><th className="py-2 px-3">Cost</th><th className="py-2 px-3">Profit per test</th><th className="py-2 px-3">Max discount %</th><th className="py-2 px-3">Change</th></tr></thead>
          <tbody className="divide-y">{profiles.map((p) => { const v = edit[p.id] || {}; return (<tr key={p.id}><td className="py-2 px-3 font-bold">{p.name} <span className="font-mono text-slate-400">{p.code}</span></td><td className="py-2 px-3">{money(p.standard_price)}</td><td className="py-2 px-3">{Number(p.cost_price) > 0 ? money(p.cost_price) : <b className="text-amber-700">not set</b>}</td><td className="py-2 px-3">{Number(p.cost_price) > 0 ? money(p.standard_price - p.cost_price) : '-'}</td><td className="py-2 px-3">{p.max_discount_percentage}%</td>
            <td className="py-2 px-3 flex gap-2 items-center"><input aria-label={`New price for ${p.name}`} type="number" min="0" placeholder="price" className={inputCls + ' w-24'} value={v.price ?? ''} onChange={(e) => ed(p.id, 'price', e.target.value)} /><input aria-label={`New cost for ${p.name}`} type="number" min="0" placeholder="cost" className={inputCls + ' w-24'} value={v.cost ?? ''} onChange={(e) => ed(p.id, 'cost', e.target.value)} /><input aria-label={`New max discount for ${p.name}`} type="number" min="0" max="100" placeholder="max %" className={inputCls + ' w-20'} value={v.max ?? ''} onChange={(e) => ed(p.id, 'max', e.target.value)} /><button className={btnCls} disabled={!v.price && !v.max && !v.cost} onClick={() => save(p)}>Save</button></td></tr>); })}</tbody></table></div>
      <div className={box}><h3 className="font-bold text-base">Add a result parameter to a test</h3>
        <form onSubmit={addAnalyte} className="grid grid-cols-1 md:grid-cols-6 gap-2 items-end">
          <Field label="Code"><input required className={inputCls} value={a.code} onChange={seta('code')} /></Field>
          <Field label="Name"><input required className={inputCls} value={a.name} onChange={seta('name')} /></Field>
          <Field label="Unit"><input className={inputCls} value={a.unit} onChange={seta('unit')} /></Field>
          <Field label="Department"><select required className={inputCls} value={a.department} onChange={seta('department')}><option value="">Select</option>{depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></Field>
          <Field label="Test"><select className={inputCls} value={a.profile} onChange={seta('profile')}><option value="">None</option>{profiles.map((p) => <option key={p.id} value={p.id}>{p.code}</option>)}</select></Field>
          <button className={btnCls}>Add parameter</button>
        </form>
        <p className="text-xs text-slate-500">{analytes.length} parameters exist. Reference ranges are still set by a Super Administrator.</p></div>
    </div>
  );
}
