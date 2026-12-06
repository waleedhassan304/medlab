import React, { useState, useEffect, useCallback } from 'react';
import { WifiOff, Wifi, RefreshCw, FileText, Trash2, CheckCircle2, AlertTriangle } from 'lucide-react';
import { getOfflineQueue, saveOfflineQueue, syncOfflineQueue, getMaintenance, setMaintenance, openSopPdf, getStoredAuthUser } from '../../services/api';

const btnCls = 'px-3 py-1.5 bg-amber-600 hover:bg-amber-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const LABEL = { VERIFY_ORDER: 'Send order to pathologist', CREATE_ORDER: 'New order', CONFIRM_COLLECTION: 'Confirm collection', UPDATE_RESULT: 'Enter result', SETTLE_COMMISSION: 'Settle commission' };

export default function SystemContingencyConsole() {
  const [online, setOnline] = useState(navigator.onLine);
  const [queue, setQueue] = useState(getOfflineQueue());
  const [outcome, setOutcome] = useState({}); // client id -> { status, message }
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState(null);
  const [maint, setMaint] = useState(null);
  const me = getStoredAuthUser();
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 8000); };

  const loadMaint = useCallback(async () => { const r = await getMaintenance(); if (r.success) setMaint(r.data); }, []);
  useEffect(() => {
    const on = () => setOnline(true), off = () => setOnline(false);
    window.addEventListener('online', on); window.addEventListener('offline', off);
    loadMaint();
    return () => { window.removeEventListener('online', on); window.removeEventListener('offline', off); };
  }, [loadMaint]);

  const sync = async () => {
    setBusy(true);
    const r = await syncOfflineQueue(queue);
    setBusy(false);
    if (!r.success) return say(false, r.error);
    const map = {};
    r.data.results.forEach((x) => { map[x.client_id] = x; });
    setOutcome(map);
    const remaining = queue.filter((a) => !['APPLIED', 'ALREADY_APPLIED'].includes(map[a.id]?.status));
    saveOfflineQueue(remaining);
    setQueue(remaining);
    const c = r.data.counts;
    say(!(c.CONFLICT || c.REJECTED), `Synchronized ${r.data.applied_count} of ${r.data.total_received}.${c.CONFLICT ? ` ${c.CONFLICT} need a person to resolve.` : ''}${c.REJECTED ? ` ${c.REJECTED} were rejected.` : ''}`);
  };
  const discard = (id) => { const rest = queue.filter((a) => a.id !== id); saveOfflineQueue(rest); setQueue(rest); };
  const toggleReadOnly = async () => { const r = await setMaintenance(!maint.read_only_mode, 'Maintenance in progress'); r.success ? setMaint(r.data) : say(false, r.error); };
  const sop = async () => { const r = await openSopPdf(); if (!r.success) say(false, r.error); };

  return (
    <div className="space-y-4 max-w-4xl">
      {notice && (<div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>{notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}
      <div className={`p-4 rounded-xl border flex items-center gap-3 ${online ? 'bg-emerald-50 border-emerald-300' : 'bg-amber-50 border-amber-300 animate-pulse'}`}>
        {online ? <Wifi className="w-5 h-5 text-emerald-700" /> : <WifiOff className="w-5 h-5 text-amber-700" />}
        <div className="text-sm font-bold">{online ? 'Connected' : 'Offline. Actions are saved on this device.'}</div>
        <div className="ml-auto flex gap-2"><button className={ghostCls} onClick={sop}><FileText className="inline w-3.5 h-3.5 mr-1" />Downtime SOP (PDF)</button></div>
      </div>
      {maint?.read_only_mode && <div role="alert" className="p-3 bg-rose-50 border border-rose-300 rounded-xl text-xs font-semibold text-rose-900">The system is read-only for maintenance. {maint.message}</div>}
      {me?.role === 'SUPER_ADMIN' && maint && (
        <div className="bg-white border rounded-xl p-4 flex items-center justify-between text-xs"><span>Maintenance mode (read-only): <b>{maint.read_only_mode ? 'ON' : 'off'}</b></span>
          <button className={ghostCls} onClick={toggleReadOnly}>{maint.read_only_mode ? 'Switch off' : 'Switch on'}</button></div>)}

      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
        <div className="flex justify-between items-center"><h3 className="font-bold text-base">Saved on this device ({queue.length})</h3>
          <button className={btnCls} disabled={!queue.length || busy || !online} onClick={sync}><RefreshCw className={`w-3.5 h-3.5 ${busy ? 'animate-spin' : ''}`} /> Sync now</button></div>
        <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Saved at</th><th className="py-2 px-3">Action</th><th className="py-2 px-3">Result</th><th className="py-2 px-3"></th></tr></thead>
          <tbody className="divide-y">{queue.length === 0 && <tr><td colSpan={4} className="py-4 text-center text-slate-400">Nothing waiting to sync.</td></tr>}
            {queue.map((a) => { const o = outcome[a.id]; return (
              <tr key={a.id}><td className="py-2 px-3">{new Date(a.timestamp).toLocaleString()}</td><td className="py-2 px-3 font-semibold">{LABEL[a.type] || a.type}</td>
                <td className={`py-2 px-3 ${o && o.status !== 'APPLIED' ? 'text-rose-700' : ''}`}>{o ? `${o.status}: ${o.message}` : 'Waiting'}</td>
                <td className="py-2 px-3">{o && ['CONFLICT', 'REJECTED'].includes(o.status) && <button className={ghostCls} onClick={() => discard(a.id)}><Trash2 className="inline w-3.5 h-3.5 mr-1" />Discard</button>}</td></tr>); })}</tbody></table>
        <p className="text-xs text-slate-500">A conflict means the record changed while you were offline (for example a tube was collected by someone else). Check it on the normal screen, then discard the saved action.</p>
      </div>
    </div>
  );
}
