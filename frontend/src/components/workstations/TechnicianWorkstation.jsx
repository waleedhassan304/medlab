import { useSideNav } from '../SideNav';
import React, { useState, useEffect, useCallback } from 'react';
import { Activity, Clock, ScanLine, ListChecks, FlaskConical, Ban, PhoneCall, CheckCircle2, AlertTriangle, Save } from 'lucide-react';
import {
  getBenchShift, clockIn, clockOut, getBenchDashboard, getWorklist, lookupSpecimen, getSpecimensByStatus,
  accessionSpecimen, rejectSpecimen, enterResult, verifyOrder, getQcRuns, recordQcRun, saveQcCorrectiveAction, getQcSeries,
  getCriticalResults, notifyCriticalResult, getAnalytes
} from '../../services/api';

import { SopPanel } from './ComplianceHub';
import SpecimenCustody from './SpecimenCustody';
const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-emerald-500';
const btnCls = 'px-3 py-1.5 bg-emerald-600 hover:bg-emerald-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value, tone = 'text-slate-900' }) => (
  <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className={`text-xl font-bold mt-1 ${tone}`}>{value}</div></div>
);
const REJECT_REASONS = [['HEMOLYZED', 'Hemolyzed'], ['CLOTTED', 'Clotted'], ['INSUFFICIENT', 'Insufficient volume'], ['WRONG_TUBE', 'Wrong tube'], ['LEAKING', 'Leaking'], ['UNLABELLED', 'Unlabelled'], ['STABILITY_EXCEEDED', 'Stability exceeded'], ['OTHER', 'Other']];
const fmt = (d) => (d ? new Date(d).toLocaleString() : '-');

