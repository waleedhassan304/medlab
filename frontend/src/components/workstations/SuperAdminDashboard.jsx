import { useSideNav } from '../SideNav';
﻿import React, { useState, useEffect, useCallback } from 'react';
import {
  Activity, ShieldCheck, DollarSign, FileText, Plus, CheckCircle2, AlertTriangle,
  Save, Users, Cpu, Building2, BarChart3, Download
} from 'lucide-react';
import {
  getDashboardStats, getBranches, getProfiles, updateProfileDiscountPolicy,
  getUsers, createUser, updateUser, deactivateUser, setUserPassword,
  createProfile, getDepartments, getCommissionRules, createCommissionRule, updateCommissionRule,
  createBranch, updateBranch, getAuditLog, exportAuditLog, getHl7Messages, sendHl7Test, getConsolidatedPnl
} from '../../services/api';

const ROLE_OPTIONS = [
  ['SUPER_ADMIN', 'Super Administrator'], ['LAB_ADMIN', 'Lab Administrator'], ['FINANCE', 'Corporate Finance'],
  ['RECEPTIONIST', 'Front Desk'], ['TECHNICIAN', 'Technician'], ['TECHNOLOGIST', 'Medical Technologist'],
  ['PATHOLOGIST', 'Pathologist'], ['PHLEBOTOMIST', 'Phlebotomist'], ['REFERRING_DOCTOR', 'Referring Doctor'], ['PATIENT', 'Patient']
];
const SAMPLE_HL7 = 'MSH|^~\\&|ANALYZER|LAB|MEDLAB|HUB|20260101120000||ORU^R01|MSG0001|P|2.5\rOBR|1||TEST-0001\rOBX|1|NM|WBC^White Blood Cells||7.2|10^3/uL|4.0-11.0|N';
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';

const Field = ({ label, children }) => (
  <label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>
);

