import { useSideNav } from '../SideNav';
﻿import React, { useState, useEffect, useCallback } from 'react';
import { CheckCircle2, AlertTriangle, Printer, Save } from 'lucide-react';
import {
  getDeskDashboard, getCollectionQueue, collectSpecimenAtDesk, getReceipt, getReadyReports, logReportPickup,
  getDuesLedger, collectPatientDues, getReconciliation, closeCashDay, getHomeVisits, assignHomeVisit
} from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-purple-500';
const btnCls = 'px-3 py-1.5 bg-purple-600 hover:bg-purple-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value, tone = 'text-slate-900' }) => (
  <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className={`text-xl font-bold mt-1 ${tone}`}>{value}</div></div>
);
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const NOTES = [5000, 1000, 500, 100, 50, 20, 10];
const METHODS = [['CASH', 'Cash'], ['CARD', 'Card (terminal)'], ['JAZZCASH', 'JazzCash'], ['EASYPAISA', 'EasyPaisa'], ['BANK_TRANSFER', 'Bank transfer']];
const today = () => new Date().toISOString().slice(0, 10);

export default function FrontDeskDesk() {
  const [tab, setTab] = useState('dashboard');
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 7000); };
  const [dash, setDash] = useState(null);
  const [queue, setQueue] = useState(null);
  const [verified, setVerified] = useState({});
  const [reports, setReports] = useState([]);
  const [q, setQ] = useState('');
  const [pick, setPick] = useState({});
  const [dues, setDues] = useState(null);
  const [lines, setLines] = useState({});
  const [receipt, setReceipt] = useState(null);
  const [rec, setRec] = useState(null);
  const [home, setHome] = useState(null);
  const [counts, setCounts] = useState({});
  const [coins, setCoins] = useState('');
  const [bag, setBag] = useState('');
  const [recNotes, setRecNotes] = useState('');

  const loadQueue = useCallback(async () => { const r = await getCollectionQueue(); r.success ? setQueue(r.data) : say(false, r.error); }, []);
  const loadReports = useCallback(async (term = q) => { const r = await getReadyReports(term); r.success ? setReports(r.data) : say(false, r.error); }, [q]);
  const loadDues = useCallback(async () => { const r = await getDuesLedger(); r.success ? setDues(r.data) : say(false, r.error); }, []);
  const loadRec = useCallback(async () => { const r = await getReconciliation(today()); r.success ? setRec(r.data) : say(false, r.error); }, []);

  useEffect(() => {
    if (tab === 'dashboard') getDeskDashboard().then((r) => (r.success ? setDash(r.data) : say(false, r.error)));
    if (tab === 'collection') loadQueue();
    if (tab === 'pickup') loadReports('');
    if (tab === 'home') getHomeVisits().then((r) => (r.success ? setHome(r.data) : say(false, r.error)));
    if (tab === 'dues') loadDues();
    if (tab === 'cash') loadRec();
  }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  const collect = async (row) => {
    const r = await collectSpecimenAtDesk(row.specimen_id, { identity_verified: !!verified[row.specimen_id] });
    r.success ? (say(true, `${row.barcode} collected.`), loadQueue()) : say(false, r.error);
  };
  const doPickup = async (row) => {
    const p = pick[row.order_id] || {};
    const r = await logReportPickup(row.order_id, { recipient_type: p.recipient_type || 'SELF', recipient_name: p.recipient_name || '', id_method: p.id_method || 'CNIC', reprint: row.picked_up });
    r.success ? (say(true, `Handover logged for ${row.order_number}.`), loadReports()) : say(false, r.error);
  };
  const lineOf = (pid) => lines[pid] || { method: 'CASH', amount: '', reference: '' };
  const takeDues = async (p) => {
    const l = lineOf(p.patient_id);
    const r = await collectPatientDues(p.patient_id, [{ method: l.method, amount: l.amount, reference: l.reference }]);
    r.success ? (say(true, `Collected. Remaining dues PKR ${r.data.remaining_dues}.`), setLines({ ...lines, [p.patient_id]: undefined }), loadDues()) : say(false, r.error);
  };
  const showReceipt = async (invoiceId) => { const r = await getReceipt(invoiceId); r.success ? setReceipt(r.data) : say(false, r.error); };
  const counted = NOTES.reduce((s, n) => s + n * (Number(counts[n]) || 0), 0) + (Number(coins) || 0);
  const variance = rec ? counted - rec.expected_cash : 0;
  const closeDay = async () => {
    const denominations = { ...Object.fromEntries(NOTES.filter((n) => counts[n]).map((n) => [String(n), Number(counts[n])])), ...(coins ? { coins: Number(coins) } : {}) };
    const r = await closeCashDay({ date: today(), denominations, bag_number: bag, notes: recNotes });
    r.success ? (say(true, r.data.incident_number ? `Drawer closed with variance. Incident ${r.data.incident_number} raised.` : 'Drawer closed and locked.'), loadRec()) : say(false, r.error);
  };

  const tabs = [['dashboard', 'Page 28: Overview'], ['collection', 'Page 34: Collection Room'], ['home', 'Page 34: Home Visits'], ['pickup', 'Page 35: Report Pickup'], ['dues', 'Pages 33 and 36: Dues & Receipts'], ['cash', 'Page 37: Cash Close']];
  const hosted = useSideNav('desk', tabs.map(([id, label]) => ({ id, label })), tab, (id) => setTab(id), 'queue');

  return (
    <div className="space-y-4">
      <div className={hosted ? 'hidden' : "flex flex-wrap gap-2"}>
        {tabs.map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} className={`px-3 py-1.5 rounded-lg text-xs font-bold ${tab === id ? 'bg-purple-700 text-white' : 'bg-white border border-slate-200 text-slate-700'}`}>{label}</button>
        ))}
      </div>
      {notice && (
        <div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>
          {notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span>
        </div>
      )}

      {tab === 'dashboard' && dash && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card label="Orders today" value={dash.orders_today} /><Card label="New patients today" value={dash.patients_registered_today} />
          <Card label="Collected today" value={money(dash.collected_today)} /><Card label="Open dues" value={money(dash.open_dues)} tone={dash.open_dues ? 'text-amber-700' : undefined} />
          <Card label="Waiting for blood draw" value={dash.waiting_for_draw} /><Card label="Reports ready for pickup" value={dash.reports_ready_for_pickup} />
          {Object.entries(dash.by_method).map(([m, v]) => <Card key={m} label={m} value={money(v)} />)}
        </div>
      )}

      {tab === 'collection' && queue && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <div className="text-xs text-slate-600">Collected today: <b>{queue.collected_today}</b>. Average wait: <b>{queue.average_wait_minutes ?? '-'} min</b>.</div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Token</th><th className="py-2 px-3">Priority</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Tests</th><th className="py-2 px-3">Barcode</th><th className="py-2 px-3">Phlebotomist</th><th className="py-2 px-3">Wait</th><th className="py-2 px-3">Collect</th></tr></thead>
            <tbody className="divide-y">{queue.waiting.length === 0 && <tr><td colSpan={7} className="py-4 text-center text-slate-400">Nobody waiting.</td></tr>}
              {queue.waiting.map((r) => (<tr key={r.specimen_id}><td className="py-2 px-3 font-mono font-black text-purple-700">{r.token}</td><td className="py-2 px-3 font-bold">{r.priority}</td><td className="py-2 px-3">{r.patient} <span className="text-slate-400">{r.age}/{r.sex}</span></td><td className="py-2 px-3">{r.tests.join(', ')}</td><td className="py-2 px-3 font-mono">{r.barcode}</td><td className="py-2 px-3">{r.assigned_phlebotomist || 'Unassigned'}{r.mine && <b className="text-emerald-700"> (you)</b>}</td><td className="py-2 px-3">{r.wait_minutes} min</td>
                <td className="py-2 px-3 flex gap-2 items-center"><label className="flex items-center gap-1"><input type="checkbox" checked={!!verified[r.specimen_id]} onChange={(e) => setVerified({ ...verified, [r.specimen_id]: e.target.checked })} /> Name and DOB confirmed</label>
                  <button className={btnCls} disabled={!verified[r.specimen_id]} onClick={() => collect(r)}>Mark collected</button></td></tr>))}</tbody></table>
        </div>
      )}

      {tab === 'home' && home && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Slot</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Address</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Phlebotomist</th></tr></thead>
            <tbody className="divide-y">{home.visits.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No home visits booked.</td></tr>}
              {home.visits.map((v) => (<tr key={v.id}><td className="py-2 px-3">{new Date(v.slot).toLocaleString()}</td><td className="py-2 px-3 font-bold">{v.patient} <span className="font-mono text-slate-400">{v.phone}</span></td><td className="py-2 px-3">{v.address}</td><td className="py-2 px-3">{v.status}</td>
                <td className="py-2 px-3">{['REQUESTED', 'ASSIGNED'].includes(v.status) ? (<select aria-label={`Assign visit ${v.id}`} className={inputCls} value={v.phlebotomist_id || ''} onChange={async (e) => { const r = await assignHomeVisit(v.id, e.target.value); if (r.success) { say(true, 'Phlebotomist assigned.'); const h = await getHomeVisits(); if (h.success) setHome(h.data); } else say(false, r.error); }}><option value="">Assign...</option>{home.phlebotomists.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}</select>) : (v.phlebotomist || '-')}</td></tr>))}</tbody></table>
        </div>
      )}
      {tab === 'pickup' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <div className="flex gap-2 items-end"><Field label="Search name, MR number or order"><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && loadReports(q)} /></Field><button className={btnCls} onClick={() => loadReports(q)}>Search</button></div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Order</th><th className="py-2 px-3">Tests</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Handover</th></tr></thead>
            <tbody className="divide-y">{reports.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No released reports.</td></tr>}
              {reports.map((r) => { const p = pick[r.order_id] || {}; return (
                <tr key={r.order_id}><td className="py-2 px-3 font-bold">{r.patient} <span className="font-mono text-slate-400">{r.mr_number}</span></td><td className="py-2 px-3 font-mono">{r.order_number}</td><td className="py-2 px-3">{r.tests.join(', ')}</td>
                  <td className="py-2 px-3">{r.held_for_payment ? <b className="text-rose-700">Held: dues {money(r.dues)}</b> : r.picked_up ? <span className="text-emerald-700 font-bold">Handed over</span> : <span className="text-purple-700 font-bold">Ready</span>}</td>
                  <td className="py-2 px-3">{r.held_for_payment ? <span className="text-slate-400">Collect dues first</span> : (
                    <div className="flex flex-wrap gap-2 items-center">
                      <select aria-label="Recipient" className={inputCls + ' w-28'} value={p.recipient_type || 'SELF'} onChange={(e) => setPick({ ...pick, [r.order_id]: { ...p, recipient_type: e.target.value } })}><option value="SELF">Patient</option><option value="FAMILY">Family member</option></select>
                      {(p.recipient_type === 'FAMILY') && <input aria-label="Recipient name" placeholder="Name" className={inputCls + ' w-32'} value={p.recipient_name || ''} onChange={(e) => setPick({ ...pick, [r.order_id]: { ...p, recipient_name: e.target.value } })} />}
                      <select aria-label="Identity checked" className={inputCls + ' w-24'} value={p.id_method || 'CNIC'} onChange={(e) => setPick({ ...pick, [r.order_id]: { ...p, id_method: e.target.value } })}><option value="CNIC">CNIC seen</option><option value="DOB">DOB confirmed</option></select>
                      <button className={btnCls} onClick={() => doPickup(r)}>{r.picked_up ? 'Log reprint' : 'Log handover'}</button></div>)}</td></tr>); })}</tbody></table>
        </div>
      )}

      {tab === 'dues' && dues && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <div className="text-xs text-slate-600">Total receivables {money(dues.total_receivables)} across {dues.accounts} accounts.</div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Invoices</th><th className="py-2 px-3 text-right">Dues</th><th className="py-2 px-3">Collect</th></tr></thead>
            <tbody className="divide-y">{dues.patients.length === 0 && <tr><td colSpan={4} className="py-4 text-center text-slate-400">No outstanding dues.</td></tr>}
              {dues.patients.map((p) => { const l = lineOf(p.patient_id); const set = (patch) => setLines({ ...lines, [p.patient_id]: { ...l, ...patch } }); return (
                <tr key={p.patient_id}><td className="py-2 px-3 font-bold">{p.name} <span className="font-mono text-slate-400">{p.mr_number}</span></td>
                  <td className="py-2 px-3">{p.invoices.map((i) => <button key={i.id} className="mr-1 underline text-purple-700" onClick={() => showReceipt(i.id)}>{i.invoice_number}</button>)}</td>
                  <td className="py-2 px-3 text-right font-mono">{money(p.total_dues)}</td>
                  <td className="py-2 px-3 flex flex-wrap gap-2"><select aria-label="Method" className={inputCls + ' w-32'} value={l.method} onChange={(e) => set({ method: e.target.value })}>{METHODS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
                    <input type="number" min="1" max={p.total_dues} aria-label={`Amount from ${p.name}`} className={inputCls + ' w-24'} value={l.amount} onChange={(e) => set({ amount: e.target.value })} />
                    {l.method !== 'CASH' && <input aria-label="Reference" placeholder="Terminal or wallet reference" className={inputCls + ' w-44'} value={l.reference} onChange={(e) => set({ reference: e.target.value })} />}
                    <button className={btnCls} disabled={!l.amount} onClick={() => takeDues(p)}>Record payment</button></td></tr>); })}</tbody></table>
          <p className="text-xs text-slate-500">Card and wallet payments are keyed in after the terminal or wallet confirms. No gateway is connected.</p>
        </div>
      )}

      {receipt && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50 print:static print:bg-transparent" role="dialog" aria-label="Receipt">
          <div className="bg-white rounded-xl p-6 w-96 max-h-[90vh] overflow-auto font-mono text-xs space-y-1">
            <div className="text-center font-bold">{receipt.branch.name}</div><div className="text-center">{receipt.branch.address} {receipt.branch.phone}</div>
            <div>Invoice {receipt.invoice_number}</div><div>Order {receipt.order_number} | Token <b>{receipt.token}</b></div><div>{receipt.patient.name} ({receipt.patient.mr_number})</div>
            <hr />{(receipt.items || []).map((i, n) => <div key={n} className="flex justify-between"><span>{i.name || i.profile_name || i.code}</span><span>{money(i.net_price ?? i.net_fee ?? i.price)}</span></div>)}
            <hr /><div className="flex justify-between"><span>Gross</span><span>{money(receipt.gross)}</span></div><div className="flex justify-between"><span>Discount</span><span>{money(receipt.discount)}</span></div>
            <div className="flex justify-between font-bold"><span>Net</span><span>{money(receipt.net)}</span></div><div className="flex justify-between"><span>Paid</span><span>{money(receipt.paid)}</span></div><div className="flex justify-between"><span>Dues</span><span>{money(receipt.dues)}</span></div>
            {receipt.payments.map((p, n) => <div key={n} className="flex justify-between"><span>{p.method}</span><span>{money(p.amount)}</span></div>)}
            <div className="flex gap-2 pt-3 print:hidden"><button className={btnCls} onClick={() => window.print()}><Printer className="w-3.5 h-3.5" /> Print</button><button className={ghostCls} onClick={() => setReceipt(null)}>Close</button></div>
          </div>
        </div>
      )}

      {tab === 'cash' && rec && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4"><Card label="Expected cash in drawer" value={money(rec.expected_cash)} /><Card label="Total collected" value={money(rec.total_collected)} />
            {Object.entries(rec.by_method).map(([m, v]) => <Card key={m} label={m} value={money(v)} />)}</div>
          {rec.close ? <div className="p-3 rounded-lg bg-slate-50 border text-xs">Drawer closed. Counted {money(rec.close.counted_amount)}, variance {money(rec.close.variance)}. Locked.</div> : (<>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-3">{NOTES.map((n) => (
              <Field key={n} label={`PKR ${n.toLocaleString()} notes`}><input type="number" min="0" step="1" className={inputCls} value={counts[n] || ''} onChange={(e) => setCounts({ ...counts, [n]: e.target.value })} /></Field>))}
              <Field label="Coins (PKR total)"><input type="number" min="0" className={inputCls} value={coins} onChange={(e) => setCoins(e.target.value)} /></Field></div>
            <div className="text-sm font-bold">Counted {money(counted)}. Variance <span className={variance === 0 ? 'text-emerald-700' : 'text-rose-700'}>{money(variance)}</span></div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 items-end"><Field label={`Seal bag number (BAG-${rec.branch}-<n>)`}><input className={inputCls} value={bag} onChange={(e) => setBag(e.target.value)} /></Field>
              <Field label="Notes (reason if variance)"><input className={inputCls} maxLength={200} value={recNotes} onChange={(e) => setRecNotes(e.target.value)} /></Field>
              <button className={btnCls} disabled={!bag || counted === 0} onClick={closeDay}><Save className="w-3.5 h-3.5" /> Finalize and lock drawer</button></div>
          </>)}
        </div>
      )}
    </div>
  );
}
