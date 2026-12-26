import { useSideNav } from '../SideNav';
import React, { useState, useEffect, useCallback } from 'react';
import {
  Clock, Activity, DollarSign, Users, BarChart3, ShieldCheck, Package, AlertTriangle, CheckCircle2,
  Percent, Plus, Save, Download, Banknote, Trash2
} from 'lucide-react';
import {
  getBranchDashboard, getShiftWeek, createShift, deleteShift, publishShiftWeek, getUsers, getDepartments,
  getTechnicianActivity, getReconciliation, closeCashDay, getDuesLedger, collectInvoicePayment,
  getCommissionSummary, getUnsettledCommissions, createPayoutBatch, downloadPayoutBatch, settleDoctorCommission,
  getTestAnalytics, getPhcReadiness, downloadPhcBundle, getInventory, createInventoryItem, receiveStock,
  consumeStock, downloadPurchaseOrder, getIncidents, createIncident, resolveIncident,
  getProfiles, updateProfileDiscountPolicy, getStoredAuthUser
} from '../../services/api';

import ComplianceHub from './ComplianceHub';
import FinanceOps from './FinanceOps';
import TestProfit from './TestProfit';
import FinanceAnalytics from './FinanceAnalytics';
import { LabUsers, LabCatalog } from './LabAdminCatalogUsers';
const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-sky-500';
const btnCls = 'px-3 py-1.5 bg-sky-600 hover:bg-sky-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value, tone = 'text-slate-900' }) => (
  <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className={`text-xl font-bold mt-1 ${tone}`}>{value}</div></div>
);
const iso = (d) => d.toISOString().slice(0, 10);
const mondayOf = (d) => { const x = new Date(d); x.setDate(x.getDate() - ((x.getDay() + 6) % 7)); return x; };
const addDays = (d, n) => { const x = new Date(d); x.setDate(x.getDate() + n); return x; };
const SHIFT_LABEL = { MORNING: 'M 07-15', EVENING: 'E 15-23', NIGHT: 'N 23-07' };
const STATUS_TONE = { Compliant: 'bg-emerald-100 text-emerald-800', 'At risk': 'bg-amber-100 text-amber-800', 'Non-compliant': 'bg-rose-100 text-rose-800' };