export default function SuperAdminDashboard() {
  const [tab, setTab] = useState('kpis');
  const [notice, setNotice] = useState(null); // { ok, text }
  const [stats, setStats] = useState(null);
  const [branches, setBranches] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [departments, setDepartments] = useState([]);
  const [users, setUsers] = useState([]);
  const [doctors, setDoctors] = useState([]);
  const [rules, setRules] = useState([]);
  const [audit, setAudit] = useState([]);
  const [auditFilter, setAuditFilter] = useState({ actor: '', action: '', date_from: '', date_to: '' });
  const [hl7, setHl7] = useState([]);
  const [hl7Text, setHl7Text] = useState(SAMPLE_HL7);
  const [pnl, setPnl] = useState(null);
  const [pnlRange, setPnlRange] = useState({ from: '', to: '' });
  const [policy, setPolicy] = useState({});
  const [form, setForm] = useState(null); // { kind, values }

  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 6000); };
  const setVal = (k, v) => setForm((f) => ({ ...f, values: { ...f.values, [k]: v } }));
  const open = (kind, values = {}) => setForm({ kind, values });

  const loadBase = useCallback(async () => {
    const [s, b, p, d] = await Promise.all([getDashboardStats(), getBranches(), getProfiles(), getDepartments()]);
    if (s) setStats(s);
    setBranches(b || []);
    setProfiles(p || []);
    setDepartments(d || []);
    const init = {};
    (p || []).forEach((x) => { init[x.id] = x.max_discount_percentage; });
    setPolicy(init);
  }, []);
  const loadUsers = useCallback(async () => {
    setUsers(await getUsers());
    setDoctors(await getUsers({ role: 'REFERRING_DOCTOR' }));
  }, []);
  const loadRules = useCallback(async () => setRules(await getCommissionRules()), []);
  const loadAudit = useCallback(async (f = auditFilter) => {
    const params = Object.fromEntries(Object.entries(f).filter(([, v]) => v));
    setAudit(await getAuditLog(params));
  }, [auditFilter]);
  const loadHl7 = useCallback(async () => setHl7(await getHl7Messages()), []);
  const loadPnl = useCallback(async (r = pnlRange) => {
    const params = Object.fromEntries(Object.entries(r).filter(([, v]) => v));
    const res = await getConsolidatedPnl(params);
    if (res.success) setPnl(res.data); else say(false, res.error);
  }, [pnlRange]);

  useEffect(() => { loadBase(); }, [loadBase]);
  useEffect(() => {
    if (tab === 'users') loadUsers();
    if (tab === 'commission_rules') { loadRules(); loadUsers(); }
    if (tab === 'audit_log') loadAudit();
    if (tab === 'hl7') loadHl7();
    if (tab === 'pnl') loadPnl();
  }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  const submit = async (e) => {
    e.preventDefault();
    const v = form.values;
    let res;
    if (form.kind === 'user') {
      const payload = { username: v.username, email: v.email, first_name: v.first_name, last_name: v.last_name, role: v.role || 'TECHNICIAN', assigned_branch: v.assigned_branch || null, employee_id: v.employee_id || null, phone_number: v.phone_number || '' };
      if (v.id) res = await updateUser(v.id, payload);
      else res = await createUser({ ...payload, password: v.password });
      if (res.success) loadUsers();
    } else if (form.kind === 'password') {
      res = await setUserPassword(v.id, v.password);
    } else if (form.kind === 'profile') {
      res = await createProfile({ code: v.code, name: v.name, department: v.department, standard_price: v.standard_price || 0, cost_price: v.cost_price || 0, max_discount_percentage: v.max_discount_percentage, specimen_type: v.specimen_type || 'EDTA Whole Blood', loinc_code: v.loinc_code || null });
      if (res.success) loadBase();
    } else if (form.kind === 'rule') {
      const payload = { doctor: v.doctor, rule_type: v.rule_type || 'PERCENTAGE', percentage_rate: v.percentage_rate || 0, flat_fee_per_profile: v.flat_fee_per_profile || 0, minimum_invoice_threshold: v.minimum_invoice_threshold || 0, is_active: v.is_active !== false };
      res = v.id ? await updateCommissionRule(v.id, payload) : await createCommissionRule(payload);
      if (res.success) loadRules();
    } else if (form.kind === 'branch') {
      const payload = { code: v.code, name: v.name, branch_type: v.branch_type || 'MAIN_HUB', city: v.city, address: v.address, phone: v.phone, email: v.email || null, phc_license_number: v.phc_license_number || null, phc_license_expiry: v.phc_license_expiry || null, daily_capacity: v.daily_capacity || 500, is_active: v.is_active !== false };
      res = v.id ? await updateBranch(v.id, payload) : await createBranch(payload);
      if (res.success) loadBase();
    }
    if (res?.success) { say(true, 'Saved.'); setForm(null); } else say(false, res?.error || 'Save failed.');
  };

  const lockCeiling = async (p) => {
    const limit = parseFloat(policy[p.id]);
    if (isNaN(limit) || limit < 0 || limit > 100) return say(false, 'Enter a percentage between 0 and 100.');
    const res = await updateProfileDiscountPolicy(p.id, limit);
    if (res.success) { say(true, `Max discount for ${p.name} set to ${limit}%.`); loadBase(); } else say(false, res.error || 'Failed to update policy.');
  };
  const toggleUser = async (u) => {
    const res = u.is_active ? await deactivateUser(u.id) : await updateUser(u.id, { is_active: true });
    if (res.success) { say(true, u.is_active ? 'User deactivated.' : 'User reactivated.'); loadUsers(); } else say(false, res.error);
  };
  const runHl7 = async () => {
    const res = await sendHl7Test(hl7Text);
    say(res.success, res.success ? 'HL7 message processed.' : res.error);
    loadHl7();
  };
  const doExport = async () => {
    const res = await exportAuditLog(Object.fromEntries(Object.entries(auditFilter).filter(([, v]) => v)));
    if (!res.success) say(false, res.error);
  };

  const tabs = [
    ['kpis', Activity, 'Page 1: Enterprise KPIs'], ['catalog', FileText, 'Page 2: Test Catalog'], ['users', Users, 'Page 3: Users & Roles'],
    ['commission_rules', DollarSign, 'Page 4: Commission Rules'], ['hl7', Cpu, 'Page 5: HL7 & API Hub'],
    ['audit_log', ShieldCheck, 'Page 6: Audit Log'], ['branches', Building2, 'Page 7: Branches'], ['pnl', BarChart3, 'Page 56: Consolidated P&L']
  ];
  const hosted = useSideNav('main', tabs.map(([id, Icon, label]) => ({ id, Icon, label })), tab, (id) => { setTab(id); setForm(null); });

  const renderForm = () => {
    if (!form) return null;
    const v = form.values;
    return (
      <form onSubmit={submit} className="bg-slate-50 border border-slate-200 rounded-xl p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
        {form.kind === 'user' && (<>
          <Field label="Username"><input required className={inputCls} value={v.username || ''} onChange={(e) => setVal('username', e.target.value)} disabled={!!v.id} /></Field>
          <Field label="First name"><input className={inputCls} value={v.first_name || ''} onChange={(e) => setVal('first_name', e.target.value)} /></Field>
          <Field label="Last name"><input className={inputCls} value={v.last_name || ''} onChange={(e) => setVal('last_name', e.target.value)} /></Field>
          <Field label="Email"><input type="email" className={inputCls} value={v.email || ''} onChange={(e) => setVal('email', e.target.value)} /></Field>
          <Field label="Role"><select className={inputCls} value={v.role || 'TECHNICIAN'} onChange={(e) => setVal('role', e.target.value)}>{ROLE_OPTIONS.map(([c, n]) => <option key={c} value={c}>{n}</option>)}</select></Field>
          <Field label="Branch"><select className={inputCls} value={v.assigned_branch || ''} onChange={(e) => setVal('assigned_branch', e.target.value)}><option value="">None</option>{branches.map((b) => <option key={b.id} value={b.id}>{b.code}</option>)}</select></Field>
          <Field label="Employee ID"><input className={inputCls} value={v.employee_id || ''} onChange={(e) => setVal('employee_id', e.target.value)} /></Field>
          <Field label="Phone"><input className={inputCls} value={v.phone_number || ''} onChange={(e) => setVal('phone_number', e.target.value)} /></Field>
          {!v.id && <Field label="Initial password (min 8)"><input required minLength={8} type="password" className={inputCls} value={v.password || ''} onChange={(e) => setVal('password', e.target.value)} /></Field>}
        </>)}
        {form.kind === 'password' && (
          <Field label={`New password for ${v.username}`}><input required minLength={8} type="password" className={inputCls} value={v.password || ''} onChange={(e) => setVal('password', e.target.value)} /></Field>
        )}
        {form.kind === 'profile' && (<>
          <Field label="Code"><input required className={inputCls} value={v.code || ''} onChange={(e) => setVal('code', e.target.value)} /></Field>
          <Field label="Name"><input required className={inputCls} value={v.name || ''} onChange={(e) => setVal('name', e.target.value)} /></Field>
          <Field label="Department"><select required className={inputCls} value={v.department || ''} onChange={(e) => setVal('department', e.target.value)}><option value="">Select</option>{departments.map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></Field>
          <Field label="Standard fee (PKR)"><input required type="number" min="0" className={inputCls} value={v.standard_price || ''} onChange={(e) => setVal('standard_price', e.target.value)} /></Field>
          <Field label="Specimen tube"><input className={inputCls} value={v.specimen_type || ''} onChange={(e) => setVal('specimen_type', e.target.value)} placeholder="EDTA Whole Blood" /></Field>
          <Field label="LOINC"><input className={inputCls} value={v.loinc_code || ''} onChange={(e) => setVal('loinc_code', e.target.value)} /></Field>
          <Field label="Cost to us (PKR)"><input required type="number" min="0" className={inputCls} value={v.cost_price || ''} onChange={(e) => setVal('cost_price', e.target.value)} /></Field>
          <Field label="Maximum discount (%)"><input required type="number" min="0" max="100" className={inputCls} value={v.max_discount_percentage ?? ''} onChange={(e) => setVal('max_discount_percentage', e.target.value)} /></Field>
        </>)}
        {form.kind === 'rule' && (<>
          <Field label="Doctor"><select required className={inputCls} value={v.doctor || ''} onChange={(e) => setVal('doctor', e.target.value)} disabled={!!v.id}><option value="">Select</option>{doctors.map((d) => <option key={d.id} value={d.id}>{d.first_name} {d.last_name} ({d.username})</option>)}</select></Field>
          <Field label="Rule type"><select className={inputCls} value={v.rule_type || 'PERCENTAGE'} onChange={(e) => setVal('rule_type', e.target.value)}><option value="PERCENTAGE">Percentage</option><option value="FLAT_FEE">Flat fee</option></select></Field>
          <Field label="Percentage rate (%)"><input type="number" step="0.01" min="0" max="100" className={inputCls} value={v.percentage_rate ?? ''} onChange={(e) => setVal('percentage_rate', e.target.value)} /></Field>
          <Field label="Flat fee per profile (PKR)"><input type="number" step="0.01" min="0" className={inputCls} value={v.flat_fee_per_profile ?? ''} onChange={(e) => setVal('flat_fee_per_profile', e.target.value)} /></Field>
          <Field label="Minimum invoice (PKR)"><input type="number" step="0.01" min="0" className={inputCls} value={v.minimum_invoice_threshold ?? ''} onChange={(e) => setVal('minimum_invoice_threshold', e.target.value)} /></Field>
          <Field label="Active"><select className={inputCls} value={v.is_active === false ? 'no' : 'yes'} onChange={(e) => setVal('is_active', e.target.value === 'yes')}><option value="yes">Active</option><option value="no">Inactive</option></select></Field>
        </>)}
        {form.kind === 'branch' && (<>
          <Field label="Code"><input required className={inputCls} value={v.code || ''} onChange={(e) => setVal('code', e.target.value)} /></Field>
          <Field label="Name"><input required className={inputCls} value={v.name || ''} onChange={(e) => setVal('name', e.target.value)} /></Field>
          <Field label="Type"><select className={inputCls} value={v.branch_type || 'MAIN_HUB'} onChange={(e) => setVal('branch_type', e.target.value)}><option value="MAIN_HUB">Main hub</option><option value="COLLECTION_CENTER">Collection center</option><option value="REGIONAL_HUB">Regional hub</option><option value="SATELLITE">Satellite lab</option></select></Field>
          <Field label="City"><input required className={inputCls} value={v.city || ''} onChange={(e) => setVal('city', e.target.value)} /></Field>
          <Field label="Address"><input required className={inputCls} value={v.address || ''} onChange={(e) => setVal('address', e.target.value)} /></Field>
          <Field label="Phone"><input required className={inputCls} value={v.phone || ''} onChange={(e) => setVal('phone', e.target.value)} /></Field>
          <Field label="Email"><input type="email" className={inputCls} value={v.email || ''} onChange={(e) => setVal('email', e.target.value)} /></Field>
          <Field label="PHC licence no."><input className={inputCls} value={v.phc_license_number || ''} onChange={(e) => setVal('phc_license_number', e.target.value)} /></Field>
          <Field label="PHC licence expiry"><input type="date" className={inputCls} value={v.phc_license_expiry || ''} onChange={(e) => setVal('phc_license_expiry', e.target.value)} /></Field>
          <Field label="Daily capacity"><input type="number" min="1" className={inputCls} value={v.daily_capacity || ''} onChange={(e) => setVal('daily_capacity', e.target.value)} /></Field>
          <Field label="Status"><select className={inputCls} value={v.is_active === false ? 'no' : 'yes'} onChange={(e) => setVal('is_active', e.target.value === 'yes')}><option value="yes">Active</option><option value="no">Inactive</option></select></Field>
        </>)}
        <div className="md:col-span-3 flex gap-2 justify-end">
          <button type="button" className={ghostCls} onClick={() => setForm(null)}>Cancel</button>
          <button type="submit" className={btnCls}><Save className="w-3.5 h-3.5" /> Save</button>
        </div>
      </form>
    );
  };

  return (
    <div className="space-y-6">
      <div className={hosted ? 'hidden' : "flex flex-wrap border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-x-5 text-xs font-semibold"}>
        {tabs.map(([id, Icon, label]) => (
          <button key={id} onClick={() => { setTab(id); setForm(null); }}
            className={`pb-3 flex items-center gap-2 border-b-2 ${tab === id ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>
            <Icon className="w-4 h-4" /> {label}
          </button>
        ))}
      </div>

      {notice && (
        <div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>
          {notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span>
        </div>
      )}

      {tab === 'kpis' && stats && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            {[['Collected Revenue', money(stats.total_revenue)], ['Patients', `${stats.total_patients}`], ['Orders Today', `${stats.today_orders} of ${stats.total_orders}`], ['Critical Holds', `${stats.critical_holds}`]].map(([l, v]) => (
              <div key={l} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                <div className="text-xs font-semibold text-slate-500 uppercase">{l}</div>
                <div className="text-2xl font-bold text-slate-900 mt-2">{v}</div>
              </div>
            ))}
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-5 py-3 border-b bg-slate-50 font-bold text-xs uppercase text-slate-700">Branches ({stats.branches_active} active)</div>
            <table className="w-full text-left text-xs"><thead className="bg-slate-100/70 text-slate-600 font-semibold"><tr><th className="py-2.5 px-4">Code</th><th className="py-2.5 px-4">Name</th><th className="py-2.5 px-4">City</th><th className="py-2.5 px-4">Capacity/day</th><th className="py-2.5 px-4">Status</th></tr></thead>
              <tbody className="divide-y divide-slate-100">{branches.map((b) => (
                <tr key={b.id}><td className="py-2.5 px-4 font-bold">{b.code}</td><td className="py-2.5 px-4">{b.name}</td><td className="py-2.5 px-4">{b.city}</td><td className="py-2.5 px-4">{b.daily_capacity}</td><td className="py-2.5 px-4"><span className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${b.is_active ? 'bg-emerald-500/10 text-emerald-700' : 'bg-slate-400/15 text-slate-500'}`}>{b.is_active ? 'Active' : 'Inactive'}</span></td></tr>))}</tbody></table>
          </div>
        </div>
      )}

      {tab === 'catalog' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <h3 className="font-bold text-base text-slate-900">Master Test Catalog</h3>
            <button className={btnCls} onClick={() => open('profile')}><Plus className="w-3.5 h-3.5" /> Create New Profile</button>
          </div>
          {renderForm()}
          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2.5 px-3">Code</th><th className="py-2.5 px-3">Profile</th><th className="py-2.5 px-3">Specimen</th><th className="py-2.5 px-3">LOINC</th><th className="py-2.5 px-3 text-right">Fee</th><th className="py-2.5 px-3 text-center">Max discount %</th><th className="py-2.5 px-3 text-center">Lock</th></tr></thead>
              <tbody className="divide-y text-slate-700">
                {profiles.length === 0 && <tr><td colSpan={7} className="py-6 text-center text-slate-400">No profiles yet.</td></tr>}
                {profiles.map((p) => (
                  <tr key={p.id}>
                    <td className="py-2.5 px-3 font-mono font-bold text-teal-800">{p.code}</td><td className="py-2.5 px-3 font-bold">{p.name}</td>
                    <td className="py-2.5 px-3">{p.specimen_type}</td><td className="py-2.5 px-3 font-mono">{p.loinc_code || '-'}</td>
                    <td className="py-2.5 px-3 font-mono text-right">{money(p.standard_price)}</td>
                    <td className="py-2.5 px-3 text-center"><input type="number" min="0" max="100" aria-label={`Max discount for ${p.name}`} value={policy[p.id] ?? ''} onChange={(e) => setPolicy({ ...policy, [p.id]: e.target.value })} className="w-16 px-2 py-1 text-center border border-teal-300 rounded font-mono text-xs" /></td>
                    <td className="py-2.5 px-3 text-center"><button className={btnCls + ' mx-auto'} onClick={() => lockCeiling(p)}><Save className="w-3.5 h-3.5" /> Lock</button></td>
                  </tr>))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'users' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <h3 className="font-bold text-base text-slate-900">Users, Roles and Branch Assignment</h3>
            <button className={btnCls} onClick={() => open('user')}><Plus className="w-3.5 h-3.5" /> Add User</button>
          </div>
          {renderForm()}
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2.5 px-3">Username</th><th className="py-2.5 px-3">Name</th><th className="py-2.5 px-3">Role</th><th className="py-2.5 px-3">Branch</th><th className="py-2.5 px-3">Status</th><th className="py-2.5 px-3">Actions</th></tr></thead>
            <tbody className="divide-y text-slate-700">{users.map((u) => (
              <tr key={u.id}>
                <td className="py-2.5 px-3 font-mono font-bold">{u.username}</td><td className="py-2.5 px-3">{u.first_name} {u.last_name}</td>
                <td className="py-2.5 px-3">{(ROLE_OPTIONS.find(([c]) => c === u.role) || [])[1] || u.role}</td><td className="py-2.5 px-3">{u.branch_name || '-'}</td>
                <td className="py-2.5 px-3"><span className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${u.is_active ? 'bg-emerald-500/10 text-emerald-700' : 'bg-slate-400/15 text-slate-500'}`}>{u.is_active ? 'Active' : 'Inactive'}</span></td>
                <td className="py-2.5 px-3 flex gap-2">
                  <button className={ghostCls} onClick={() => open('user', { ...u, assigned_branch: u.assigned_branch || '' })}>Edit</button>
                  <button className={ghostCls} onClick={() => open('password', { id: u.id, username: u.username })}>Reset password</button>
                  <button className={ghostCls} onClick={() => toggleUser(u)}>{u.is_active ? 'Deactivate' : 'Reactivate'}</button>
                </td>
              </tr>))}</tbody>
          </table>
        </div>
      )}

      {tab === 'commission_rules' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div><h3 className="font-bold text-base text-slate-900">Referring Doctor Commission Rules</h3><p className="text-xs text-slate-500">Changes apply to new orders only. Settled entries are not recalculated.</p></div>
            <button className={btnCls} onClick={() => open('rule')}><Plus className="w-3.5 h-3.5" /> Add Commission Agreement</button>
          </div>
          {renderForm()}
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2.5 px-3">Doctor</th><th className="py-2.5 px-3">Type</th><th className="py-2.5 px-3">Rate</th><th className="py-2.5 px-3">Minimum invoice</th><th className="py-2.5 px-3">Status</th><th className="py-2.5 px-3">Actions</th></tr></thead>
            <tbody className="divide-y text-slate-700">{rules.map((r) => (
              <tr key={r.id}>
                <td className="py-2.5 px-3 font-bold">{r.doctor_name}</td><td className="py-2.5 px-3">{r.rule_type === 'PERCENTAGE' ? 'Percentage' : 'Flat fee'}</td>
                <td className="py-2.5 px-3 font-mono">{r.rule_type === 'PERCENTAGE' ? `${r.percentage_rate}%` : money(r.flat_fee_per_profile)}</td>
                <td className="py-2.5 px-3 font-mono">{money(r.minimum_invoice_threshold)}</td><td className="py-2.5 px-3"><span className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${r.is_active ? 'bg-emerald-500/10 text-emerald-700' : 'bg-slate-400/15 text-slate-500'}`}>{r.is_active ? 'Active' : 'Inactive'}</span></td>
                <td className="py-2.5 px-3 flex gap-2"><button className={ghostCls} onClick={() => open('rule', r)}>Edit</button>
                  <button className={ghostCls} onClick={async () => { const res = await updateCommissionRule(r.id, { is_active: !r.is_active }); res.success ? loadRules() : say(false, res.error); }}>{r.is_active ? 'Deactivate' : 'Activate'}</button></td>
              </tr>))}</tbody>
          </table>
        </div>
      )}

      {tab === 'hl7' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <h3 className="font-bold text-base text-slate-900">HL7 Engine and API Hub</h3>
          <textarea aria-label="HL7 test message" className={inputCls + ' font-mono h-28'} value={hl7Text} onChange={(e) => setHl7Text(e.target.value)} />
          <div className="flex gap-2"><button className={btnCls} onClick={runHl7}><Cpu className="w-3.5 h-3.5" /> Send test message</button><button className={ghostCls} onClick={loadHl7}>Refresh</button></div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2.5 px-3">Time</th><th className="py-2.5 px-3">Source</th><th className="py-2.5 px-3">Size</th><th className="py-2.5 px-3">Result</th></tr></thead>
            <tbody className="divide-y">{hl7.length === 0 && <tr><td colSpan={4} className="py-4 text-center text-slate-400">No HL7 messages yet.</td></tr>}
              {hl7.map((m) => (<tr key={m.id}><td className="py-2.5 px-3 font-mono">{new Date(m.created_at).toLocaleString()}</td><td className="py-2.5 px-3">{m.actor_username || 'analyzer'}</td><td className="py-2.5 px-3">{m.detail?.bytes} bytes</td><td className="py-2.5 px-3">{m.detail?.ok ? 'Parsed' : 'Rejected'}</td></tr>))}</tbody></table>
        </div>
      )}

      {tab === 'audit_log' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <h3 className="font-bold text-base text-slate-900">Global Immutable Audit Log</h3>
            <button className={ghostCls + ' flex items-center gap-1.5'} onClick={doExport}><Download className="w-4 h-4" /> Export CSV</button>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-5 gap-3 items-end">
            <Field label="Actor"><input className={inputCls} value={auditFilter.actor} onChange={(e) => setAuditFilter({ ...auditFilter, actor: e.target.value })} /></Field>
            <Field label="Action starts with"><input className={inputCls} value={auditFilter.action} placeholder="user." onChange={(e) => setAuditFilter({ ...auditFilter, action: e.target.value })} /></Field>
            <Field label="From"><input type="date" className={inputCls} value={auditFilter.date_from} onChange={(e) => setAuditFilter({ ...auditFilter, date_from: e.target.value })} /></Field>
            <Field label="To"><input type="date" className={inputCls} value={auditFilter.date_to} onChange={(e) => setAuditFilter({ ...auditFilter, date_to: e.target.value })} /></Field>
            <button className={btnCls} onClick={() => loadAudit(auditFilter)}>Apply filters</button>
          </div>
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-slate-50 border-b text-slate-600 font-sans font-semibold"><tr><th className="py-2.5 px-3">Time</th><th className="py-2.5 px-3">Actor</th><th className="py-2.5 px-3">Action</th><th className="py-2.5 px-3">Entity</th><th className="py-2.5 px-3">Detail</th></tr></thead>
            <tbody className="divide-y text-slate-700">{audit.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400 font-sans">No entries.</td></tr>}
              {audit.map((a) => (<tr key={a.id}><td className="py-2 px-3">{new Date(a.created_at).toLocaleString()}</td><td className="py-2 px-3 font-sans">{a.actor_username || '-'} <span className="text-slate-400">{a.actor_role}</span></td><td className="py-2 px-3 text-teal-700">{a.action}</td><td className="py-2 px-3">{a.entity_type} {a.entity_id}</td><td className="py-2 px-3 text-slate-500">{JSON.stringify(a.detail)}</td></tr>))}</tbody>
          </table>
        </div>
      )}

      {tab === 'branches' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <h3 className="font-bold text-base text-slate-900">Multi-Branch and Franchise Management</h3>
            <button className={btnCls} onClick={() => open('branch')}><Plus className="w-3.5 h-3.5" /> Add Branch</button>
          </div>
          {renderForm()}
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2.5 px-3">Code</th><th className="py-2.5 px-3">Name</th><th className="py-2.5 px-3">City</th><th className="py-2.5 px-3">PHC licence</th><th className="py-2.5 px-3">Expiry</th><th className="py-2.5 px-3">Status</th><th className="py-2.5 px-3">Actions</th></tr></thead>
            <tbody className="divide-y text-slate-700">{branches.map((b) => (
              <tr key={b.id}>
                <td className="py-2.5 px-3 font-bold">{b.code}</td><td className="py-2.5 px-3">{b.name}</td><td className="py-2.5 px-3">{b.city}</td><td className="py-2.5 px-3">{b.phc_license_number || '-'}</td>
                <td className="py-2.5 px-3">{b.phc_license_expiry ? <span className={b.phc_days_left < 30 ? 'text-rose-700 font-bold' : ''}>{b.phc_license_expiry}{b.phc_days_left < 30 ? ` (${b.phc_days_left} days left)` : ''}</span> : '-'}</td>
                <td className="py-2.5 px-3"><span className={`inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold ${b.is_active ? 'bg-emerald-500/10 text-emerald-700' : 'bg-slate-400/15 text-slate-500'}`}>{b.is_active ? 'Active' : 'Inactive'}</span></td>
                <td className="py-2.5 px-3 flex gap-2"><button className={ghostCls} onClick={() => open('branch', b)}>Edit</button>
                  <button className={ghostCls} onClick={async () => { const res = await updateBranch(b.id, { is_active: !b.is_active }); res.success ? loadBase() : say(false, res.error); }}>{b.is_active ? 'Deactivate' : 'Activate'}</button></td>
              </tr>))}</tbody>
          </table>
        </div>
      )}

      {tab === 'pnl' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <h3 className="font-bold text-base text-slate-900">Multi-Branch Financial Consolidation</h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
            <Field label="From"><input type="date" className={inputCls} value={pnlRange.from} onChange={(e) => setPnlRange({ ...pnlRange, from: e.target.value })} /></Field>
            <Field label="To"><input type="date" className={inputCls} value={pnlRange.to} onChange={(e) => setPnlRange({ ...pnlRange, to: e.target.value })} /></Field>
            <button className={btnCls} onClick={() => loadPnl(pnlRange)}>Apply range</button>
          </div>
          {pnl && (
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2.5 px-3">Branch</th><th className="py-2.5 px-3 text-right">Gross</th><th className="py-2.5 px-3 text-right">Discounts</th><th className="py-2.5 px-3 text-right">Net billed</th><th className="py-2.5 px-3 text-right">Collected</th><th className="py-2.5 px-3 text-right">Dues</th><th className="py-2.5 px-3 text-right">Test cost</th><th className="py-2.5 px-3 text-right">Doctor commission</th><th className="py-2.5 px-3 text-right">Agent commission</th><th className="py-2.5 px-3 text-right">Expenses</th><th className="py-2.5 px-3 text-right">Net profit</th></tr></thead>
              <tbody className="divide-y text-slate-700 font-mono">
                {pnl.branches.map((b) => (<tr key={b.branch_id}><td className="py-2.5 px-3 font-sans font-bold">{b.branch_code}</td>{['gross', 'discounts', 'net_billed', 'collected', 'dues', 'test_cost', 'commission', 'agent_commission', 'expenses', 'net_profit'].map((k) => <td key={k} className="py-2.5 px-3 text-right">{Number(b[k]).toLocaleString()}</td>)}</tr>))}
                <tr className="font-bold bg-slate-50"><td className="py-2.5 px-3 font-sans">Total</td>{['gross', 'discounts', 'net_billed', 'collected', 'dues', 'test_cost', 'commission', 'agent_commission', 'expenses', 'net_profit'].map((k) => <td key={k} className="py-2.5 px-3 text-right">{Number(pnl.totals[k]).toLocaleString()}</td>)}</tr>
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
