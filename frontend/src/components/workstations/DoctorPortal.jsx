import { useSideNav } from '../SideNav';
import React, { useState, useEffect, useCallback } from 'react';
import { Stethoscope, Activity, Plus, DollarSign, BarChart3, UserCog, CheckCircle2, AlertTriangle, FileText, Download, Save } from 'lucide-react';
import {
  getDoctorDashboard, getDoctorRoster, getDoctorAnalytics, viewReportPdf, downloadReportsZip, downloadCommissionStatement,
  getAnalyteTrend, getAnalytes, getProfiles, createOrderWithBilling, getDoctorCommissions, getMyProfile, updateMyProfile, uploadMySignature
} from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value, tone = 'text-slate-900' }) => (
  <div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className={`text-xl font-bold mt-1 ${tone}`}>{value}</div></div>
);
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;

export default function DoctorPortal() {
  const [tab, setTab] = useState('dashboard');
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 7000); };
  const [me, setMe] = useState(null);
  const [dash, setDash] = useState(null);
  const [roster, setRoster] = useState([]);
  const [q, setQ] = useState('');
  const [picked, setPicked] = useState({});
  const [analytes, setAnalytes] = useState([]);
  const [trendFor, setTrendFor] = useState(null); // { patient_id, analyte, data }
  const [profiles, setProfiles] = useState([]);
  const [cpoe, setCpoe] = useState({ patient_name: '', phone: '', gender: 'M', age: '', priority: 'ROUTINE', profile_ids: [] });
  const [ledger, setLedger] = useState([]);
  const [month, setMonth] = useState(new Date().toISOString().slice(0, 7));
  const [analytics, setAnalytics] = useState(null);
  const [form, setForm] = useState({});

  const loadRoster = useCallback(async (term = q) => { const r = await getDoctorRoster(term); r.success ? setRoster(r.data) : say(false, r.error); }, [q]);

  useEffect(() => { getMyProfile().then((r) => { if (r.success) { setMe(r.data); setForm(r.data); } }); }, []);
  useEffect(() => {
    if (tab === 'dashboard') getDoctorDashboard().then((r) => (r.success ? setDash(r.data) : say(false, r.error)));
    if (tab === 'roster') { loadRoster(''); getAnalytes().then(setAnalytes); }
    if (tab === 'cpoe') getProfiles().then(setProfiles);
    if (tab === 'ledger') getDoctorCommissions().then(setLedger);
    if (tab === 'analytics') getDoctorAnalytics().then((r) => (r.success ? setAnalytics(r.data) : say(false, r.error)));
  }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  const submitCpoe = async (e) => {
    e.preventDefault();
    if (!cpoe.profile_ids.length) return say(false, 'Select at least one investigation.');
    const res = await createOrderWithBilling({ ...cpoe, age: cpoe.age || undefined });
    if (res && res.order_number) {
      say(true, `Order ${res.order_number} sent to the laboratory.`);
      setCpoe({ patient_name: '', phone: '', gender: 'M', age: '', priority: 'ROUTINE', profile_ids: [] });
    } else say(false, res?.error || 'Order could not be created.');
  };
  const toggleProfile = (id) => setCpoe({ ...cpoe, profile_ids: cpoe.profile_ids.includes(id) ? cpoe.profile_ids.filter((x) => x !== id) : [...cpoe.profile_ids, id] });
  const showTrend = async (row, analyteId) => {
    if (!analyteId) return setTrendFor(null);
    const r = await getAnalyteTrend(row.patient_id, analyteId);
    r.success ? setTrendFor({ patient_id: row.patient_id, analyte: analyteId, data: r.data }) : say(false, r.error);
  };
  const openPdf = async (id) => { const r = await viewReportPdf(id); if (!r.success) say(false, r.error); };
  const zip = async () => {
    const ids = Object.keys(picked).filter((k) => picked[k]).map(Number);
    if (!ids.length) return say(false, 'Select released reports first.');
    const r = await downloadReportsZip(ids);
    if (!r.success) say(false, r.error);
  };
  const saveProfile = async (e) => {
    e.preventDefault();
    const r = await updateMyProfile({ first_name: form.first_name, last_name: form.last_name, email: form.email, phone_number: form.phone_number, bank_account_title: form.bank_account_title, bank_iban: form.bank_iban });
    r.success ? (setMe(r.data), say(true, 'Profile saved.')) : say(false, r.error);
  };
  const uploadSig = async (e) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const r = await uploadMySignature(file);
    r.success ? (setMe(r.data), say(true, 'Signature image saved.')) : say(false, r.error);
  };

  const tabs = [['dashboard', Activity, 'Page 38: Overview'], ['cpoe', Plus, 'Page 39: Order Entry'], ['roster', FileText, 'Page 40: Result Roster'],
    ['ledger', DollarSign, 'Page 41: Commission'], ['analytics', BarChart3, 'Page 42: Analytics'], ['profile', UserCog, 'Page 43: Profile & Signature']];
  const hosted = useSideNav('main', tabs.map(([id, Icon, label]) => ({ id, Icon, label })), tab, (id) => setTab(id));

  return (
    <div className="space-y-6">
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center gap-3">
        <div className="w-10 h-10 rounded-full bg-teal-100 flex items-center justify-center text-teal-800"><Stethoscope className="w-5 h-5" /></div>
        <div><h2 className="text-base font-bold text-slate-900">Dr. {me ? `${me.first_name} ${me.last_name}`.trim() || me.username : ''}</h2>
          <div className="text-xs text-slate-500">PMDC {me?.council_registration_number || 'not on file'}</div></div>
      </div>
      <div className={hosted ? 'hidden' : "flex flex-wrap border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-x-5 text-xs font-semibold"}>
        {tabs.map(([id, Icon, label]) => (<button key={id} onClick={() => setTab(id)} className={`pb-3 flex items-center gap-2 border-b-2 ${tab === id ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}><Icon className="w-4 h-4" /> {label}</button>))}
      </div>
      {notice && (
        <div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>
          {notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}

      {tab === 'dashboard' && dash && (
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <Card label="Patients referred (month)" value={dash.patients_referred_this_month} /><Card label="Orders (month)" value={dash.orders_this_month} />
          <Card label="Reports ready" value={dash.reports_ready} /><Card label="In progress" value={dash.reports_in_progress} />
          <Card label="Critical results (30 days)" value={dash.critical_results_30d} tone={dash.critical_results_30d ? 'text-rose-700' : undefined} /><Card label="Critical not yet notified" value={dash.critical_not_yet_notified} tone={dash.critical_not_yet_notified ? 'text-rose-700' : undefined} />
          <Card label="Commission earned (month)" value={money(dash.commission_earned_mtd)} /><Card label="Commission pending" value={money(dash.commission_pending_mtd)} />
        </div>)}

      {tab === 'cpoe' && (
        <form onSubmit={submitCpoe} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm max-w-3xl space-y-4">
          <h3 className="font-bold text-base text-slate-900 border-b pb-2">Electronic Order Entry</h3>
          <div className="grid grid-cols-2 gap-4">
            <Field label="Patient full name"><input required className={inputCls} value={cpoe.patient_name} onChange={(e) => setCpoe({ ...cpoe, patient_name: e.target.value })} /></Field>
            <Field label="Mobile phone"><input required className={inputCls} value={cpoe.phone} onChange={(e) => setCpoe({ ...cpoe, phone: e.target.value })} /></Field>
            <Field label="Gender"><select className={inputCls} value={cpoe.gender} onChange={(e) => setCpoe({ ...cpoe, gender: e.target.value })}><option value="M">Male</option><option value="F">Female</option><option value="O">Other</option></select></Field>
            <Field label="Age (years)"><input required type="number" min="0" max="120" className={inputCls} value={cpoe.age} onChange={(e) => setCpoe({ ...cpoe, age: e.target.value })} /></Field>
            <Field label="Priority"><select className={inputCls} value={cpoe.priority} onChange={(e) => setCpoe({ ...cpoe, priority: e.target.value })}><option value="ROUTINE">Routine</option><option value="URGENT">Urgent</option><option value="STAT">STAT</option></select></Field>
          </div>
          <div className="text-xs font-semibold text-slate-600">Investigations</div>
          <div className="grid grid-cols-2 gap-2">{profiles.map((p) => (<label key={p.id} className="flex items-center gap-2 p-2.5 border rounded-lg bg-slate-50 text-xs"><input type="checkbox" checked={cpoe.profile_ids.includes(p.id)} onChange={() => toggleProfile(p.id)} /> {p.name} <span className="ml-auto font-mono">{money(p.standard_price)}</span></label>))}</div>
          <button type="submit" className={btnCls + ' w-full justify-center'}>Send order to laboratory</button>
        </form>)}

      {tab === 'roster' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <div className="flex gap-2 items-end"><Field label="Search patient, MR number or order"><input className={inputCls} value={q} onChange={(e) => setQ(e.target.value)} onKeyDown={(e) => e.key === 'Enter' && loadRoster(q)} /></Field>
            <button className={btnCls} onClick={() => loadRoster(q)}>Search</button><button className={ghostCls} onClick={zip}><Download className="inline w-3.5 h-3.5 mr-1" />Batch download (ZIP)</button></div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3"></th><th className="py-2 px-3">Patient</th><th className="py-2 px-3">Order</th><th className="py-2 px-3">Tests</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Flags</th><th className="py-2 px-3">Report</th><th className="py-2 px-3">Trend</th></tr></thead>
            <tbody className="divide-y">{roster.length === 0 && <tr><td colSpan={8} className="py-4 text-center text-slate-400">No referred patients yet.</td></tr>}
              {roster.map((r) => (<React.Fragment key={r.order_id}><tr><td className="py-2 px-3"><input type="checkbox" aria-label={`Select ${r.order_number}`} disabled={!r.report_ready} checked={!!picked[r.order_id]} onChange={(e) => setPicked({ ...picked, [r.order_id]: e.target.checked })} /></td>
                <td className="py-2 px-3 font-bold">{r.patient} <span className="font-mono text-slate-400">{r.mr_number}</span></td><td className="py-2 px-3 font-mono">{r.order_number}</td><td className="py-2 px-3">{r.tests.join(', ')}</td><td className="py-2 px-3">{r.report_ready ? 'Released' : r.status}</td>
                <td className="py-2 px-3">{r.critical > 0 && <b className="text-rose-700">{r.critical} critical </b>}{r.abnormal > 0 && <span className="text-amber-700">{r.abnormal} abnormal</span>}</td>
                <td className="py-2 px-3"><button className={ghostCls} disabled={!r.report_ready} onClick={() => openPdf(r.order_id)}>View PDF</button></td>
                <td className="py-2 px-3"><select aria-label={`Trend analyte for ${r.patient}`} className={inputCls + ' w-36'} value={trendFor?.patient_id === r.patient_id ? trendFor.analyte : ''} onChange={(e) => showTrend(r, e.target.value)}><option value="">Trend...</option>{analytes.map((a) => <option key={a.id} value={a.id}>{a.name}</option>)}</select></td></tr>
                {trendFor?.patient_id === r.patient_id && (<tr><td colSpan={8} className="py-2 px-6 bg-slate-50 text-xs">{trendFor.data.points.length === 0 ? 'No numeric values for this analyte.' : (<div>{trendFor.data.analyte}: {trendFor.data.points.map((p) => `${new Date(p.date).toLocaleDateString()} ${p.value}`).join('  |  ')} {trendFor.data.drift && <b className="text-amber-700 ml-2">{trendFor.data.drift}</b>}</div>)}</td></tr>)}</React.Fragment>))}</tbody></table>
        </div>)}

      {tab === 'ledger' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
          <div className="flex gap-2 items-end"><Field label="Statement month"><input type="month" className={inputCls} value={month} onChange={(e) => setMonth(e.target.value)} /></Field>
            <button className={btnCls} onClick={async () => { const r = await downloadCommissionStatement(month); if (!r.success) say(false, r.error); }}><Download className="w-3.5 h-3.5" /> Download statement PDF</button></div>
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Order</th><th className="py-2 px-3 text-right">Billed</th><th className="py-2 px-3 text-right">Commission</th><th className="py-2 px-3">Status</th><th className="py-2 px-3">Reference</th></tr></thead>
            <tbody className="divide-y">{ledger.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No commission entries.</td></tr>}
              {ledger.map((c) => (<tr key={c.id}><td className="py-2 px-3 font-mono">{c.order_number}</td><td className="py-2 px-3 text-right font-mono">{money(c.billed_amount)}</td><td className="py-2 px-3 text-right font-mono">{money(c.commission_earned)}</td><td className="py-2 px-3">{c.is_settled ? 'Settled' : 'Pending'}</td><td className="py-2 px-3 font-mono">{c.settlement_reference || '-'}</td></tr>))}</tbody></table>
        </div>)}

      {tab === 'analytics' && analytics && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          <div className="bg-white rounded-xl border p-5"><div className="font-bold text-xs uppercase mb-2">Referrals by month</div>{analytics.referrals_by_month.map((m) => <div key={m.month} className="flex justify-between text-xs py-1"><span>{m.month}</span><b>{m.orders}</b></div>)}</div>
          <div className="bg-white rounded-xl border p-5"><div className="font-bold text-xs uppercase mb-2">Top tests</div>{analytics.top_tests.map((t) => <div key={t.test} className="flex justify-between text-xs py-1"><span>{t.test}</span><b>{t.orders}</b></div>)}</div>
          <Card label={`Abnormal results (${analytics.results_total} total)`} value={`${analytics.abnormal_rate_pct}%`} />
        </div>)}

      {tab === 'profile' && me && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-4xl">
          <form onSubmit={saveProfile} className="bg-white p-6 rounded-xl border shadow-sm space-y-3">
            <h3 className="font-bold text-base">Profile</h3>
            <Field label="First name"><input className={inputCls} value={form.first_name || ''} onChange={(e) => setForm({ ...form, first_name: e.target.value })} /></Field>
            <Field label="Last name"><input className={inputCls} value={form.last_name || ''} onChange={(e) => setForm({ ...form, last_name: e.target.value })} /></Field>
            <Field label="Email"><input type="email" className={inputCls} value={form.email || ''} onChange={(e) => setForm({ ...form, email: e.target.value })} /></Field>
            <Field label="Phone"><input className={inputCls} value={form.phone_number || ''} onChange={(e) => setForm({ ...form, phone_number: e.target.value })} /></Field>
        <Field label="Bank account title (for commission payouts)"><input className={inputCls} value={form.bank_account_title || ''} onChange={(e) => setForm({ ...form, bank_account_title: e.target.value })} /></Field>
        <Field label="IBAN"><input className={inputCls} maxLength={34} value={form.bank_iban || ''} onChange={(e) => setForm({ ...form, bank_iban: e.target.value })} /></Field>
            <button className={btnCls}><Save className="w-3.5 h-3.5" /> Save profile</button>
          </form>
          <div className="bg-white p-6 rounded-xl border shadow-sm space-y-3">
            <h3 className="font-bold text-base">Signature image</h3>
            <p className="text-xs text-slate-500">{me.has_signature ? 'A signature image is on file.' : 'No signature image yet.'} PNG or JPEG, 1 MB at most.</p>
            <input type="file" accept="image/png,image/jpeg" aria-label="Signature image" onChange={uploadSig} className="text-xs" />
          </div>
        </div>)}
    </div>
  );
}
