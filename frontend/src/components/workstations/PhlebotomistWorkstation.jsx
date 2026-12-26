import React, { useState, useEffect, useCallback, useRef } from 'react';
import { MapPin, CheckCircle2, AlertTriangle, Navigation } from 'lucide-react';
import { getPhlebotomistToday, visitAction } from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-orange-500';
const btnCls = 'px-3 py-1.5 bg-orange-600 hover:bg-orange-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Card = ({ label, value }) => (<div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className="text-xl font-bold mt-1 text-slate-900">{value}</div></div>);
const TONE = { ASSIGNED: 'bg-sky-100 text-sky-800', EN_ROUTE: 'bg-amber-100 text-amber-800', ARRIVED: 'bg-purple-100 text-purple-800', COLLECTED: 'bg-emerald-100 text-emerald-800' };

export default function PhlebotomistWorkstation() {
  const [data, setData] = useState(null);
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 8000); };
  const [form, setForm] = useState({}); // per visit: identity, scanned, temperature, reason
  const watch = useRef(null);
  const lastSent = useRef(0);

  const load = useCallback(async () => { const r = await getPhlebotomistToday(); r.success ? setData(r.data) : say(false, r.error); }, []);
  useEffect(() => { load(); }, [load]);

  // Send the rider's position every 15 seconds while a visit is on the way or on site.
  const active = data?.visits.find((v) => v.status === 'EN_ROUTE' || v.status === 'ARRIVED');
  useEffect(() => {
    if (!active || !navigator.geolocation) return undefined;
    watch.current = navigator.geolocation.watchPosition((pos) => {
      if (Date.now() - lastSent.current < 15000) return;
      lastSent.current = Date.now();
      visitAction(active.id, 'location', { latitude: pos.coords.latitude.toFixed(6), longitude: pos.coords.longitude.toFixed(6) });
    }, () => say(false, 'Location sharing is off. Allow location for this site so the patient can track you.'), { enableHighAccuracy: true });
    return () => navigator.geolocation.clearWatch(watch.current);
  }, [active?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const f = (id) => form[id] || { identity: false, scanned: '', temperature: '', reason: '' };
  const set = (id, patch) => setForm({ ...form, [id]: { ...f(id), ...patch } });
  const act = async (v, name, payload) => {
    const r = await visitAction(v.id, name, payload);
    if (r.success) { if (r.data.warning) say(false, r.data.warning); else say(true, 'Done.'); load(); } else say(false, r.error);
  };
  const collect = (v) => {
    const s = f(v.id);
    act(v, 'collect', { identity_verified: s.identity, tubes: s.scanned.split(/[\s,]+/).filter(Boolean), temperature: s.temperature });
  };

  return (
    <div className="space-y-6">
      {notice && (<div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>{notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}
      {data && (<>
        <div className="grid grid-cols-3 gap-4"><Card label="Assigned today" value={data.assigned} /><Card label="Completed" value={data.completed} /><Card label="Pending" value={data.pending} /></div>
        {data.visits.length === 0 && <div className="text-xs text-slate-500 bg-white border rounded-xl p-6">No home visits assigned for today.</div>}
        {data.visits.map((v) => { const s = f(v.id); return (
          <div key={v.id} className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-3">
            <div className="flex justify-between items-start"><div><div className="font-bold text-sm">{new Date(v.slot).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })} {v.patient} <span className="text-slate-400 text-xs">{v.age}/{v.sex}</span></div>
              <div className="text-xs text-slate-600">{v.address}</div>{v.phone && <a className="text-xs font-bold text-sky-700 underline" href={`tel:${v.phone}`}>Call {v.phone}</a>}</div><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${TONE[v.status] || ''}`}>{v.status}</span></div>
            <div className="text-xs">Order {v.order_number}. Collect on delivery: <b>PKR {Number(v.total || 0).toLocaleString()}</b> (record the payment at the front desk).</div>
            <div className="flex flex-wrap gap-2">
              <a className={ghostCls} target="_blank" rel="noreferrer" href={`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(v.address)}`}><MapPin className="inline w-3.5 h-3.5 mr-1" />Open in Maps</a>
              {v.status === 'ASSIGNED' && <button className={btnCls} onClick={() => act(v, 'start')}><Navigation className="inline w-3.5 h-3.5 mr-1" />Start trip</button>}
              {v.status === 'EN_ROUTE' && <button className={btnCls} onClick={() => act(v, 'arrive')}>I have arrived</button>}
            </div>
            {v.status === 'ARRIVED' && (
              <div className="border-t pt-3 space-y-2">
                <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={s.identity} onChange={(e) => set(v.id, { identity: e.target.checked })} /> Patient stated full name and date of birth</label>
                <div className="text-xs text-slate-500">Tubes to scan: {v.tubes.join(', ') || 'none'}</div>
                <input aria-label="Scanned tube barcodes" placeholder="Scan or type every tube barcode" className={inputCls} value={s.scanned} onChange={(e) => set(v.id, { scanned: e.target.value })} />
                <input aria-label="Bag temperature" type="number" step="0.1" placeholder="Transport bag temperature in Celsius (2 to 8)" className={inputCls} value={s.temperature} onChange={(e) => set(v.id, { temperature: e.target.value })} />
                <div className="flex gap-2"><button className={btnCls} disabled={!s.identity || !s.scanned || s.temperature === ''} onClick={() => collect(v)}>Confirm collection</button></div>
              </div>)}
            {['ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(v.status) && (
              <div className="flex gap-2 items-end"><input aria-label="Reason for failed visit" placeholder="Reason if the visit cannot be completed" className={inputCls} value={s.reason} onChange={(e) => set(v.id, { reason: e.target.value })} /><button className={ghostCls} disabled={s.reason.trim().length < 5} onClick={() => act(v, 'fail', { reason: s.reason })}>Cancel visit</button></div>)}
          </div>); })}
      </>)}
    </div>
  );
}
