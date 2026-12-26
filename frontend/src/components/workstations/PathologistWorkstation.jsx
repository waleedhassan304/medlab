import { useSideNav } from '../SideNav';
import React, { useState, useEffect, useCallback } from 'react';
import { ShieldCheck, ListChecks, FileText, PhoneCall, CheckCircle2, AlertTriangle, Save } from 'lucide-react';
import {
  getPathologistQueue, signOrder, saveNarrative, viewReportPdf, getAnalyteTrend, getCriticalLog,
  getCriticalResults, notifyCriticalResult, returnOrderToBench
} from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value, tone = 'text-slate-900' }) => (
  <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className={`text-xl font-bold mt-1 ${tone}`}>{value}</div></div>
);
const TONE = { CRITICAL_HOLD: 'bg-rose-100 text-rose-800', DELTA: 'bg-amber-100 text-amber-800', ROUTINE: 'bg-emerald-100 text-emerald-800' };

export default function PathologistWorkstation() {
  const [tab, setTab] = useState('queue');
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 7000); };
  const [queue, setQueue] = useState(null);
  const [active, setActive] = useState(null);
  const [narrative, setNarrative] = useState('');
  const [trend, setTrend] = useState(null);
  const [signing, setSigning] = useState(null); // { order, password, reason }
  const [log, setLog] = useState([]);
  const [crit, setCrit] = useState([]);
  const [critForm, setCritForm] = useState({});

  const loadQueue = useCallback(async () => { const r = await getPathologistQueue(); r.success ? setQueue(r.data) : say(false, r.error); }, []);
  const loadCrit = useCallback(async () => { const [a, b] = await Promise.all([getCriticalLog(), getCriticalResults()]); if (a.success) setLog(a.data); if (b.success) setCrit(b.data); }, []);

  useEffect(() => {
    if (tab === 'queue') loadQueue();
    if (tab === 'critical') loadCrit();
  }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  const open = (row) => { setActive(row); setNarrative(row.narrative_text || ''); setTrend(null); setTab('review'); };
  const showTrend = async (res) => { const r = await getAnalyteTrend(active.patient_id, res.analyte_id); r.success ? setTrend({ name: res.analyte, ...r.data }) : say(false, r.error); };
  const saveNote = async () => { const r = await saveNarrative(active.order_id, narrative); r.success ? say(true, 'Narrative saved.') : say(false, r.error); };
  const pdf = async () => { const r = await viewReportPdf(active.order_id); if (!r.success) say(false, r.error); };
  const sendBack = async () => {
    const reason = window.prompt('Why is this order going back to the bench? (5+ characters)');
    if (!reason) return;
    const r = await returnOrderToBench(active.order_id, reason);
    if (r.success) { say(true, r.data.message); setActive(null); setTab('queue'); loadQueue(); } else say(false, r.error);
  };
  const confirmSign = async () => {
    const r = await signOrder(signing.order.order_id, signing.password, signing.reason || '');
    if (r.success) { say(true, r.data.message); setSigning(null); setActive(null); setTab('queue'); loadQueue(); }
    else { say(false, r.error); if (!/Password/.test(r.error)) setSigning({ ...signing, needsReason: /critical/i.test(r.error) || signing.needsReason }); }
  };
  const notify = async (res) => {
    const f = critForm[res.id] || {};
    const r = await notifyCriticalResult(res.id, { method: f.method || 'PHONE', recipient_name: f.recipient_name || '', read_back_confirmed: !!f.read_back });
    r.success ? (say(true, 'Notification recorded.'), loadCrit()) : say(false, r.error);
  };

  const tabs = [['queue', ListChecks, 'Page 49: Verification Queue'], ['review', ShieldCheck, 'Pages 50 and 51: Review, Narrative & Sign'], ['critical', PhoneCall, 'Page 52: Critical Values']];
  const hosted = useSideNav('main', tabs.map(([id, Icon, label]) => ({ id, Icon, label })), tab, (id) => setTab(id));

  return (
    <div className="space-y-6">
      <div className={hosted ? 'hidden' : "flex flex-wrap border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-x-5 text-xs font-semibold"}>
        {tabs.map(([id, Icon, label]) => (<button key={id} onClick={() => setTab(id)} className={`pb-3 flex items-center gap-2 border-b-2 ${tab === id ? 'border-rose-600 text-rose-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}><Icon className="w-4 h-4" /> {label}</button>))}
      </div>
      {notice && (
        <div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>
          {notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}

      {tab === 'queue' && queue && (
        <div className="space-y-4">
          <div className="grid grid-cols-3 gap-4"><Card label="Critical holds" value={queue.counts.CRITICAL_HOLD} tone={queue.counts.CRITICAL_HOLD ? 'text-rose-700' : undefined} /><Card label="Delta flagged" value={queue.counts.DELTA} /><Card label="Routine" value={queue.counts.ROUTINE} /></div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6"><table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Category</th><th className="py-2 px-3">Priority</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Tests</th><th className="py-2 px-3">Assigned</th><th className="py-2 px-3">Open</th></tr></thead>
            <tbody className="divide-y">{queue.rows.length === 0 && <tr><td colSpan={6} className="py-4 text-center text-slate-400">Nothing waiting for signature.</td></tr>}
              {queue.rows.map((r) => (<tr key={r.order_id}><td className="py-2 px-3"><span className={`px-2 py-0.5 rounded text-[10px] font-bold ${TONE[r.category]}`}>{r.category.replace('_', ' ')}</span></td><td className="py-2 px-3 font-bold">{r.priority}</td>
                <td className="py-2 px-3">{r.patient} <span className="text-slate-400">{r.age}/{r.sex} {r.mr_number}</span></td><td className="py-2 px-3">{r.tests.join(', ')}</td><td className="py-2 px-3">{r.assigned_pathologist || 'Unassigned'}{r.mine && <b className="text-emerald-700"> (you)</b>}</td><td className="py-2 px-3"><button className={btnCls} onClick={() => open(r)}>Review</button></td></tr>))}</tbody></table></div>
        </div>)}

      {tab === 'review' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          {!active ? <div className="text-xs text-slate-500">Open an order from the queue.</div> : (<>
            <h3 className="font-bold text-base">{active.order_number}: {active.patient} ({active.age}/{active.sex})</h3>
            <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Analyte</th><th className="py-2 px-3">Value</th><th className="py-2 px-3">Reference</th><th className="py-2 px-3">Flags</th><th className="py-2 px-3">History</th></tr></thead>
              <tbody className="divide-y">{active.results.map((r) => (<tr key={r.id} className={r.critical ? 'bg-rose-50' : ''}><td className="py-2 px-3 font-bold">{r.analyte}</td><td className="py-2 px-3 font-mono">{r.value} {r.unit}</td><td className="py-2 px-3 font-mono">{r.range || '-'}</td>
                <td className="py-2 px-3">{r.critical ? <b className="text-rose-700">CRITICAL </b> : r.abnormal ? <b className="text-amber-700">Abnormal </b> : ''}{r.delta && <span className="text-amber-700">Delta (prev {r.previous})</span>}</td>
                <td className="py-2 px-3"><button className={ghostCls} onClick={() => showTrend(r)}>Cumulative history</button></td></tr>))}</tbody></table>
            {trend && <div className="text-xs bg-slate-50 p-3 rounded-lg">{trend.name}: {trend.points.length === 0 ? 'no earlier numeric values' : trend.points.map((p) => `${new Date(p.date).toLocaleDateString()} ${p.value}`).join('  |  ')} {trend.drift && <b className="text-amber-700 ml-2">{trend.drift}</b>}</div>}
            <Field label="Pathologist narrative (printed on the report, 5000 characters at most)"><textarea className={inputCls + ' h-24'} maxLength={5000} value={narrative} onChange={(e) => setNarrative(e.target.value)} /></Field>
            <div className="flex gap-2"><button className={ghostCls} onClick={saveNote}><Save className="inline w-3.5 h-3.5 mr-1" />Save narrative</button><button className={ghostCls} onClick={pdf}><FileText className="inline w-3.5 h-3.5 mr-1" />Preview PDF</button>
              <button className={ghostCls} onClick={sendBack}>Return to bench</button>
              <button className={btnCls} onClick={() => setSigning({ order: active, password: '', reason: '' })}><ShieldCheck className="w-3.5 h-3.5" /> Sign and release</button></div>
          </>)}
        </div>)}

      {signing && (
        <div className="fixed inset-0 bg-black/40 flex items-center justify-center z-50" role="dialog" aria-label="Sign report">
          <div className="bg-white rounded-xl p-6 w-96 space-y-3">
            <h3 className="font-bold">Sign {signing.order.order_number}</h3>
            <Field label="Confirm your account password"><input type="password" autoFocus className={inputCls} value={signing.password} onChange={(e) => setSigning({ ...signing, password: e.target.value })} /></Field>
            {signing.needsReason && <Field label="Reason to release with a critical value not yet notified (10+ characters)"><textarea className={inputCls} value={signing.reason} onChange={(e) => setSigning({ ...signing, reason: e.target.value })} /></Field>}
            <div className="flex gap-2 justify-end"><button className={ghostCls} onClick={() => setSigning(null)}>Cancel</button><button className={btnCls} disabled={!signing.password} onClick={confirmSign}>Sign and release</button></div>
          </div>
        </div>)}

      {tab === 'critical' && (
        <div className="space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
            <h3 className="font-bold text-base">Awaiting notification ({crit.length})</h3>
            <table className="w-full text-left text-xs"><tbody className="divide-y">{crit.length === 0 && <tr><td className="py-3 text-center text-slate-400">No open critical values.</td></tr>}
              {crit.map((r) => { const f = critForm[r.id] || {}; return (<tr key={r.id}><td className="py-2 px-3"><div className="font-bold text-rose-700">{r.analyte_name}: {r.measured_value} {r.unit}</div><div className="text-slate-600">{r.patient} <span className="text-slate-400">{r.mr_number} • {r.order_number}</span>{r.referring_doctor && ` • Dr ${r.referring_doctor}`}</div></td>
                <td className="py-2 px-3"><input aria-label="Recipient" placeholder="Recipient (blank uses referring doctor)" className={inputCls} value={f.recipient_name || ''} onChange={(e) => setCritForm({ ...critForm, [r.id]: { ...f, recipient_name: e.target.value } })} /></td>
                <td className="py-2 px-3"><select aria-label="Method" className={inputCls} value={f.method || 'PHONE'} onChange={(e) => setCritForm({ ...critForm, [r.id]: { ...f, method: e.target.value } })}><option value="PHONE">Telephone</option><option value="IN_PERSON">In person</option><option value="EMAIL">Email</option></select></td>
                <td className="py-2 px-3"><label className="flex items-center gap-1"><input type="checkbox" checked={!!f.read_back} onChange={(e) => setCritForm({ ...critForm, [r.id]: { ...f, read_back: e.target.checked } })} /> Read back confirmed</label></td>
                <td className="py-2 px-3"><button className={btnCls} onClick={() => notify(r)}>Record notification</button></td></tr>); })}</tbody></table>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6"><h3 className="font-bold text-base mb-2">Notification log</h3>
            <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Time</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Result</th><th className="py-2 px-3">Recipient</th><th className="py-2 px-3">Method</th><th className="py-2 px-3">Read back</th><th className="py-2 px-3">By</th></tr></thead>
              <tbody className="divide-y">{log.map((n) => (<tr key={n.id}><td className="py-2 px-3">{new Date(n.created_at).toLocaleString()}</td><td className="py-2 px-3">{n.patient}</td><td className="py-2 px-3">{n.analyte} {n.value}</td><td className="py-2 px-3">{n.recipient}</td><td className="py-2 px-3">{n.method}</td><td className="py-2 px-3">{n.read_back_confirmed ? 'Yes' : 'No'}</td><td className="py-2 px-3">{n.notified_by}</td></tr>))}</tbody></table></div>
        </div>)}
    </div>
  );
}
