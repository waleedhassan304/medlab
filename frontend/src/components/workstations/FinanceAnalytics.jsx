import React, { useState, useEffect, useCallback } from 'react';
import { getFinanceReport, downloadDaybook, getDuesLedger, collectInvoicePayment } from '../../services/api';

const inputCls = 'px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const box = 'bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3';
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const iso = (d) => d.toLocaleDateString('en-CA');
const today = () => iso(new Date());
const monthStart = () => { const d = new Date(); return iso(new Date(d.getFullYear(), d.getMonth(), 1)); };
const daysAgo = (n) => iso(new Date(Date.now() - n * 86400000));
const METHOD = { CASH: 'Cash', CARD: 'Card', BANK_TRANSFER: 'Bank transfer', ONLINE: 'Online' };

// higherIsGood = false for money going out, so a rise shows red
const Card = ({ label, now, before, higherIsGood = true }) => {
  const change = before ? Math.round(((now - before) / Math.abs(before)) * 100) : null;
  const good = change === null ? null : (change >= 0) === higherIsGood;
  return (<div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className="text-xl font-bold mt-1 text-slate-900">{money(now)}</div>
    <div className={`text-[11px] mt-1 ${good === null ? 'text-slate-400' : good ? 'text-emerald-700' : 'text-rose-700'}`}>{change === null ? 'No earlier figure' : `${change >= 0 ? '▲' : '▼'} ${Math.abs(change)}% vs previous period`}</div></div>);
};

const Chart = ({ daily }) => {
  const W = 720, H = 180, max = Math.max(1, ...daily.map((d) => Math.max(d.billed, d.collected, d.expenses)));
  const step = (W - 10) / daily.length, bar = Math.max(1, step / 4);
  const series = [['billed', '#14b8a6', 'Billed'], ['collected', '#0e7490', 'Collected'], ['expenses', '#f43f5e', 'Expenses']];
  return (<div><svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Billed, collected and expenses per day">
    {daily.map((d, i) => series.map(([k, colour, name], j) => { const h = Math.max(0, d[k]) / max * (H - 20); return <rect key={`${d.date}-${k}`} x={5 + i * step + j * bar} y={H - 10 - h} width={bar} height={h} fill={colour}><title>{`${d.date} ${name}: ${money(d[k])}`}</title></rect>; }))}
    <line x1="0" x2={W} y1={H - 10} y2={H - 10} stroke="#cbd5e1" /></svg>
    <div className="flex gap-4 text-[11px] text-slate-600">{series.map(([k, colour, name]) => <span key={k} className="flex items-center gap-1"><span className="w-3 h-3 inline-block" style={{ background: colour }} />{name}</span>)}<span className="ml-auto">Tallest bar {money(max)}</span></div></div>);
};

