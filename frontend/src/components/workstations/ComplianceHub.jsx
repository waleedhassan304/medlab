import React, { useState, useEffect, useCallback } from 'react';
import { getEquipment, createEquipment, calibrateEquipment, getSops, createSop, acknowledgeSop, getCredentials, createCredential, getDepartments, getUsers } from '../../services/api';
const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-sky-500';
const btnCls = 'px-3 py-1.5 bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const box = 'bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3';
const today = () => new Date().toISOString().slice(0, 10);
const plus = (d) => new Date(Date.now() + d * 86400000).toISOString().slice(0, 10);

export const SopPanel = ({ canEdit, say }) => {
  const [rows, setRows] = useState([]);
  const [f, setF] = useState({ title: '', version: '1.0', body: '' });
  const load = useCallback(() => getSops().then(setRows), []);
  useEffect(() => { load(); }, [load]);
  const add = async (e) => { e.preventDefault(); const r = await createSop(f); r.success ? (say(true, 'SOP published.'), setF({ title: '', version: '1.0', body: '' }), load()) : say(false, r.error); };
  const ack = async (s) => { const r = await acknowledgeSop(s.id); r.success ? (say(true, `Acknowledged ${s.title}.`), load()) : say(false, r.error); };
  return (<div className={box}><h3 className="font-bold text-base">SOPs and read receipts</h3>
    {canEdit && <form onSubmit={add} className="grid grid-cols-1 md:grid-cols-4 gap-2 items-end"><Field label="Title"><input required className={inputCls} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} /></Field><Field label="Version"><input required className={inputCls} value={f.version} onChange={(e) => setF({ ...f, version: e.target.value })} /></Field><Field label="Text"><input required className={inputCls} value={f.body} onChange={(e) => setF({ ...f, body: e.target.value })} /></Field><button className={btnCls}>Publish</button></form>}
    <table className="w-full text-left text-xs"><tbody className="divide-y">{rows.length === 0 && <tr><td className="py-3 text-slate-400">No SOPs published.</td></tr>}{rows.map((s) => (<tr key={s.id}><td className="py-2 px-3 font-bold">{s.title} v{s.version}</td><td className="py-2 px-3">{s.body}</td><td className="py-2 px-3">{s.ack_count} read</td><td className="py-2 px-3">{s.acknowledged ? <span className="text-emerald-700 font-bold">Acknowledged</span> : <button className={btnCls} onClick={() => ack(s)}>I have read this</button>}</td></tr>))}</tbody></table></div>);
};

export default function ComplianceHub({ say, onChange }) {
  const [eq, setEq] = useState([]);
  const [depts, setDepts] = useState([]);
  const [creds, setCreds] = useState([]);
  const [staff, setStaff] = useState([]);
  const [e, setE] = useState({ name: '', serial_number: '', department: '' });
  const [c, setC] = useState({ user: '', title: '', number: '', expiry_date: plus(365) });
  const load = useCallback(() => { getEquipment().then(setEq); getCredentials().then(setCreds); }, []);
  useEffect(() => { load(); getDepartments().then(setDepts); getUsers().then(setStaff); }, [load]);
  const done = (r, ok) => { r.success ? (say(true, ok), load(), onChange && onChange()) : say(false, r.error); };
  const addEq = async (ev) => { ev.preventDefault(); done(await createEquipment(e), 'Instrument registered.'); setE({ name: '', serial_number: '', department: '' }); };
  const cal = async (row, passed) => done(await calibrateEquipment(row.id, { passed, next_due: plus(passed ? 30 : 1) }), passed ? 'Calibration recorded.' : 'Failed calibration recorded. Result entry is locked.');
  const addCred = async (ev) => { ev.preventDefault(); done(await createCredential(c), 'Credential saved.'); };
  return (<div className="space-y-4">
    <div className={box}><h3 className="font-bold text-base">Equipment and calibration</h3>
      <form onSubmit={addEq} className="grid grid-cols-1 md:grid-cols-4 gap-2 items-end"><Field label="Instrument"><input required className={inputCls} value={e.name} onChange={(x) => setE({ ...e, name: x.target.value })} /></Field><Field label="Serial number"><input required className={inputCls} value={e.serial_number} onChange={(x) => setE({ ...e, serial_number: x.target.value })} /></Field><Field label="Department"><select required className={inputCls} value={e.department} onChange={(x) => setE({ ...e, department: x.target.value })}><option value="">Select</option>{depts.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></Field><button className={btnCls}>Register</button></form>
      <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b font-semibold"><tr><th className="py-2 px-3">Instrument</th><th className="py-2 px-3">Department</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Next due</th><th className="py-2 px-3">Record calibration</th></tr></thead>
        <tbody className="divide-y">{eq.length === 0 && <tr><td colSpan="5" className="py-3 text-slate-400">No instruments registered. Result entry is not locked until one is.</td></tr>}{eq.map((r) => (<tr key={r.id}><td className="py-2 px-3 font-bold">{r.name} <span className="font-mono text-slate-400">{r.serial_number}</span></td><td className="py-2 px-3">{r.department_name}</td><td className={`py-2 px-3 font-bold ${r.status === 'Calibrated' ? 'text-emerald-700' : 'text-rose-700'}`}>{r.status}</td><td className="py-2 px-3">{r.last_calibration ? r.last_calibration.next_due : '-'}</td><td className="py-2 px-3 flex gap-2"><button className={btnCls} onClick={() => cal(r, true)}>Passed</button><button className="px-3 py-1.5 bg-rose-600 text-white rounded-lg text-xs font-semibold" onClick={() => cal(r, false)}>Failed</button></td></tr>))}</tbody></table></div>
    <SopPanel canEdit say={say} />
    <div className={box}><h3 className="font-bold text-base">Staff credentials</h3>
      <form onSubmit={addCred} className="grid grid-cols-1 md:grid-cols-5 gap-2 items-end"><Field label="Staff member"><select required className={inputCls} value={c.user} onChange={(x) => setC({ ...c, user: x.target.value })}><option value="">Select</option>{staff.map((u) => <option key={u.id} value={u.id}>{u.username}</option>)}</select></Field><Field label="Credential"><input required className={inputCls} value={c.title} onChange={(x) => setC({ ...c, title: x.target.value })} /></Field><Field label="Number"><input className={inputCls} value={c.number} onChange={(x) => setC({ ...c, number: x.target.value })} /></Field><Field label="Expires"><input type="date" required className={inputCls} value={c.expiry_date} onChange={(x) => setC({ ...c, expiry_date: x.target.value })} /></Field><button className={btnCls}>Add</button></form>
      <table className="w-full text-left text-xs"><tbody className="divide-y">{creds.map((r) => (<tr key={r.id}><td className="py-2 px-3 font-bold">{r.staff_name || r.user}</td><td className="py-2 px-3">{r.title} {r.number}</td><td className={`py-2 px-3 ${r.expiry_date < today() ? 'text-rose-700 font-bold' : ''}`}>{r.expiry_date}{r.expiry_date < today() ? ' (expired)' : ''}</td></tr>))}</tbody></table></div>
  </div>);
}
