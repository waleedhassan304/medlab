import React, { useState, useEffect, useCallback } from 'react';
import { getTestProfit, getTestProfitOrders } from '../../services/api';

const inputCls = 'px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-sky-500';
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const first = () => { const d = new Date(); return new Date(d.getFullYear(), d.getMonth(), 1).toLocaleDateString('en-CA'); };
const last = () => new Date().toLocaleDateString('en-CA');
const Card = ({ label, value, tone }) => (<div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className={`text-xl font-bold mt-1 ${tone || 'text-slate-900'}`}>{value}</div></div>);

export default function TestProfit({ say }) {
  const [range, setRange] = useState({ from: first(), to: last() });
  const [completed, setCompleted] = useState(false);
  const [data, setData] = useState(null);
  const [open, setOpen] = useState(null);
  const [orders, setOrders] = useState([]);
  const params = useCallback(() => ({ from: range.from, to: range.to, ...(completed ? { completed: 1 } : {}) }), [range, completed]);
  const load = useCallback(() => { getTestProfit(params()).then((r) => (r.success ? setData(r.data) : say(false, r.error))); }, [params, say]);
  useEffect(() => { load(); setOpen(null); }, [load]);
  const show = async (t) => {
    if (open && open.profile_id === t.profile_id) { setOpen(null); return; }
    const r = await getTestProfitOrders(t.profile_id, params());
    if (r.success) { setOpen(t); setOrders(r.data.orders); } else say(false, r.error);
  };
  if (!data) return null;
  const t = data.totals;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3 bg-white rounded-xl border border-slate-200 shadow-sm p-4 text-xs">
        <label className="font-semibold text-slate-600">From <input type="date" className={inputCls} value={range.from} onChange={(e) => setRange({ ...range, from: e.target.value })} /></label>
        <label className="font-semibold text-slate-600">To <input type="date" className={inputCls} value={range.to} onChange={(e) => setRange({ ...range, to: e.target.value })} /></label>
        <label className="font-semibold text-slate-600 flex items-center gap-2"><input type="checkbox" checked={completed} onChange={(e) => setCompleted(e.target.checked)} /> Only tests with the report released</label>
      </div>
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        <Card label="Tests done" value={t.tests} />
        <Card label="Charged" value={money(t.charged)} />
        <Card label="Cost to us" value={money(t.cost)} />
        <Card label={`Profit (${t.margin_pct}%)`} value={money(t.profit)} tone={t.profit >= 0 ? 'text-emerald-700' : 'text-rose-700'} />
        <Card label="Discounts given" value={money(t.discount)} />
        <Card label="Commissions" value={money(t.commissions)} />
        <Card label="Expenses" value={money(t.expenses)} />
        <Card label="Operating profit" value={money(t.operating_profit)} tone={t.operating_profit >= 0 ? 'text-emerald-700' : 'text-rose-700'} />
      </div>
      {t.cost_missing > 0 && <div role="status" className="p-3 bg-amber-50 border border-amber-300 rounded-xl text-xs font-semibold text-amber-900">{t.cost_missing} tests have no cost price, so their profit is overstated. Set the cost in Tests and Prices.</div>}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
        <h3 className="font-bold text-base text-slate-900">Profit by test <span className="text-xs font-normal text-slate-500">click a test to see every order</span></h3>
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Test</th><th className="py-2 px-3 text-right">Done</th><th className="py-2 px-3 text-right">Cost</th><th className="py-2 px-3 text-right">Charged</th><th className="py-2 px-3 text-right">Profit</th><th className="py-2 px-3 text-right">Margin</th></tr></thead>
          <tbody className="divide-y">{data.tests.length === 0 && <tr><td colSpan="6" className="py-4 text-center text-slate-400">No tests in this period.</td></tr>}
            {data.tests.map((x) => (
              <React.Fragment key={x.profile_id}>
                <tr className={open && open.profile_id === x.profile_id ? 'bg-sky-50' : ''}>
                  <td className="py-2 px-3"><button className="font-bold text-sky-700 underline text-left" onClick={() => show(x)} aria-expanded={!!open && open.profile_id === x.profile_id}>{x.name}</button> <span className="font-mono text-slate-400">{x.code}</span></td>
                  <td className="py-2 px-3 text-right">{x.tests}</td><td className="py-2 px-3 text-right">{money(x.cost)}</td><td className="py-2 px-3 text-right">{money(x.charged)}</td>
                  <td className={`py-2 px-3 text-right font-bold ${x.profit >= 0 ? 'text-emerald-700' : 'text-rose-700'}`}>{money(x.profit)}</td><td className="py-2 px-3 text-right">{x.margin_pct}%</td>
                </tr>
                {open && open.profile_id === x.profile_id && (
                  <tr><td colSpan="6" className="p-0"><div className="bg-sky-50/50 px-4 py-3 border-t border-sky-100">
                    <table className="w-full text-left text-[11px]"><thead className="text-slate-500 font-semibold"><tr><th className="py-1 px-2">Date</th><th className="py-1 px-2">Order</th><th className="py-1 px-2">Patient</th><th className="py-1 px-2">Status</th><th className="py-1 px-2 text-right">Price</th><th className="py-1 px-2 text-right">Discount</th><th className="py-1 px-2 text-right">Charged</th><th className="py-1 px-2 text-right">Cost</th><th className="py-1 px-2 text-right">Profit</th></tr></thead>
                      <tbody className="divide-y divide-sky-100">{orders.map((o) => (<tr key={o.order_number}><td className="py-1 px-2">{o.date}</td><td className="py-1 px-2 font-mono">{o.order_number}</td><td className="py-1 px-2">{o.patient} <span className="text-slate-400">{o.mr_number}</span></td><td className="py-1 px-2">{o.status}</td><td className="py-1 px-2 text-right">{money(o.gross)}</td><td className="py-1 px-2 text-right">{money(o.discount)}</td><td className="py-1 px-2 text-right">{money(o.charged)}</td><td className="py-1 px-2 text-right">{money(o.cost)}{!o.cost_known && <b className="text-amber-700" title="No cost price set"> ?</b>}</td><td className="py-1 px-2 text-right font-bold">{money(o.profit)}</td></tr>))}</tbody></table>
                  </div></td></tr>
                )}
              </React.Fragment>))}</tbody></table>
        <p className="text-xs text-slate-500">Cost is saved on each order when it is made, so changing a test's cost later does not rewrite past profit. Refunds are not deducted here. Cancelled orders are left out.</p>
      </div>
    </div>
  );
}
