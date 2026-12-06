import React, { useState, useEffect, useCallback } from 'react';
import { lookupSpecimen, getSpecimenCustody, aliquotSpecimen, storeSpecimen, disposeSpecimen, getStorage } from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-emerald-500';
const btnCls = 'px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const box = 'bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3';
const fmt = (d) => (d ? new Date(d).toLocaleString() : '-');

export default function SpecimenCustody({ say }) {
  const [barcode, setBarcode] = useState('');
  const [sp, setSp] = useState(null);
  const [count, setCount] = useState(2);
  const [loc, setLoc] = useState('');
  const [days, setDays] = useState(7);
  const [store, setStore] = useState(null);
  const loadStorage = useCallback(() => getStorage().then((r) => r.success && setStore(r.data)), []);
  useEffect(() => { loadStorage(); }, [loadStorage]);
  const open = async (code) => {
    const l = await lookupSpecimen(code);
    if (!l.success) { say(false, l.error); setSp(null); return; }
    const c = await getSpecimenCustody(l.data.id);
    c.success ? setSp({ id: l.data.id, ...c.data }) : say(false, c.error);
  };
  const act = async (fn, ok) => { const r = await fn(); if (r.success) { say(true, ok); await open(sp.barcode); loadStorage(); } else say(false, r.error); };
  const dispose = async (row) => {
    let reason = '';
    if (!row.due) { reason = window.prompt(`${row.barcode} is kept until ${row.retain_until}. Reason for disposing early (5+ characters):`) || ''; if (reason.trim().length < 5) return; }
    const r = await disposeSpecimen(row.id, reason);
    r.success ? (say(true, `${row.barcode} disposed.`), loadStorage()) : say(false, r.error);
  };
  return (
    <div className="space-y-4">
      <div className={box}><h3 className="font-bold text-base">Chain of custody</h3>
        <form onSubmit={(e) => { e.preventDefault(); open(barcode.trim()); }} className="flex gap-2 items-end max-w-md"><Field label="Tube barcode"><input required className={inputCls} value={barcode} onChange={(e) => setBarcode(e.target.value)} /></Field><button className={btnCls}>Open</button></form>
        {sp && (<div className="space-y-3 border-t pt-3">
          <div className="text-xs"><b className="font-mono">{sp.barcode}</b> {sp.parent && <span>(aliquot of {sp.parent})</span>} status {sp.status}{sp.storage_location && `, stored at ${sp.storage_location} until ${sp.retain_until}`}{sp.disposed_at && `, disposed ${fmt(sp.disposed_at)}`}</div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b font-semibold"><tr><th className="py-2 px-3">When</th><th className="py-2 px-3">Step</th><th className="py-2 px-3">By</th><th className="py-2 px-3">Place</th><th className="py-2 px-3">Note</th></tr></thead>
            <tbody className="divide-y">{sp.events.length === 0 && <tr><td colSpan="5" className="py-3 text-slate-400">No steps recorded for this tube (it predates custody tracking).</td></tr>}{sp.events.map((e, i) => (<tr key={i}><td className="py-2 px-3">{fmt(e.at)}</td><td className="py-2 px-3 font-bold">{e.event}</td><td className="py-2 px-3">{e.by || '-'}</td><td className="py-2 px-3">{e.location || '-'}</td><td className="py-2 px-3">{e.note}</td></tr>))}</tbody></table>
          {sp.aliquots.length > 0 && <div className="text-xs">Aliquots: {sp.aliquots.map((a) => (<button key={a.barcode} className="underline text-emerald-700 mr-2" onClick={() => open(a.barcode)}>{a.barcode}</button>))}</div>}
          <div className="flex flex-wrap gap-4 items-end">
            {!sp.parent && sp.status === 'RECEIVED_BENCH' && (<div className="flex gap-2 items-end"><Field label="Aliquots (1-10)"><input type="number" min="1" max="10" className={inputCls + ' w-20'} value={count} onChange={(e) => setCount(e.target.value)} /></Field><button className={btnCls} onClick={() => act(() => aliquotSpecimen(sp.id, count), 'Aliquots created. Print the new labels.')}>Split into aliquots</button></div>)}
            {!sp.storage_location && !sp.disposed_at && !['PENDING_DRAW', 'COLLECTED', 'REJECTED'].includes(sp.status) && (<div className="flex gap-2 items-end"><Field label="Storage place"><input className={inputCls} placeholder="Fridge 2, shelf 1" value={loc} onChange={(e) => setLoc(e.target.value)} /></Field><Field label="Keep (days)"><input type="number" min="1" max="365" className={inputCls + ' w-20'} value={days} onChange={(e) => setDays(e.target.value)} /></Field><button className={btnCls} disabled={!loc} onClick={() => act(() => storeSpecimen(sp.id, loc, days), 'Tube stored.')}>Store</button></div>)}
          </div></div>)}
      </div>
      <div className={box}><h3 className="font-bold text-base">Storage {store && <span className="text-xs font-normal text-slate-500">{store.count} stored, {store.due} past retention</span>}</h3>
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b font-semibold"><tr><th className="py-2 px-3">Tube</th><th className="py-2 px-3">Order</th><th className="py-2 px-3">Place</th><th className="py-2 px-3">Keep until</th><th className="py-2 px-3">Action</th></tr></thead>
          <tbody className="divide-y">{(!store || store.rows.length === 0) && <tr><td colSpan="5" className="py-3 text-slate-400">Nothing in storage.</td></tr>}{store && store.rows.map((r) => (<tr key={r.id} className={r.due ? 'bg-amber-50' : ''}><td className="py-2 px-3 font-mono font-bold">{r.barcode}</td><td className="py-2 px-3">{r.order_number}</td><td className="py-2 px-3">{r.location}</td><td className="py-2 px-3">{r.retain_until}{r.due && <b className="text-amber-700"> due</b>}</td><td className="py-2 px-3"><button className={btnCls} onClick={() => dispose(r)}>Dispose</button></td></tr>))}</tbody></table></div>
    </div>
  );
}
