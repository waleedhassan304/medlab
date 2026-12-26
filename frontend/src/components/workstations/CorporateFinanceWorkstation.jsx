import React, { useState, useEffect, useCallback } from 'react';
import FinanceOps from './FinanceOps';
import FinanceAnalytics, { DuesPanel } from './FinanceAnalytics';
import TestProfit from './TestProfit';
import { useSideNav } from '../SideNav';
import { Building, FileText, CheckCircle2, AlertTriangle, Download, Plus } from 'lucide-react';
import {
  getB2bClients, saveB2bClient, getB2bOverview, getB2bClaims, createB2bClaim, b2bClaimAction, generateB2bInvoice,
  downloadB2bInvoicePdf, downloadB2bClaims, recordB2bPayment
} from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value }) => (<div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className="text-xl font-bold mt-1 text-slate-900">{value}</div></div>);
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const TONE = { DRAFT: 'bg-slate-100 text-slate-700', SUBMITTED: 'bg-sky-100 text-sky-800', APPROVED: 'bg-emerald-100 text-emerald-800', REJECTED: 'bg-rose-100 text-rose-800', PAID: 'bg-purple-100 text-purple-800' };

export default function CorporateFinanceWorkstation() {
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 8000); };
  const [clients, setClients] = useState([]);
  const [overview, setOverview] = useState(null);
  const [clientId, setClientId] = useState('');
  const [period, setPeriod] = useState(new Date().toISOString().slice(0, 7));
  const [status, setStatus] = useState('');
  const [claims, setClaims] = useState([]);
  const [newClaim, setNewClaim] = useState({ order_number: '', employee_ref: '', preauth_ref: '' });
  const [clientForm, setClientForm] = useState(null);
  const [invoice, setInvoice] = useState(null);
  const [pay, setPay] = useState({ amount: '', reference: '' });
  const [reason, setReason] = useState({});

  const loadClients = useCallback(async () => { const c = await getB2bClients(); setClients(c); if (!clientId && c[0]) setClientId(String(c[0].id)); const o = await getB2bOverview(); if (o.success) setOverview(o.data); }, [clientId]);
  const loadClaims = useCallback(async () => {
    const params = { period }; if (clientId) params.client = clientId; if (status) params.status = status;
    const r = await getB2bClaims(params);
    r.success ? setClaims(r.data) : say(false, r.error);
  }, [clientId, period, status]);
  useEffect(() => { loadClients(); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { loadClaims(); }, [loadClaims]);

  const refresh = () => { loadClients(); loadClaims(); };
  const act = async (c, name) => {
    const r = await b2bClaimAction(c.id, name, { reason: reason[c.id] || '' });
    r.success ? (say(true, `${c.invoice_number}: ${name} done.`), refresh()) : say(false, r.error);
  };
  const addClaim = async (e) => {
    e.preventDefault();
    const r = await createB2bClaim({ ...newClaim, client: clientId });
    r.success ? (say(true, 'Claim created.'), setNewClaim({ order_number: '', employee_ref: '', preauth_ref: '' }), refresh()) : say(false, r.error);
  };
  const saveClient = async (e) => {
    e.preventDefault();
    const r = await saveB2bClient({ name: clientForm.name, client_type: clientForm.client_type || 'CORPORATE', contract_discount_pct: clientForm.contract_discount_pct || 0, credit_limit: clientForm.credit_limit || 0, contact_email: clientForm.contact_email || '', is_active: clientForm.is_active !== false }, clientForm.id);
    r.success ? (say(true, 'Client saved.'), setClientForm(null), loadClients()) : say(false, r.error);
  };
  const preview = async () => { const r = await generateB2bInvoice(clientId, period); r.success ? setInvoice(r.data) : say(false, r.error); };
  const takePayment = async () => {
    const r = await recordB2bPayment(clientId, pay.amount, pay.reference);
    r.success ? (say(true, `Payment applied. Remaining approved outstanding ${money(r.data.remaining_outstanding)}.`), setPay({ amount: '', reference: '' }), refresh()) : say(false, r.error);
  };
  const [tab, setTab] = useState('trends');
  useSideNav('main', [{ id: 'trends', label: 'Trends and daybook' }, { id: 'profit', label: 'Test profit' }, { id: 'dues', label: 'Patient dues' },
    { id: 'b2b', label: 'Corporate billing' }, { id: 'ops', label: 'Expenses, refunds and agents' }], tab, (id) => setTab(id));
  const selected = clients.find((c) => String(c.id) === String(clientId));

  return (
    <div className="space-y-4">
      {notice && (<div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>{notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}
      {tab === 'trends' && <FinanceAnalytics say={say} />}
      {tab === 'profit' && <TestProfit say={say} />}
      {tab === 'dues' && <DuesPanel say={say} />}
      {tab === 'b2b' && (<div className="space-y-4">
      {overview && <div className="grid grid-cols-2 md:grid-cols-4 gap-4"><Card label="Active clients" value={overview.active_clients} /><Card label="Outstanding claims" value={money(overview.outstanding_total)} />
        {Object.entries(overview.by_status).filter(([k]) => k).map(([k, v]) => <Card key={k} label={k} value={v} />)}</div>}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
        <div className="flex flex-wrap items-end gap-3">
          <Field label="Client"><select className={inputCls + ' w-56'} value={clientId} onChange={(e) => setClientId(e.target.value)}>{clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
          <Field label="Period"><input type="month" className={inputCls} value={period} onChange={(e) => setPeriod(e.target.value)} /></Field>
          <Field label="Status"><select className={inputCls} value={status} onChange={(e) => setStatus(e.target.value)}><option value="">All</option>{Object.keys(TONE).map((s) => <option key={s} value={s}>{s}</option>)}</select></Field>
          <button className={ghostCls} onClick={() => setClientForm({})}><Plus className="inline w-3.5 h-3.5 mr-1" />New client</button>
          {selected && <button className={ghostCls} onClick={() => setClientForm(selected)}>Edit client</button>}
        </div>
        {selected && <div className="text-xs text-slate-600">Contract discount {selected.contract_discount_pct}%. Credit limit {money(selected.credit_limit)}. Outstanding {money(selected.outstanding)}.</div>}
        {clientForm && (
          <form onSubmit={saveClient} className="grid grid-cols-2 md:grid-cols-5 gap-3 bg-slate-50 border rounded-xl p-4">
            <Field label="Name"><input required className={inputCls} value={clientForm.name || ''} onChange={(e) => setClientForm({ ...clientForm, name: e.target.value })} /></Field>
            <Field label="Type"><select className={inputCls} value={clientForm.client_type || 'CORPORATE'} onChange={(e) => setClientForm({ ...clientForm, client_type: e.target.value })}><option value="CORPORATE">Corporate</option><option value="INSURANCE">Insurance</option></select></Field>
            <Field label="Contract discount %"><input type="number" min="0" max="100" step="0.01" className={inputCls} value={clientForm.contract_discount_pct ?? ''} onChange={(e) => setClientForm({ ...clientForm, contract_discount_pct: e.target.value })} /></Field>
            <Field label="Credit limit (PKR)"><input type="number" min="0" className={inputCls} value={clientForm.credit_limit ?? ''} onChange={(e) => setClientForm({ ...clientForm, credit_limit: e.target.value })} /></Field>
            <Field label="Contact email"><input type="email" className={inputCls} value={clientForm.contact_email || ''} onChange={(e) => setClientForm({ ...clientForm, contact_email: e.target.value })} /></Field>
            <div className="col-span-full flex gap-2 justify-end"><button type="button" className={ghostCls} onClick={() => setClientForm(null)}>Cancel</button><button className={btnCls}>Save client</button></div>
          </form>)}
      </div>

      <form onSubmit={addClaim} className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
        <Field label="Order number"><input required className={inputCls} value={newClaim.order_number} onChange={(e) => setNewClaim({ ...newClaim, order_number: e.target.value })} /></Field>
        <Field label="Employee or member ID"><input required className={inputCls} value={newClaim.employee_ref} onChange={(e) => setNewClaim({ ...newClaim, employee_ref: e.target.value })} /></Field>
        <Field label="Pre-authorization no."><input className={inputCls} value={newClaim.preauth_ref} onChange={(e) => setNewClaim({ ...newClaim, preauth_ref: e.target.value })} /></Field>
        <button className={btnCls} disabled={!clientId}><Plus className="w-3.5 h-3.5" /> Create claim</button>
      </form>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Employee</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Order</th><th className="py-2 px-3 text-right">Amount</th><th className="py-2 px-3">Pre-auth</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Action</th></tr></thead>
          <tbody className="divide-y">{claims.length === 0 && <tr><td colSpan={7} className="py-4 text-center text-slate-400">No claims for this selection.</td></tr>}
            {claims.map((c) => (<tr key={c.id}><td className="py-2 px-3 font-mono">{c.employee_ref}</td><td className="py-2 px-3 font-bold">{c.patient}</td><td className="py-2 px-3 font-mono">{c.order_number}</td><td className="py-2 px-3 text-right font-mono">{money(c.net)}</td><td className="py-2 px-3 font-mono">{c.preauth_ref || '-'}</td>
              <td className="py-2 px-3"><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${TONE[c.status]}`}>{c.status}</span></td>
              <td className="py-2 px-3 flex gap-2 items-center">
                {c.status === 'DRAFT' && <button className={ghostCls} onClick={() => act(c, 'submit')}>Submit</button>}
                {c.status === 'SUBMITTED' && (<><button className={btnCls} onClick={() => act(c, 'approve')}>Approve</button>
                  <input aria-label="Rejection reason" placeholder="Reason" className={inputCls + ' w-28'} value={reason[c.id] || ''} onChange={(e) => setReason({ ...reason, [c.id]: e.target.value })} /><button className={ghostCls} onClick={() => act(c, 'reject')}>Reject</button></>)}
                {c.status === 'REJECTED' && <button className={ghostCls} onClick={() => act(c, 'resubmit')}>Resubmit</button>}</td></tr>))}</tbody></table>
      </div>

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
        <h3 className="font-bold text-sm flex items-center gap-2"><FileText className="w-4 h-4" /> Consolidated invoice and payments</h3>
        <div className="flex flex-wrap gap-2">
          <button className={ghostCls} disabled={!clientId} onClick={preview}>Preview invoice for {period}</button>
          <button className={ghostCls} disabled={!clientId} onClick={async () => { const r = await downloadB2bInvoicePdf(clientId, period); if (!r.success) say(false, r.error); }}><Download className="inline w-3.5 h-3.5 mr-1" />Invoice PDF</button>
          <button className={ghostCls} onClick={async () => { const r = await downloadB2bClaims(clientId, period); if (!r.success) say(false, r.error); }}><Download className="inline w-3.5 h-3.5 mr-1" />Claims CSV</button>
        </div>
        {invoice && <div className="text-xs bg-slate-50 rounded-lg p-3">{invoice.employees} employees, {invoice.claims} approved claims. Gross {money(invoice.gross)}. Contract discount ({invoice.discount_pct}%) -{money(invoice.contract_discount)}. <b>Net {money(invoice.net)}</b>.</div>}
        <div className="flex flex-wrap items-end gap-3">
          <Field label="Payment received (PKR)"><input type="number" min="1" className={inputCls} value={pay.amount} onChange={(e) => setPay({ ...pay, amount: e.target.value })} /></Field>
          <Field label="Bank or cheque reference"><input className={inputCls} value={pay.reference} onChange={(e) => setPay({ ...pay, reference: e.target.value })} /></Field>
          <button className={btnCls} disabled={!pay.amount || !pay.reference || !clientId} onClick={takePayment}>Record payment</button>
        </div>
        <p className="text-xs text-slate-500">Payments are applied to approved claims, oldest first. No bank or insurer connection: amounts and references are entered by hand.</p>
      </div>
      </div>)}
      {tab === 'ops' && <FinanceOps say={say} b2b />}
    </div>
  );
}