const LJChart = ({ data, onClose }) => {
  const { mean, sd, points } = data;
  if (!points.length || !sd) return <div className="text-xs text-slate-500">No QC points for this analyte yet.</div>;
  const W = 640, H = 220, y = (v) => H / 2 - ((v - mean) / sd) * (H / 8), x = (i) => 30 + (i * (W - 50)) / Math.max(points.length - 1, 1);
  return (<div className="bg-white rounded-xl border border-slate-200 shadow-sm p-4"><div className="flex justify-between text-xs font-bold mb-2"><span>Levey-Jennings: {data.level || 'all levels'} (mean {mean}, SD {sd})</span><button className="text-slate-500" onClick={onClose}>Close</button></div>
    <svg viewBox={`0 0 ${W} ${H}`} className="w-full" role="img" aria-label="Levey-Jennings chart">
      {[-3, -2, -1, 0, 1, 2, 3].map((k) => (<g key={k}><line x1="30" x2={W - 20} y1={y(mean + k * sd)} y2={y(mean + k * sd)} stroke={Math.abs(k) === 3 ? '#e11d48' : Math.abs(k) === 2 ? '#f59e0b' : k === 0 ? '#059669' : '#cbd5e1'} strokeDasharray={k === 0 ? '' : '4'} /><text x="2" y={y(mean + k * sd) + 3} fontSize="9">{k === 0 ? 'mean' : `${k > 0 ? '+' : ''}${k}SD`}</text></g>))}
      <polyline fill="none" stroke="#334155" points={points.map((p, i) => `${x(i)},${y(p.value)}`).join(' ')} />
      {points.map((p, i) => (<circle key={p.id} cx={x(i)} cy={y(p.value)} r="4" fill={p.in_control ? '#059669' : '#e11d48'}><title>{`${p.value} (z ${p.z}) ${p.rule}`}</title></circle>))}
    </svg></div>);
};
export default function TechnicianWorkstation() {
  const [tab, setTab] = useState('dashboard');
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 7000); };

  const [shift, setShift] = useState(null);
  const [handover, setHandover] = useState('');
  const [dash, setDash] = useState(null);
  const [toAccession, setToAccession] = useState([]);
  const [scan, setScan] = useState('');
  const [condition, setCondition] = useState({});
  const [work, setWork] = useState(null);
  const [mineOnly, setMineOnly] = useState(false);
  const [active, setActive] = useState(null); // specimen with results
  const [values, setValues] = useState({});
  const [deltas, setDeltas] = useState({});
  const [rejecting, setRejecting] = useState(null);
  const [rej, setRej] = useState({ reason_code: 'HEMOLYZED', notes: '' });
  const [qc, setQc] = useState([]);
  const [analytes, setAnalytes] = useState([]);
  const [qcForm, setQcForm] = useState({ analyte: '', measured_value: '', target_mean: '', standard_deviation: '', control_lot_number: '', control_level: 'Level 2 (Normal/Target)' });
  const [fix, setFix] = useState({});
  const [crit, setCrit] = useState([]);
  const [critForm, setCritForm] = useState({});

  const loadShift = useCallback(async () => { const r = await getBenchShift(); if (r.success) setShift(r.data); else say(false, r.error); }, []);
  const loadDash = useCallback(async () => { const r = await getBenchDashboard(); r.success ? setDash(r.data) : say(false, r.error); }, []);
  const loadAccession = useCallback(async () => setToAccession(await getSpecimensByStatus('COLLECTED')), []);
  const loadWork = useCallback(async () => { const r = await getWorklist(); r.success ? setWork(r.data) : say(false, r.error); }, []);
  const [chart, setChart] = useState(null);
  const showChart = async (analyte, level) => { const r = await getQcSeries(analyte, level); if (r.success) setChart({ ...r.data, level }); };
  const loadQc = useCallback(async () => setQc(await getQcRuns()), []);
  const loadCrit = useCallback(async () => { const r = await getCriticalResults(); r.success ? setCrit(r.data) : say(false, r.error); }, []);

  useEffect(() => {
    if (tab === 'shift') loadShift();
    if (tab === 'dashboard') loadDash();
    if (tab === 'accession') loadAccession();
    if (tab === 'worklist') loadWork();
    if (tab === 'qc') { loadQc(); getAnalytes().then(setAnalytes); }
    if (tab === 'critical') loadCrit();
  }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  const doClockIn = async () => { const r = await clockIn(); r.success ? (say(true, r.data.is_late ? 'Clocked in (late).' : 'Clocked in.'), loadShift()) : say(false, r.error); };
  const doClockOut = async (accepted = false) => {
    const r = await clockOut({ handover_notes: handover, handover_critical_accepted: accepted });
    if (r.success) { say(true, 'Clocked out. Handover saved.'); loadShift(); } else say(false, r.error);
  };
  const doAccession = async (sp) => {
    const r = await accessionSpecimen(sp.id, { condition: condition[sp.id] || 'ACCEPTABLE' });
    r.success ? (say(true, `${sp.barcode} accessioned.`), loadAccession()) : say(false, r.error);
  };
  const doScan = async () => {
    const r = await lookupSpecimen(scan.trim());
    if (!r.success) return say(false, r.error);
    if (r.data.status === 'COLLECTED') { const a = await accessionSpecimen(r.data.id, { condition: 'ACCEPTABLE' }); a.success ? say(true, `${r.data.barcode} accessioned.`) : say(false, a.error); loadAccession(); }
    else if (r.data.status === 'RECEIVED_BENCH') { setActive(r.data); setValues({}); setDeltas({}); setTab('entry'); }
    else say(false, `Specimen is ${r.data.status}.`);
    setScan('');
  };
  const openEntry = async (row) => {
    const r = await lookupSpecimen(row.barcode);
    if (!r.success) return say(false, r.error);
    setActive(r.data); setValues({}); setDeltas({}); setTab('entry');
  };
  const saveValue = async (res, confirmed = false) => {
    let reason = '';
    if ((res.measured_value || '') !== '' && String(res.measured_value) !== String(values[res.id])) {
      reason = window.prompt(`Reason for changing ${res.analyte_name} (min 5 characters):`) || '';
      if (reason.trim().length < 5) { say(false, 'A reason of at least 5 characters is required to change a saved value.'); return; }
    }
    const r = await enterResult(res.id, values[res.id], confirmed, reason);
    if (r.success) {
      setDeltas({ ...deltas, [res.id]: null });
      const l = await lookupSpecimen(active.barcode); if (l.success) setActive(l.data);
      say(true, r.data.auto_verified ? `${res.analyte_name} saved. All results are in range, so the order was auto-verified for the pathologist.` : `${res.analyte_name} saved.${r.data.derived && r.data.derived.length ? ' Calculated results were filled in.' : ''}`);
    } else if (r.error && r.error.includes('Delta')) {
      setDeltas({ ...deltas, [res.id]: r.error });
    } else say(false, r.error);
  };
  const sendToPathologist = async () => {
    const r = await verifyOrder(active.order);
    if (r && r.error) return say(false, r.error);
    say(true, r?.message || 'Order sent to pathologist queue.');
    setActive(null); setTab('worklist');
  };
  const doReject = async () => {
    const r = await rejectSpecimen(rejecting.id, rej);
    if (r.success) { say(true, `Rejected ${r.data.rejected}. Redraw ${r.data.redraw_barcode} requested.`); setRejecting(null); loadAccession(); loadWork(); } else say(false, r.error);
  };
  const saveQc = async (e) => {
    e.preventDefault();
    const payload = { ...qcForm }; Object.keys(payload).forEach((k) => payload[k] === '' && delete payload[k]);
    const r = await recordQcRun(payload);
    if (r.success) { say(r.data.verdict !== 'REJECT', `${r.data.verdict}: ${r.data.westgard_rule_evaluation} (z = ${r.data.z_score})`); loadQc(); } else say(false, r.error);
  };
  const saveFix = async (run) => { const r = await saveQcCorrectiveAction(run.id, fix[run.id] || ''); r.success ? (say(true, 'Corrective action recorded.'), loadQc()) : say(false, r.error); };
  const notify = async (res) => {
    const f = critForm[res.id] || {};
    const r = await notifyCriticalResult(res.id, { method: f.method || 'PHONE', recipient_name: f.recipient_name || '', read_back_confirmed: !!f.read_back });
    r.success ? (say(true, 'Critical notification recorded.'), loadCrit()) : say(false, r.error);
  };

  const tabs = [['dashboard', Activity, 'Page 20: Shift Dashboard'], ['shift', Clock, 'Pages 19 and 26: Shift'], ['accession', ScanLine, 'Page 21: Accessioning'],
    ['worklist', ListChecks, 'Page 22: Worklist'], ['entry', FlaskConical, 'Page 23: Result Entry'], ['qc', Activity, 'Page 24: QC'], ['critical', PhoneCall, 'Page 27: Critical Values'], ['custody', ScanLine, 'Specimen Custody and Storage']];
  const hosted = useSideNav('main', tabs.map(([id, Icon, label]) => ({ id, Icon, label })), tab, (id) => setTab(id));
  const lastQc = qc[0];
  const workRows = work ? work.rows.filter((r) => !mineOnly || r.mine) : [];

  return (
    <div className="space-y-6">
      <div className={hosted ? 'hidden' : "flex flex-wrap border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-x-5 text-xs font-semibold"}>
        {tabs.map(([id, Icon, label]) => (
          <button key={id} onClick={() => setTab(id)} className={`pb-3 flex items-center gap-2 border-b-2 ${tab === id ? 'border-emerald-600 text-emerald-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}><Icon className="w-4 h-4" /> {label}</button>
        ))}
      </div>
      {notice && (
        <div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>
          {notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span>
        </div>
      )}

      {tab === 'dashboard' && dash && (
        <div className="space-y-4">
          <div className="text-sm font-bold text-slate-800">{dash.shift ? `${dash.shift.shift_type} shift, ${dash.shift.bench_name}` : 'No shift rostered right now'}</div>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
            <Card label="Awaiting accession" value={dash.awaiting_accession} /><Card label="On bench" value={dash.on_bench} />
            <Card label="Unnotified criticals" value={dash.unnotified_criticals} tone={dash.unnotified_criticals ? 'text-rose-700' : undefined} />
            <Card label="QC runs today" value={`${dash.qc_runs_today} (${dash.qc_rejects_open} open rejects)`} tone={dash.qc_rejects_open ? 'text-rose-700' : undefined} />
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-5">
            <div className="font-bold text-xs uppercase text-slate-700 mb-2">STAT queue</div>
            {dash.stat_queue.length === 0 ? <div className="text-xs text-slate-400">No STAT specimens.</div> : dash.stat_queue.map((s) => (
              <div key={s.barcode} className="flex justify-between text-xs py-1.5 border-b last:border-0"><span className="font-mono font-bold">{s.barcode}</span><span>{s.patient}</span>
                <span className={s.minutes_remaining < 0 ? 'text-rose-700 font-bold' : 'text-amber-700 font-bold'}>{s.minutes_remaining < 0 ? `${-s.minutes_remaining} min overdue` : `${s.minutes_remaining} min left`}</span></div>))}
          </div>
        </div>
      )}

      {tab === 'dashboard' && <SopPanel say={say} />}
      {tab === 'shift' && shift && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          {!shift.roster ? <div className="text-sm text-slate-600">{shift.message}</div> : (<>
            <div className="text-sm font-bold">{shift.roster.shift_type} shift on {shift.roster.date}, {shift.roster.bench_name} ({shift.roster.department})</div>
            <div className="text-xs text-slate-600">Clock in: {fmt(shift.clock_in_time)} {shift.is_late && <b className="text-amber-700">(late)</b>}. Clock out: {fmt(shift.clock_out_time)}</div>
            {!shift.clock_in_time && <button className={btnCls} onClick={doClockIn}>Clock in</button>}
            {shift.clock_in_time && !shift.clock_out_time && (
              <div className="space-y-2 max-w-xl">
                <Field label="Handover notes for the next technician (required)"><textarea className={inputCls + ' h-24'} value={handover} onChange={(e) => setHandover(e.target.value)} /></Field>
                <div className="flex gap-2"><button className={btnCls} disabled={!handover.trim()} onClick={() => doClockOut(false)}>Sign handover and clock out</button>
                  <button className={ghostCls} disabled={!handover.trim()} onClick={() => doClockOut(true)}>Clock out and hand over open criticals</button></div>
              </div>)}
          </>)}
        </div>
      )}

      {tab === 'accession' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex gap-2 items-end border-b pb-3"><Field label="Scan or type a barcode"><input className={inputCls} value={scan} onChange={(e) => setScan(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && doScan()} /></Field><button className={btnCls} disabled={!scan.trim()} onClick={doScan}>Find</button></div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Barcode</th><th className="py-2 px-3">Tube</th><th className="py-2 px-3">Collected</th><th className="py-2 px-3">Condition</th><th className="py-2 px-3">Action</th></tr></thead>
            <tbody className="divide-y">{toAccession.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No collected tubes waiting.</td></tr>}
              {toAccession.map((s) => { const c = condition[s.id] || 'ACCEPTABLE'; return (
                <tr key={s.id}><td className="py-2 px-3 font-mono font-bold">{s.barcode}</td><td className="py-2 px-3">{s.tube_type}</td><td className="py-2 px-3">{fmt(s.collected_at)}</td>
                  <td className="py-2 px-3"><select aria-label={`Condition of ${s.barcode}`} className={inputCls} value={c} onChange={(e) => setCondition({ ...condition, [s.id]: e.target.value })}><option value="ACCEPTABLE">Acceptable</option>{REJECT_REASONS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></td>
                  <td className="py-2 px-3 flex gap-2">{c === 'ACCEPTABLE' ? <button className={btnCls} onClick={() => doAccession(s)}>Accept</button> : <button className="px-3 py-1.5 bg-rose-600 text-white rounded-lg text-xs font-semibold" onClick={() => { setRejecting(s); setRej({ reason_code: c === 'ACCEPTABLE' ? 'HEMOLYZED' : c, notes: '' }); setTab('reject'); }}>Reject</button>}</td></tr>); })}</tbody></table>
        </div>
      )}

      {tab === 'reject' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3 max-w-xl">
          <h3 className="font-bold text-base">Reject specimen {rejecting?.barcode}</h3>
          {!rejecting ? <div className="text-xs text-slate-500">Open a tube from Accessioning or the Worklist.</div> : (<>
            <Field label="Reason"><select className={inputCls} value={rej.reason_code} onChange={(e) => setRej({ ...rej, reason_code: e.target.value })}>{REJECT_REASONS.map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></Field>
            <Field label="Notes"><input className={inputCls} maxLength={250} value={rej.notes} onChange={(e) => setRej({ ...rej, notes: e.target.value })} /></Field>
            <p className="text-xs text-slate-500">A redraw request is created on the same order for the phlebotomist and front desk.</p>
            <div className="flex gap-2"><button className="px-3 py-1.5 bg-rose-600 text-white rounded-lg text-xs font-semibold" onClick={doReject}><Ban className="inline w-3.5 h-3.5 mr-1" />Reject and request redraw</button><button className={ghostCls} onClick={() => { setRejecting(null); setTab('accession'); }}>Cancel</button></div></>)}
        </div>
      )}

      {tab === 'worklist' && work && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <label className="text-xs font-semibold text-slate-600 flex items-center gap-2"><input type="checkbox" checked={mineOnly} onChange={(e) => setMineOnly(e.target.checked)} /> Only my work</label>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Urgency</th><th className="py-2 px-3">Barcode</th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Tests</th><th className="py-2 px-3">Assigned</th><th className="py-2 px-3">Elapsed / target</th><th className="py-2 px-3">State</th><th className="py-2 px-3">Action</th></tr></thead>
            <tbody className="divide-y">{workRows.length === 0 && <tr><td colSpan={8} className="py-4 text-center text-slate-400">Nothing on the bench.</td></tr>}
              {workRows.map((r) => (<tr key={r.specimen_id}><td className="py-2 px-3 font-bold">{r.priority}</td><td className="py-2 px-3 font-mono">{r.barcode}</td><td className="py-2 px-3">{r.patient} <span className="text-slate-400">{r.age}/{r.sex}</span></td><td className="py-2 px-3">{r.profiles.join(', ')}</td><td className="py-2 px-3">{r.assigned_technician || 'Unassigned'}{r.mine && <b className="text-emerald-700"> (you)</b>}</td>
                <td className={`py-2 px-3 ${r.overdue ? 'text-rose-700 font-bold' : ''}`}>{r.elapsed_minutes} / {r.target_minutes} min</td><td className="py-2 px-3">{r.state}{r.returned_reason && <div className="text-rose-700 font-bold">Returned by pathologist: {r.returned_reason}</div>}</td>
                <td className="py-2 px-3 flex gap-2"><button className={btnCls} onClick={() => openEntry(r)}>Enter results</button><button className={ghostCls} onClick={async () => { const l = await lookupSpecimen(r.barcode); if (l.success) { setRejecting(l.data); setRej({ reason_code: 'HEMOLYZED', notes: '' }); setTab('reject'); } }}>Reject</button></td></tr>))}</tbody></table>
        </div>
      )}

      {tab === 'entry' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          {!active ? <div className="text-xs text-slate-500">Pick a tube from the Worklist.</div> : (<>
            <h3 className="font-bold text-base">Results for {active.barcode}</h3>
            <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Analyte</th><th className="py-2 px-3">Value</th><th className="py-2 px-3">Unit</th><th className="py-2 px-3">Reference</th><th className="py-2 px-3">Flags</th><th className="py-2 px-3">Save</th></tr></thead>
              <tbody className="divide-y">{(active.results || []).map((r) => (
                <tr key={r.id} className={r.is_critical_high || r.is_critical_low ? 'bg-rose-50' : ''}><td className="py-2 px-3 font-bold">{r.analyte_name}</td>
                  <td className="py-2 px-3"><input aria-label={`Value for ${r.analyte_name}`} className={inputCls + ' w-28'} disabled={!!r.verified_at} value={values[r.id] ?? r.measured_value ?? ''} onChange={(e) => setValues({ ...values, [r.id]: e.target.value })} onKeyDown={(e) => e.key === 'Enter' && !r.verified_at && (values[r.id] ?? '') !== '' && saveValue(r)} /></td>
                  <td className="py-2 px-3">{r.unit}</td><td className="py-2 px-3 font-mono">{r.reference_range_display || '-'}</td>
                  <td className="py-2 px-3">{r.is_critical_high || r.is_critical_low ? <b className="text-rose-700">CRITICAL</b> : r.is_abnormal ? <b className="text-amber-700">Abnormal</b> : ''} {r.delta_flag && <span className="text-amber-700">Delta (prev {r.delta_previous_value})</span>}</td>
                  <td className="py-2 px-3">{deltas[r.id] ? (<div className="space-y-1"><div className="text-amber-700">{deltas[r.id]}</div><button className={ghostCls} onClick={() => saveValue(r, true)}>Confirm sample identity and save</button></div>) : <button className={btnCls} disabled={r.verified_at || (values[r.id] ?? '') === ''} onClick={() => saveValue(r)}><Save className="w-3.5 h-3.5" /> Save</button>}</td></tr>))}</tbody></table>
            <div className="flex gap-2"><button className={btnCls} onClick={sendToPathologist}>Send order to pathologist</button></div>
          </>)}
        </div>
      )}

      {tab === 'qc' && (
        <div className="space-y-4">
          <form onSubmit={saveQc} className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 grid grid-cols-1 md:grid-cols-4 gap-3 items-end">
            <Field label="Analyte"><select required className={inputCls} value={qcForm.analyte} onChange={(e) => setQcForm({ ...qcForm, analyte: e.target.value })}><option value="">Select</option>{analytes.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}</select></Field>
            <Field label="Measured value"><input required type="number" step="any" className={inputCls} value={qcForm.measured_value} onChange={(e) => setQcForm({ ...qcForm, measured_value: e.target.value })} /></Field>
            <Field label="Target mean (first run)"><input type="number" step="any" className={inputCls} value={qcForm.target_mean} onChange={(e) => setQcForm({ ...qcForm, target_mean: e.target.value })} /></Field>
            <Field label="Standard deviation (first run)"><input type="number" step="any" className={inputCls} value={qcForm.standard_deviation} onChange={(e) => setQcForm({ ...qcForm, standard_deviation: e.target.value })} /></Field>
            <Field label="Control lot"><input className={inputCls} value={qcForm.control_lot_number} onChange={(e) => setQcForm({ ...qcForm, control_lot_number: e.target.value })} /></Field>
            <button className={btnCls}><Save className="w-3.5 h-3.5" /> Evaluate and save run</button>
          </form>
          {lastQc && !lastQc.is_in_control && !lastQc.corrective_action && <div className="p-3 bg-rose-50 border border-rose-300 rounded-xl text-xs font-semibold text-rose-900">QC locked: {lastQc.analyte_name} run rejected ({lastQc.westgard_rule_evaluation}). Record the corrective action below.</div>}
          {chart && <LJChart data={chart} onClose={() => setChart(null)} />}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6"><table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Time</th><th className="py-2 px-3">Analyte</th><th className="py-2 px-3">Value</th><th className="py-2 px-3">z</th><th className="py-2 px-3">Rule</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Corrective action</th></tr></thead>
            <tbody className="divide-y">{qc.map((r) => (<tr key={r.id}><td className="py-2 px-3">{fmt(r.created_at)}</td><td className="py-2 px-3"><button className="underline text-emerald-700" onClick={() => showChart(r.analyte, r.control_level)}>{r.analyte_name}</button></td><td className="py-2 px-3 font-mono">{r.measured_value}</td><td className="py-2 px-3 font-mono">{r.z_score}</td><td className="py-2 px-3">{r.westgard_rule_evaluation}</td>
              <td className={`py-2 px-3 font-bold ${r.is_in_control ? 'text-emerald-700' : 'text-rose-700'}`}>{r.is_in_control ? 'In control' : 'Rejected'}</td>
              <td className="py-2 px-3">{r.is_in_control ? '-' : r.corrective_action ? r.corrective_action : (<div className="flex gap-2"><input aria-label="Corrective action" className={inputCls} value={fix[r.id] || ''} onChange={(e) => setFix({ ...fix, [r.id]: e.target.value })} /><button className={btnCls} onClick={() => saveFix(r)}>Log</button></div>)}</td></tr>))}</tbody></table></div>
        </div>
      )}

      {tab === 'custody' && <SpecimenCustody say={say} />}
      {tab === 'critical' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <h3 className="font-bold text-base">Critical values awaiting notification ({crit.length})</h3>
          <p className="text-xs text-slate-500">Telephone or in-person notification needs read-back confirmation within 30 minutes of measurement.</p>
          <table className="w-full text-left text-xs"><tbody className="divide-y">{crit.length === 0 && <tr><td className="py-4 text-center text-slate-400">No open critical values.</td></tr>}
            {crit.map((r) => { const f = critForm[r.id] || {}; return (
              <tr key={r.id}><td className="py-2 px-3"><div className="font-bold text-rose-700">{r.analyte_name}: {r.measured_value} {r.unit}</div><div className="text-slate-600">{r.patient} <span className="text-slate-400">{r.mr_number} • {r.order_number}</span></div></td>
                <td className="py-2 px-3"><input aria-label="Recipient" placeholder="Recipient (blank uses referring doctor)" className={inputCls} value={f.recipient_name || ''} onChange={(e) => setCritForm({ ...critForm, [r.id]: { ...f, recipient_name: e.target.value } })} /></td>
                <td className="py-2 px-3"><select aria-label="Method" className={inputCls} value={f.method || 'PHONE'} onChange={(e) => setCritForm({ ...critForm, [r.id]: { ...f, method: e.target.value } })}><option value="PHONE">Telephone</option><option value="IN_PERSON">In person</option><option value="EMAIL">Email</option></select></td>
                <td className="py-2 px-3"><label className="flex items-center gap-1"><input type="checkbox" checked={!!f.read_back} onChange={(e) => setCritForm({ ...critForm, [r.id]: { ...f, read_back: e.target.checked } })} /> Read back confirmed</label></td>
                <td className="py-2 px-3"><button className={btnCls} onClick={() => notify(r)}>Record notification</button></td></tr>); })}</tbody></table>
        </div>
      )}
    </div>
  );
}