export default function FinanceAnalytics({ say }) {
  const [range, setRange] = useState({ from: monthStart(), to: today() });
  const [data, setData] = useState(null);
  useEffect(() => {
    let stale = false;
    getFinanceReport(range).then((r) => { if (stale) return; r.success ? setData(r.data) : say(false, r.error); });
    return () => { stale = true; };
  }, [range]); // eslint-disable-line react-hooks/exhaustive-deps
  const t = data?.totals, p = data?.previous;
  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-end gap-3 bg-white rounded-xl border border-slate-200 shadow-sm p-4 text-xs">
        <label className="font-semibold text-slate-600">From <input type="date" className={inputCls} value={range.from} onChange={(e) => setRange({ ...range, from: e.target.value })} /></label>
        <label className="font-semibold text-slate-600">To <input type="date" className={inputCls} value={range.to} onChange={(e) => setRange({ ...range, to: e.target.value })} /></label>
        {[['Today', today()], ['7 days', daysAgo(6)], ['30 days', daysAgo(29)], ['This month', monthStart()]].map(([label, from]) => (<button key={label} className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 rounded-lg font-semibold text-slate-700" onClick={() => setRange({ from, to: today() })}>{label}</button>))}
        <button className={btnCls + ' ml-auto'} onClick={async () => { const r = await downloadDaybook(range); if (!r.success) say(false, r.error); }}>Download daybook (CSV)</button>
      </div>
      {data && (<>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
          <Card label="Billed" now={t.billed} before={p.billed} /><Card label="Collected" now={t.collected} before={p.collected} />
          <Card label="Refunds" now={t.refunds} before={p.refunds} higherIsGood={false} /><Card label="Test cost" now={t.test_cost} before={p.test_cost} higherIsGood={false} />
          <Card label="Commissions" now={t.commissions} before={p.commissions} higherIsGood={false} /><Card label="Expenses" now={t.expenses} before={p.expenses} higherIsGood={false} />
          <Card label="Net profit" now={t.net_profit} before={p.net_profit} />
        </div>
        <p className="text-xs text-slate-500">Net profit is billed minus test cost, commissions and expenses. If you record reagent purchases as expenses and also set test cost prices, reagents are counted twice.</p>
        <div className={box}><h3 className="font-bold text-base">Day by day</h3><Chart daily={data.daily} />
          <div className="text-xs text-slate-600">Money received by method: {Object.keys(data.methods).length === 0 ? 'none' : Object.entries(data.methods).map(([k, v]) => `${METHOD[k] || k} ${money(v)}`).join(' • ')}</div></div>
        <div className={box}><h3 className="font-bold text-base">Daybook <span className="text-xs font-normal text-slate-500">{data.transaction_count} payments{data.transaction_count > 200 ? ', newest 200 shown' : ''}</span></h3>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Time</th><th className="py-2 px-3">Invoice</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Method</th><th className="py-2 px-3 text-right">Amount</th><th className="py-2 px-3">Reference</th></tr></thead>
            <tbody className="divide-y">{data.transactions.length === 0 && <tr><td colSpan="6" className="py-4 text-center text-slate-400">No payments in this period.</td></tr>}
              {data.transactions.map((x, i) => (<tr key={i} className={x.amount < 0 ? 'bg-rose-50' : ''}><td className="py-2 px-3">{x.at}</td><td className="py-2 px-3 font-mono">{x.invoice_number}</td><td className="py-2 px-3">{x.patient}</td><td className="py-2 px-3">{METHOD[x.method] || x.method}</td><td className="py-2 px-3 text-right font-mono">{money(x.amount)}</td><td className="py-2 px-3">{x.reference}</td></tr>))}</tbody></table></div>
      </>)}
    </div>
  );
}

export function DuesPanel({ say }) {
  const [dues, setDues] = useState(null);
  const [amounts, setAmounts] = useState({});
  const load = useCallback(() => getDuesLedger().then((r) => (r.success ? setDues(r.data) : say(false, r.error))), []); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => { load(); }, [load]);
  const collect = async (i) => {
    const r = await collectInvoicePayment(i.id, { amount: amounts[i.id], payment_method: 'CASH' });
    r.success ? (say(true, `Payment recorded on ${i.invoice_number}.`), setAmounts({ ...amounts, [i.id]: '' }), load()) : say(false, r.error);
  };
  if (!dues) return null;
  return (
    <div className="space-y-4">
      <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
        {[[`Receivables (${dues.accounts} patients)`, dues.total_receivables], ...Object.entries(dues.aging).map(([k, v]) => [`${k} days old`, v])].map(([label, v]) => (
          <div key={label} className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className="text-xl font-bold mt-1 text-slate-900">{money(v)}</div></div>))}
      </div>
      <div className={box}>
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Phone</th><th className="py-2 px-3">Invoice</th><th className="py-2 px-3 text-right">Dues</th><th className="py-2 px-3">Age</th><th className="py-2 px-3">Collect cash (PKR)</th></tr></thead>
          <tbody className="divide-y">{dues.patients.length === 0 && <tr><td colSpan="6" className="py-4 text-center text-slate-400">No outstanding dues.</td></tr>}
            {dues.patients.flatMap((p) => p.invoices.map((i) => (
              <tr key={i.id}><td className="py-2 px-3 font-bold">{p.name} <span className="font-mono text-slate-400">{p.mr_number}</span></td><td className="py-2 px-3">{p.phone}</td><td className="py-2 px-3 font-mono">{i.invoice_number}</td><td className="py-2 px-3 text-right font-mono">{money(i.dues_amount)}</td><td className="py-2 px-3">{i.age_days} d</td>
                <td className="py-2 px-3 flex gap-2"><input type="number" min="1" max={i.dues_amount} aria-label={`Amount for ${i.invoice_number}`} className={inputCls + ' w-24'} value={amounts[i.id] || ''} onChange={(e) => setAmounts({ ...amounts, [i.id]: e.target.value })} /><button className={btnCls} disabled={!amounts[i.id]} onClick={() => collect(i)}>Record payment</button></td></tr>)))}</tbody></table>
      </div>
    </div>
  );
}
