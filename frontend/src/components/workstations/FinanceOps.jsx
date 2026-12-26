import React, { useState, useEffect, useCallback } from 'react';
import { getExpenses, createExpense, deleteExpense, getExpenseSummary, findInvoice, refundInvoice, getAgents, saveAgent, getAgentEntries, settleAgent, getB2bClients, importRemittance } from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const box = 'bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3';
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const CATS = [['RENT', 'Rent'], ['SALARIES', 'Salaries'], ['UTILITIES', 'Utilities'], ['REAGENTS', 'Reagents and consumables'], ['EQUIPMENT', 'Equipment and maintenance'], ['MARKETING', 'Marketing'], ['OTHER', 'Other']];
const today = () => new Date().toISOString().slice(0, 10);

export default function FinanceOps({ say, b2b }) {
  const [exp, setExp] = useState([]);
  const [sum, setSum] = useState(null);
  const [e, setE] = useState({ category: 'RENT', description: '', amount: '', spent_on: today() });
  const [num, setNum] = useState('');
  const [inv, setInv] = useState(null);
  const [rf, setRf] = useState({ amount: '', reason: '', cancel_order: false });
  const [agents, setAgents] = useState([]);
  const [a, setA] = useState({ name: '', phone: '', percentage_rate: '' });
  const [entries, setEntries] = useState(null);
  const [clients, setClients] = useState([]);
  const [client, setClient] = useState('');
  const [report, setReport] = useState(null);
  const load = useCallback(() => { getExpenses().then(setExp); getExpenseSummary().then((r) => r.success && setSum(r.data)); getAgents().then(setAgents); }, []);
  useEffect(() => { load(); if (b2b) getB2bClients().then(setClients); }, [load, b2b]);
  const addExpense = async (ev) => { ev.preventDefault(); const r = await createExpense(e); r.success ? (say(true, 'Expense recorded.'), setE({ ...e, description: '', amount: '' }), load()) : say(false, r.error); };
  const removeExpense = async (x) => { if (!window.confirm(`Delete the expense "${x.description}" (${money(x.amount)})?`)) return; const r = await deleteExpense(x.id); r.success ? (say(true, 'Expense deleted.'), load()) : say(false, r.error); };
  const lookup = async (ev) => { ev.preventDefault(); const r = await findInvoice(num.trim()); setInv(r); if (!r) say(false, 'No invoice with that number in your branch.'); };
  const refund = async (ev) => {
    ev.preventDefault();
    if (!window.confirm(`Refund PKR ${rf.amount} on ${inv.invoice_number}? This reduces the bill and cannot be undone.`)) return;
    const r = await refundInvoice(inv.id, rf);
    if (r.success) { say(true, `Refunded ${money(r.data.refunded)}.`); setInv(null); setNum(''); setRf({ amount: '', reason: '', cancel_order: false }); } else say(false, r.error);
  };
  const addAgent = async (ev) => { ev.preventDefault(); const r = await saveAgent(a); r.success ? (say(true, 'Agent saved.'), setA({ name: '', phone: '', percentage_rate: '' }), load()) : say(false, r.error); };
  const settle = async (ag) => { const ref = window.prompt(`Payment reference for ${ag.name} (${money(ag.unsettled)}):`); if (!ref) return; const r = await settleAgent(ag.id, ref); r.success ? (say(true, `Settled ${money(r.data.total)}.`), load()) : say(false, r.error); };
  const upload = async (ev) => {
    const f = ev.target.files[0]; ev.target.value = '';
    if (!f || !client) { say(false, 'Pick the client first, then the CSV file.'); return; }
    const r = await importRemittance(client, f);
    if (r.success || (r.data && r.data.failed)) setReport(r.data); else say(false, r.error);
  };
  return (
    <div className="space-y-4">
      <div className={box}><h3 className="font-bold text-base">Expenses {sum && <span className="text-slate-500 font-normal text-xs"> total {money(sum.total)}</span>}</h3>
        <form onSubmit={addExpense} className="grid grid-cols-1 md:grid-cols-5 gap-2 items-end">
          <Field label="Category"><select className={inputCls} value={e.category} onChange={(x) => setE({ ...e, category: x.target.value })}>{CATS.map(([c, l]) => <option key={c} value={c}>{l}</option>)}</select></Field>
          <Field label="Description"><input required className={inputCls} value={e.description} onChange={(x) => setE({ ...e, description: x.target.value })} /></Field>
          <Field label="Amount (PKR)"><input required type="number" min="1" step="0.01" className={inputCls} value={e.amount} onChange={(x) => setE({ ...e, amount: x.target.value })} /></Field>
          <Field label="Date"><input required type="date" className={inputCls} value={e.spent_on} onChange={(x) => setE({ ...e, spent_on: x.target.value })} /></Field>
          <button className={btnCls}>Add expense</button>
        </form>
        <table className="w-full text-left text-xs"><tbody className="divide-y">{exp.length === 0 && <tr><td className="py-3 text-slate-400">No expenses recorded.</td></tr>}{exp.slice(0, 15).map((x) => (<tr key={x.id}><td className="py-2 px-3">{x.spent_on}</td><td className="py-2 px-3">{(CATS.find(([c]) => c === x.category) || [])[1]}</td><td className="py-2 px-3">{x.description}</td><td className="py-2 px-3 text-right font-mono">{money(x.amount)}</td><td className="py-2 px-3 text-right"><button className="text-rose-700 font-semibold underline" onClick={() => removeExpense(x)}>Delete</button></td></tr>))}</tbody></table></div>

      <div className={box}><h3 className="font-bold text-base">Refund</h3>
        <form onSubmit={lookup} className="flex gap-2 items-end max-w-md"><Field label="Invoice number"><input required className={inputCls} value={num} onChange={(x) => setNum(x.target.value)} /></Field><button className={btnCls}>Find</button></form>
        {inv && (<form onSubmit={refund} className="space-y-2 border-t pt-3">
          <div className="text-xs">{inv.invoice_number}: net {money(inv.net_amount)}, paid {money(inv.paid_amount)}, dues {money(inv.dues_amount)}</div>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-2 items-end">
            <Field label="Refund amount"><input required type="number" min="1" max={inv.paid_amount} step="0.01" className={inputCls} value={rf.amount} onChange={(x) => setRf({ ...rf, amount: x.target.value })} /></Field>
            <Field label="Reason (5+ characters)"><input required minLength={5} className={inputCls} value={rf.reason} onChange={(x) => setRf({ ...rf, reason: x.target.value })} /></Field>
            <label className="text-xs font-semibold text-slate-600 flex items-center gap-2"><input type="checkbox" checked={rf.cancel_order} onChange={(x) => setRf({ ...rf, cancel_order: x.target.checked })} /> Cancel the order</label>
            <button className="px-3 py-1.5 bg-rose-600 text-white rounded-lg text-xs font-semibold">Refund</button>
          </div></form>)}
        <p className="text-xs text-slate-500">The refund is a negative payment on the invoice, so the cash close and reconciliation include it. The bill is reduced by the same amount. Money is handed back by you; nothing is sent to a bank or card network.</p></div>

      <div className={box}><h3 className="font-bold text-base">Commission agents</h3>
        <form onSubmit={addAgent} className="grid grid-cols-1 md:grid-cols-4 gap-2 items-end">
          <Field label="Name"><input required className={inputCls} value={a.name} onChange={(x) => setA({ ...a, name: x.target.value })} /></Field>
          <Field label="Phone"><input className={inputCls} value={a.phone} onChange={(x) => setA({ ...a, phone: x.target.value })} /></Field>
          <Field label="Rate (% of net bill)"><input required type="number" min="0.01" max="100" step="0.01" className={inputCls} value={a.percentage_rate} onChange={(x) => setA({ ...a, percentage_rate: x.target.value })} /></Field>
          <button className={btnCls}>Add agent</button>
        </form>
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b font-semibold"><tr><th className="py-2 px-3">Agent</th><th className="py-2 px-3">Rate</th><th className="py-2 px-3">Earned</th><th className="py-2 px-3">Unpaid</th><th className="py-2 px-3">Actions</th></tr></thead>
          <tbody className="divide-y">{agents.length === 0 && <tr><td colSpan="5" className="py-3 text-slate-400">No agents yet.</td></tr>}{agents.map((g) => (<tr key={g.id}><td className="py-2 px-3 font-bold">{g.name}</td><td className="py-2 px-3">{g.percentage_rate}%</td><td className="py-2 px-3">{money(g.earned)}</td><td className="py-2 px-3">{money(g.unsettled)}</td>
            <td className="py-2 px-3 flex gap-2"><button className="px-2 py-1 bg-slate-100 rounded text-xs font-semibold" onClick={async () => { const r = await getAgentEntries(g.id); setEntries({ agent: g.name, rows: r.success ? r.data : [] }); }}>Orders</button><button className={btnCls} disabled={!g.unsettled} onClick={() => settle(g)}>Settle</button></td></tr>))}</tbody></table>
        {entries && <div className="text-xs border-t pt-2"><b>{entries.agent}</b>: {entries.rows.length === 0 ? 'no released and paid orders yet.' : entries.rows.map((r) => `${r.order_number} ${money(r.commission)}${r.is_settled ? ' (paid)' : ''}`).join(', ')}</div>}
        <p className="text-xs text-slate-500">Commission is earned once, when the report is released and the invoice is paid in full. Pick the agent on the front desk when taking the order.</p></div>

      {b2b && (<div className={box}><h3 className="font-bold text-base">Import bank remittance (CSV)</h3>
        <div className="flex gap-3 items-end"><Field label="Client"><select className={inputCls} value={client} onChange={(x) => setClient(x.target.value)}><option value="">Select</option>{clients.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></Field>
          <Field label="CSV file: invoice_number, amount, reference"><input type="file" accept=".csv,text/csv" className={inputCls} onChange={upload} /></Field></div>
        {report && <div className="text-xs space-y-1"><div className="text-emerald-700 font-semibold">{report.applied.length} payments applied.</div>{report.failed.map((f) => <div key={f.row} className="text-rose-700">Row {f.row} ({f.invoice || 'no number'}): {f.error}</div>)}</div>}</div>)}
    </div>
  );
}