export default function LabAdminDashboard() {
  const me = getStoredAuthUser();
  const [tab, setTab] = useState('branch_ops');
  const [moneyTab, setMoneyTab] = useState('dues');
  const sec = (id) => tab === id || (tab === 'money' && moneyTab === id);
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 6000); };

  const [dash, setDash] = useState(null);
  // shifts
  const [weekStart, setWeekStart] = useState(iso(mondayOf(new Date())));
  const [shifts, setShifts] = useState([]);
  const [staff, setStaff] = useState([]);
  const [departments, setDepartments] = useState([]);
  // activity
  const [activity, setActivity] = useState(null);
  // reconciliation
  const [recDate, setRecDate] = useState(iso(new Date()));
  const [rec, setRec] = useState(null);
  const [counted, setCounted] = useState('');
  const [recNotes, setRecNotes] = useState('');
  // dues
  const [dues, setDues] = useState(null);
  const [payAmt, setPayAmt] = useState({});
  // commissions and payouts
  const [summary, setSummary] = useState([]);
  const [unsettled, setUnsettled] = useState([]);
  const [selected, setSelected] = useState({});
  // analytics
  const [analytics, setAnalytics] = useState(null);
  // phc
  const [phc, setPhc] = useState(null);
  // inventory
  const [items, setItems] = useState([]);
  const [newItem, setNewItem] = useState(null);
  const [qty, setQty] = useState({});
  // incidents
  const [incidents, setIncidents] = useState([]);
  const [newInc, setNewInc] = useState(null);
  const [closing, setClosing] = useState({});
  // discount policy
  const [profiles, setProfiles] = useState([]);
  const [policy, setPolicy] = useState({});

  const loadShifts = useCallback(async (start = weekStart) => {
    const r = await getShiftWeek(start);
    if (r.success) setShifts(r.data.shifts); else say(false, r.error);
  }, [weekStart]);
  const loadDues = useCallback(async () => { const r = await getDuesLedger(); r.success ? setDues(r.data) : say(false, r.error); }, []);
  const loadRec = useCallback(async (d = recDate) => { const r = await getReconciliation(d); r.success ? setRec(r.data) : say(false, r.error); }, [recDate]);
  const loadCommissions = useCallback(async () => {
    const [s, u] = await Promise.all([getCommissionSummary(), getUnsettledCommissions()]);
    if (s.success) setSummary(s.data);
    setUnsettled(u); setSelected({});
  }, []);
  const loadItems = useCallback(async () => setItems(await getInventory()), []);
  const loadIncidents = useCallback(async () => setIncidents(await getIncidents()), []);

  useEffect(() => {
    if (tab === 'branch_ops') getBranchDashboard().then((r) => (r.success ? setDash(r.data) : say(false, r.error)));
    if (tab === 'shift_roster') {
      loadShifts();
      getUsers().then((u) => setStaff(u.filter((x) => ['TECHNICIAN', 'TECHNOLOGIST'].includes(x.role) && x.is_active)));
      getDepartments().then(setDepartments);
    }
    if (tab === 'tech_activity') getTechnicianActivity({}).then((r) => (r.success ? setActivity(r.data) : say(false, r.error)));
    if (sec('reconciliation')) loadRec();
    if (sec('dues')) loadDues();
    if (sec('commissions')) loadCommissions();
    if (tab === 'analytics') getTestAnalytics({}).then((r) => (r.success ? setAnalytics(r.data) : say(false, r.error)));
    if (tab === 'phc_msds') getPhcReadiness().then((r) => (r.success ? setPhc(r.data) : say(false, r.error)));
    if (tab === 'inventory') loadItems();
    if (tab === 'incidents') loadIncidents();
    if (tab === 'discount_policy') getProfiles().then((p) => { setProfiles(p); const m = {}; p.forEach((x) => { m[x.id] = x.max_discount_percentage; }); setPolicy(m); });
  }, [tab, moneyTab]); // eslint-disable-line react-hooks/exhaustive-deps

  const days = Array.from({ length: 7 }, (_, i) => iso(addDays(new Date(weekStart), i)));
  const shiftAt = (uid, day) => shifts.find((s) => s.staff_member === uid && s.date === day);
  const moveWeek = (n) => { const w = iso(addDays(new Date(weekStart), n * 7)); setWeekStart(w); loadShifts(w); };
  const addShift = async (uid, day, type) => {
    if (!type) return;
    const dept = departments[0];
    if (!dept) return say(false, 'No department configured.');
    const r = await createShift({ staff_member: uid, branch: me?.assigned_branch?.id, department: dept.id, date: day, shift_type: type, bench_name: 'Bench 1' });
    r.success ? loadShifts() : say(false, Array.isArray(r.error) ? r.error.join(' ') : r.error);
  };
  const removeShift = async (id) => { const r = await deleteShift(id); r.success ? loadShifts() : say(false, r.error); };
  const publishWeek = async () => { const r = await publishShiftWeek(weekStart); r.success ? (say(true, `Published ${r.data.published} shifts.`), loadShifts()) : say(false, r.error); };

  const closeDay = async () => {
    const r = await closeCashDay({ date: recDate, counted_amount: counted, notes: recNotes });
    if (r.success) { say(true, r.data.incident_number ? `Day closed. Variance incident ${r.data.incident_number} raised.` : 'Day closed.'); loadRec(); } else say(false, r.error);
  };
  const collect = async (inv) => {
    const r = await collectInvoicePayment(inv.id, { amount: payAmt[inv.id], payment_method: 'CASH' });
    if (r.success) { say(true, `Recorded payment on ${inv.invoice_number}.`); setPayAmt({ ...payAmt, [inv.id]: '' }); loadDues(); } else say(false, r.error);
  };
  const runBatch = async () => {
    const ids = Object.keys(selected).filter((k) => selected[k]).map(Number);
    if (!ids.length) return say(false, 'Select at least one commission entry.');
    const r = await createPayoutBatch(ids);
    if (r.success) { say(true, `Batch ${r.data.reference} settled ${r.data.entry_count} entries (${money(r.data.total_amount)}).`); await downloadPayoutBatch(r.data.id, r.data.reference); loadCommissions(); } else say(false, r.error);
  };
  const stock = async (kind, it) => {
    const r = await (kind === 'receive' ? receiveStock : consumeStock)(it.id, qty[it.id]);
    if (r.success) { setQty({ ...qty, [it.id]: '' }); loadItems(); } else say(false, r.error);
  };
  const saveItem = async (e) => {
    e.preventDefault();
    const r = await createInventoryItem({ ...newItem, expiry_date: newItem.expiry_date || null });
    if (r.success) { setNewItem(null); loadItems(); say(true, 'Item added.'); } else say(false, r.error);
  };
  const saveIncident = async (e) => {
    e.preventDefault();
    const r = await createIncident(newInc);
    if (r.success) { setNewInc(null); loadIncidents(); say(true, 'Incident logged.'); } else say(false, r.error);
  };
  const closeIncident = async (inc) => {
    const c = closing[inc.id] || {};
    const r = await resolveIncident(inc.id, { root_cause_analysis: c.rca ?? inc.root_cause_analysis, capa_plan: c.capa ?? inc.capa_plan });
    r.success ? (say(true, `${inc.incident_number} closed.`), loadIncidents()) : say(false, r.error);
  };
  const lockCeiling = async (p) => {
    const v = parseFloat(policy[p.id]);
    if (isNaN(v) || v < 0 || v > 100) return say(false, 'Enter a percentage between 0 and 100.');
    const r = await updateProfileDiscountPolicy(p.id, v);
    say(!!r.success, r.success ? `Max discount for ${p.name} set to ${v}%.` : r.error || 'Failed to update policy.');
  };

  const tabs = [
    ['branch_ops', Activity, 'Overview'], ['shift_roster', Clock, 'Shifts'], ['tech_activity', Users, 'Tech Activity'],
    ['money', DollarSign, 'Money: Dues, Commissions, Cash'], ['phc_msds', ShieldCheck, 'PHC Compliance'], ['inventory', Package, 'Inventory'],
    ['incidents', AlertTriangle, 'Incidents'], ['staff_users', Users, 'Staff Users'], ['catalog', Percent, 'Tests and Prices']
  ];
  const hosted = useSideNav('main', tabs.map(([id, Icon, label]) => ({ id, Icon, label })), tab, (id) => setTab(id));
  const openInc = incidents.filter((i) => !i.is_resolved).length;

  return (
    <div className="space-y-6">
      <div className={hosted ? 'hidden' : "flex flex-wrap border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-x-5 text-xs font-semibold"}>
        {tabs.map(([id, Icon, label]) => (
          <button key={id} onClick={() => setTab(id)} className={`pb-3 flex items-center gap-2 border-b-2 ${tab === id ? 'border-sky-600 text-sky-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}>
            <Icon className="w-4 h-4" /> {label}
          </button>
        ))}
      </div>
      {notice && (
        <div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>
          {notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span>
        </div>
      )}

      {tab === 'branch_ops' && dash && (
        <div className="space-y-4">
          <h3 className="font-bold text-base text-slate-900">{dash.branch.name} ({dash.branch.code})</h3>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card label="Orders today" value={dash.orders_today} /><Card label="Pending orders" value={dash.pending_orders} />
            <Card label="Verified" value={dash.verified_orders} /><Card label="Critical results" value={dash.critical_results} tone={dash.critical_results ? 'text-rose-700' : undefined} />
            <Card label="Collected today" value={money(dash.collected_today)} /><Card label="Open dues" value={money(dash.open_dues)} />
            <Card label="Staff on shift today" value={dash.staff_on_shift_today} /><Card label="Rejected specimens" value={dash.rejected_specimens} />
            <Card label="Open incidents" value={dash.open_incidents} /><Card label="Low stock items" value={dash.low_stock_items} tone={dash.low_stock_items ? 'text-amber-700' : undefined} />
          </div>
        </div>
      )}

      {tab === 'branch_ops' && <TestProfit say={say} />}
      {tab === 'shift_roster' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex flex-wrap justify-between items-center gap-2 border-b pb-3">
            <h3 className="font-bold text-base text-slate-900">Weekly Shift Planner</h3>
            <div className="flex items-center gap-2">
              <button className={ghostCls} onClick={() => moveWeek(-1)}>Previous week</button>
              <span className="text-xs font-mono">{weekStart}</span>
              <button className={ghostCls} onClick={() => moveWeek(1)}>Next week</button>
              <button className={btnCls} onClick={publishWeek}><Plus className="w-3.5 h-3.5" /> Publish Weekly Roster</button>
            </div>
          </div>
          <div className="overflow-x-auto"><table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Staff</th>{days.map((d) => <th key={d} className="py-2 px-2">{d.slice(5)}</th>)}</tr></thead>
            <tbody className="divide-y">{staff.map((u) => (
              <tr key={u.id}><td className="py-2 px-3 font-bold">{u.first_name} {u.last_name || u.username}</td>
                {days.map((d) => { const s = shiftAt(u.id, d); return (
                  <td key={d} className="py-2 px-2">{s ? (
                    <span className={`inline-flex items-center gap-1 px-2 py-0.5 rounded ${s.is_published ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'}`}>
                      {SHIFT_LABEL[s.shift_type] || s.shift_type}
                      <button aria-label="Remove shift" onClick={() => removeShift(s.id)}><Trash2 className="w-3 h-3" /></button></span>
                  ) : (
                    <select aria-label={`Add shift for ${u.username} on ${d}`} className={inputCls} value="" onChange={(e) => addShift(u.id, d, e.target.value)}>
                      <option value="">OFF</option>{Object.entries(SHIFT_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
                    </select>)}</td>); })}
              </tr>))}</tbody></table></div>
          <p className="text-xs text-slate-500">Amber shifts are drafts. The server blocks overlaps, under 12 h rest, over 48 h per week and more than 6 consecutive days.</p>
        </div>
      )}

      {tab === 'tech_activity' && activity && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <h3 className="font-bold text-base text-slate-900">Technician Activity ({activity.from} to {activity.to})</h3>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Name</th><th className="py-2 px-3">Shifts</th><th className="py-2 px-3">Late</th><th className="py-2 px-3">Overtime h</th><th className="py-2 px-3">Results entered</th><th className="py-2 px-3">Specimens received</th><th className="py-2 px-3">QC runs</th></tr></thead>
            <tbody className="divide-y">{activity.staff.map((s) => (<tr key={s.user_id}><td className="py-2 px-3 font-bold">{s.name}</td><td className="py-2 px-3">{s.shifts}</td><td className="py-2 px-3">{s.late_shifts}</td><td className="py-2 px-3">{s.overtime_hours}</td><td className="py-2 px-3">{s.results_entered}</td><td className="py-2 px-3">{s.specimens_received}</td><td className="py-2 px-3">{s.qc_runs}</td></tr>))}</tbody></table>
          <p className="text-xs text-slate-500">Rejected specimens in range: {activity.rejected_specimens}</p>
        </div>
      )}

      {tab === 'money' && (
        <div role="tablist" className="flex flex-wrap gap-2">{[['trends', 'Trends and daybook'], ['dues', 'Dues'], ['commissions', 'Commissions and payouts'], ['reconciliation', 'Cash reconciliation'], ['finance_ops', 'Expenses, refunds and agents']].map(([id, label]) => (
          <button key={id} role="tab" aria-selected={moneyTab === id} onClick={() => setMoneyTab(id)} className={`px-3 py-1.5 rounded-lg text-xs font-bold ${moneyTab === id ? 'bg-sky-700 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}>{label}</button>))}</div>
      )}
      {sec('trends') && <FinanceAnalytics say={say} />}
      {sec('reconciliation') && rec && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex items-end gap-3 border-b pb-3">
            <Field label="Business date"><input type="date" className={inputCls} value={recDate} onChange={(e) => { setRecDate(e.target.value); loadRec(e.target.value); }} /></Field>
            <h3 className="font-bold text-base text-slate-900">Daily Cash Reconciliation, {rec.branch}</h3>
          </div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4"><Card label="Expected cash" value={money(rec.expected_cash)} /><Card label="Total collected" value={money(rec.total_collected)} />
            {Object.entries(rec.by_method).map(([m, v]) => <Card key={m} label={m} value={money(v)} />)}</div>
          {rec.close ? (
            <div className="p-3 rounded-lg bg-slate-50 border text-xs">Closed by {rec.close.closed_by_name}. Counted {money(rec.close.counted_amount)}, variance <b className={Number(rec.close.variance) === 0 ? '' : 'text-rose-700'}>{money(rec.close.variance)}</b>.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end">
              <Field label="Counted cash (PKR)"><input type="number" min="0" className={inputCls} value={counted} onChange={(e) => setCounted(e.target.value)} /></Field>
              <Field label="Notes"><input className={inputCls} value={recNotes} maxLength={300} onChange={(e) => setRecNotes(e.target.value)} /></Field>
              <button className={btnCls} disabled={counted === ''} onClick={closeDay}><Save className="w-3.5 h-3.5" /> Sign off and close day</button>
            </div>)}
        </div>
      )}

      {sec('dues') && dues && (
        <div className="space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-5 gap-4"><Card label={`Receivables (${dues.accounts} accounts)`} value={money(dues.total_receivables)} />
            {Object.entries(dues.aging).map(([k, v]) => <Card key={k} label={`Aging ${k} days`} value={money(v)} tone={k === '60+' && v ? 'text-rose-700' : undefined} />)}</div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
            <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Invoice</th><th className="py-2 px-3 text-right">Dues</th><th className="py-2 px-3">Age</th><th className="py-2 px-3">Collect (PKR)</th></tr></thead>
              <tbody className="divide-y">{dues.patients.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No outstanding dues.</td></tr>}
                {dues.patients.flatMap((p) => p.invoices.map((i) => (
                  <tr key={i.id}><td className="py-2 px-3 font-bold">{p.name} <span className="font-mono text-slate-400">{p.mr_number}</span></td><td className="py-2 px-3 font-mono">{i.invoice_number}</td>
                    <td className="py-2 px-3 text-right font-mono">{money(i.dues_amount)}</td><td className="py-2 px-3">{i.age_days} d</td>
                    <td className="py-2 px-3 flex gap-2"><input type="number" min="1" max={i.dues_amount} aria-label={`Amount for ${i.invoice_number}`} className={inputCls + ' w-24'} value={payAmt[i.id] || ''} onChange={(e) => setPayAmt({ ...payAmt, [i.id]: e.target.value })} />
                      <button className={btnCls} disabled={!payAmt[i.id]} onClick={() => collect(i)}>Record payment</button></td></tr>)))}</tbody></table>
          </div>
        </div>
      )}

      {sec('commissions') && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
            <h3 className="font-bold text-base text-slate-900">Monthly Partner Summary</h3>
            <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Month</th><th className="py-2 px-3">Doctor</th><th className="py-2 px-3">Entries</th><th className="py-2 px-3 text-right">Billed</th><th className="py-2 px-3 text-right">Earned</th><th className="py-2 px-3 text-right">Settled</th><th className="py-2 px-3 text-right">Pending</th></tr></thead>
              <tbody className="divide-y">{summary.map((r) => (<tr key={r.doctor_id + r.month}><td className="py-2 px-3 font-mono">{r.month}</td><td className="py-2 px-3 font-bold">{r.doctor}</td><td className="py-2 px-3">{r.entries}</td><td className="py-2 px-3 text-right font-mono">{money(r.billed)}</td><td className="py-2 px-3 text-right font-mono">{money(r.earned)}</td><td className="py-2 px-3 text-right font-mono">{money(r.settled)}</td><td className="py-2 px-3 text-right font-mono font-bold">{money(r.pending)}</td></tr>))}</tbody></table>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
            <div className="flex justify-between items-center"><h3 className="font-bold text-base text-slate-900">Bulk Settlement</h3>
              <button className={btnCls} onClick={runBatch}><Download className="w-3.5 h-3.5" /> Settle selected and download batch file</button></div>
            <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Select</th><th className="py-2 px-3">Doctor</th><th className="py-2 px-3">Order</th><th className="py-2 px-3 text-right">Commission</th><th className="py-2 px-3">Single</th></tr></thead>
              <tbody className="divide-y">{unsettled.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">Nothing pending.</td></tr>}
                {unsettled.map((c) => (<tr key={c.id}><td className="py-2 px-3"><input type="checkbox" aria-label={`Select ${c.order_number}`} checked={!!selected[c.id]} onChange={(e) => setSelected({ ...selected, [c.id]: e.target.checked })} /></td>
                  <td className="py-2 px-3 font-bold">{c.doctor_name}</td><td className="py-2 px-3 font-mono">{c.order_number}</td><td className="py-2 px-3 text-right font-mono">{money(c.commission_earned)}</td>
                  <td className="py-2 px-3"><button className={ghostCls} onClick={async () => { const r = await settleDoctorCommission(c.id); r.success !== false ? (say(true, 'Settled.'), loadCommissions()) : say(false, 'Failed.'); }}>Settle</button></td></tr>))}</tbody></table>
          </div>
        </div>
      )}

      {tab === 'analytics' && analytics && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <h3 className="font-bold text-base text-slate-900">Test Volume and Revenue ({analytics.from} to {analytics.to}, {analytics.total_orders} orders)</h3>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Profile</th><th className="py-2 px-3 text-right">Volume</th><th className="py-2 px-3 text-right">Gross</th><th className="py-2 px-3 text-right">Net</th><th className="py-2 px-3 text-right">Avg discount</th></tr></thead>
            <tbody className="divide-y">{analytics.profiles.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No orders in range.</td></tr>}
              {analytics.profiles.map((p) => (<tr key={p.profile_id}><td className="py-2 px-3 font-bold">{p.name} <span className="font-mono text-slate-400">{p.code}</span></td><td className="py-2 px-3 text-right">{p.volume}</td><td className="py-2 px-3 text-right font-mono">{money(p.gross)}</td><td className="py-2 px-3 text-right font-mono">{money(p.net)}</td><td className="py-2 px-3 text-right">{p.avg_discount_pct}%</td></tr>))}</tbody></table>
        </div>
      )}

      {tab === 'phc_msds' && phc && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <div className="flex justify-between items-center"><h3 className="font-bold text-base text-slate-900">PHC Readiness: {phc.readiness_pct}% ({phc.cleared} of {phc.total} cleared)</h3>
            <button className={btnCls} onClick={async () => { const r = await downloadPhcBundle(); if (!r.success) say(false, r.error); }}><Download className="w-3.5 h-3.5" /> Download PHC Audit Bundle</button></div>
          <table className="w-full text-left text-xs"><tbody className="divide-y">{phc.checks.map((c) => (<tr key={c.standard}><td className="py-2 px-3 font-bold">{c.standard}</td><td className="py-2 px-3"><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${STATUS_TONE[c.status]}`}>{c.status}</span></td><td className="py-2 px-3 text-slate-600">{c.detail}</td></tr>))}</tbody></table>
        </div>
      )}
      {sec('finance_ops') && <FinanceOps say={say} />}
      {tab === 'staff_users' && <LabUsers say={say} />}
      {tab === 'catalog' && <LabCatalog say={say} />}
      {tab === 'phc_msds' && <ComplianceHub say={say} onChange={() => getPhcReadiness().then((r) => r.success && setPhc(r.data))} />}

      {tab === 'inventory' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3"><h3 className="font-bold text-base text-slate-900">Reagent and Consumable Inventory</h3>
            <div className="flex gap-2"><button className={ghostCls} onClick={async () => { const r = await downloadPurchaseOrder(); if (!r.success) say(false, r.error); }}>Generate Vendor Purchase Order</button>
              <button className={btnCls} onClick={() => setNewItem({ unit: 'unit', quantity: 0, reorder_level: 0 })}><Plus className="w-3.5 h-3.5" /> Add item</button></div></div>
          {newItem && (
            <form onSubmit={saveItem} className="bg-slate-50 border rounded-xl p-4 grid grid-cols-1 md:grid-cols-4 gap-3">
              {[['name', 'Name'], ['sku', 'SKU'], ['lot_number', 'Lot'], ['unit', 'Unit']].map(([k, l]) => <Field key={k} label={l}><input required={k !== 'lot_number'} className={inputCls} value={newItem[k] || ''} onChange={(e) => setNewItem({ ...newItem, [k]: e.target.value })} /></Field>)}
              <Field label="Quantity"><input type="number" min="0" step="0.01" className={inputCls} value={newItem.quantity} onChange={(e) => setNewItem({ ...newItem, quantity: e.target.value })} /></Field>
              <Field label="Reorder level"><input type="number" min="0" step="0.01" className={inputCls} value={newItem.reorder_level} onChange={(e) => setNewItem({ ...newItem, reorder_level: e.target.value })} /></Field>
              <Field label="Expiry"><input type="date" className={inputCls} value={newItem.expiry_date || ''} onChange={(e) => setNewItem({ ...newItem, expiry_date: e.target.value })} /></Field>
              <Field label="Cold chain"><select className={inputCls} value={newItem.requires_cold_chain ? 'y' : 'n'} onChange={(e) => setNewItem({ ...newItem, requires_cold_chain: e.target.value === 'y' })}><option value="n">No</option><option value="y">Yes</option></select></Field>
              <div className="md:col-span-4 flex gap-2 justify-end"><button type="button" className={ghostCls} onClick={() => setNewItem(null)}>Cancel</button><button className={btnCls}><Save className="w-3.5 h-3.5" /> Save</button></div>
            </form>)}
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Item</th><th className="py-2 px-3">Lot</th><th className="py-2 px-3 text-right">On hand</th><th className="py-2 px-3 text-right">Reorder at</th><th className="py-2 px-3">Expiry</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Adjust</th></tr></thead>
            <tbody className="divide-y">{items.map((i) => (<tr key={i.id}><td className="py-2 px-3 font-bold">{i.name} {i.requires_cold_chain && <span className="text-sky-600">(cold)</span>}</td><td className="py-2 px-3 font-mono">{i.lot_number}</td>
              <td className="py-2 px-3 text-right font-mono">{i.quantity} {i.unit}</td><td className="py-2 px-3 text-right font-mono">{i.reorder_level}</td><td className="py-2 px-3">{i.expiry_date || '-'}</td>
              <td className="py-2 px-3">{i.days_to_expiry !== null && i.days_to_expiry < 0 ? <span className="inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold bg-rose-500/10 text-rose-700">Expired</span> : i.low_stock ? <span className="inline-block rounded-full px-2.5 py-0.5 text-[11px] font-semibold bg-amber-500/15 text-amber-700">Low stock</span> : i.days_to_expiry !== null && i.days_to_expiry <= 30 ? <span className="text-amber-700 font-bold">Expires in {i.days_to_expiry} d</span> : 'OK'}</td>
              <td className="py-2 px-3 flex gap-2"><input type="number" min="0.01" step="0.01" aria-label={`Quantity for ${i.name}`} className={inputCls + ' w-20'} value={qty[i.id] || ''} onChange={(e) => setQty({ ...qty, [i.id]: e.target.value })} />
                <button className={ghostCls} disabled={!qty[i.id]} onClick={() => stock('receive', i)}>Receive</button><button className={ghostCls} disabled={!qty[i.id]} onClick={() => stock('consume', i)}>Use</button></td></tr>))}</tbody></table>
        </div>
      )}

      {tab === 'incidents' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3"><h3 className="font-bold text-base text-slate-900">Incidents and CAPA ({openInc} open)</h3>
            <button className={btnCls} onClick={() => setNewInc({ severity: 'MINOR' })}><Plus className="w-3.5 h-3.5" /> Log incident</button></div>
          {newInc && (
            <form onSubmit={saveIncident} className="bg-slate-50 border rounded-xl p-4 grid grid-cols-1 md:grid-cols-3 gap-3">
              <Field label="Incident number"><input required className={inputCls} value={newInc.incident_number || ''} onChange={(e) => setNewInc({ ...newInc, incident_number: e.target.value })} /></Field>
              <Field label="Severity"><select className={inputCls} value={newInc.severity} onChange={(e) => setNewInc({ ...newInc, severity: e.target.value })}><option value="MINOR">Minor</option><option value="MODERATE">Moderate</option><option value="CRITICAL">Critical</option></select></Field>
              <Field label="Title"><input required className={inputCls} value={newInc.title || ''} onChange={(e) => setNewInc({ ...newInc, title: e.target.value })} /></Field>
              <Field label="Description"><input required className={inputCls} value={newInc.description || ''} onChange={(e) => setNewInc({ ...newInc, description: e.target.value })} /></Field>
              <Field label="Immediate action taken"><input required className={inputCls} value={newInc.immediate_action_taken || ''} onChange={(e) => setNewInc({ ...newInc, immediate_action_taken: e.target.value })} /></Field>
              <div className="flex gap-2 items-end justify-end"><button type="button" className={ghostCls} onClick={() => setNewInc(null)}>Cancel</button><button className={btnCls}><Save className="w-3.5 h-3.5" /> Save</button></div>
            </form>)}
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">No.</th><th className="py-2 px-3">Severity</th><th className="py-2 px-3">Title</th><th className="py-2 px-3">Root cause</th><th className="py-2 px-3">CAPA plan</th><th className="py-2 px-3">Status</th></tr></thead>
            <tbody className="divide-y">{incidents.map((i) => { const c = closing[i.id] || {}; return (
              <tr key={i.id}><td className="py-2 px-3 font-mono font-bold">{i.incident_number}</td><td className="py-2 px-3">{i.severity}</td><td className="py-2 px-3">{i.title}</td>
                {i.is_resolved ? (<><td className="py-2 px-3">{i.root_cause_analysis}</td><td className="py-2 px-3">{i.capa_plan}</td><td className="py-2 px-3 text-emerald-700 font-bold">Closed</td></>) : (<>
                  <td className="py-2 px-3"><input aria-label="Root cause" className={inputCls} defaultValue={i.root_cause_analysis || ''} onChange={(e) => setClosing({ ...closing, [i.id]: { ...c, rca: e.target.value } })} /></td>
                  <td className="py-2 px-3"><input aria-label="CAPA plan" className={inputCls} defaultValue={i.capa_plan || ''} onChange={(e) => setClosing({ ...closing, [i.id]: { ...c, capa: e.target.value } })} /></td>
                  <td className="py-2 px-3"><button className={btnCls} onClick={() => closeIncident(i)}>Resolve</button></td></>)}</tr>); })}</tbody></table>
        </div>
      )}

      {tab === 'discount_policy' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <h3 className="font-bold text-base text-slate-900">Discount Limits and Pricing Policy</h3>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Profile</th><th className="py-2 px-3 text-right">Fee</th><th className="py-2 px-3 text-center">Max discount %</th><th className="py-2 px-3 text-center">Lock</th></tr></thead>
            <tbody className="divide-y">{profiles.map((p) => (<tr key={p.id}><td className="py-2 px-3 font-bold">{p.name}</td><td className="py-2 px-3 text-right font-mono">{money(p.standard_price)}</td>
              <td className="py-2 px-3 text-center"><input type="number" min="0" max="100" aria-label={`Max discount for ${p.name}`} className="w-16 px-2 py-1 text-center border border-sky-300 rounded font-mono text-xs" value={policy[p.id] ?? ''} onChange={(e) => setPolicy({ ...policy, [p.id]: e.target.value })} /></td>
              <td className="py-2 px-3 text-center"><button className={btnCls + ' mx-auto'} onClick={() => lockCeiling(p)}><Save className="w-3.5 h-3.5" /> Lock</button></td></tr>))}</tbody></table>
        </div>
      )}
    </div>
  );
}
