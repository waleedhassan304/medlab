import { useSideNav } from '../SideNav';
import React, { useState, useEffect, useCallback } from 'react';
import { User, FileText, CalendarPlus, LineChart, MapPin, CheckCircle2, AlertTriangle, Link2 } from 'lucide-react';
import {
  getPatientDashboard, getPatientReports, viewReportPdf, createShareLink, getBiomarkers, getProfiles, getBookingSlots,
  getBookings, createBooking, cancelBooking, trackBooking, getPatientInvoices, getPatientDocuments, uploadPatientDocument, downloadPatientDocument
} from '../../services/api';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-teal-500';
const btnCls = 'px-3 py-1.5 bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);
const Card = ({ label, value }) => (<div className="bg-white p-4 rounded-xl border border-slate-200 shadow-sm"><div className="text-xs font-semibold text-slate-500 uppercase">{label}</div><div className="text-xl font-bold mt-1 text-slate-900">{value}</div></div>);
const money = (n) => `PKR ${Number(n || 0).toLocaleString()}`;
const TREND_TONE = { Improving: 'text-emerald-700', Worsening: 'text-rose-700', Stable: 'text-slate-600' };

function Spark({ points }) {
  if (points.length < 2) return null;
  const vals = points.map((p) => p.value);
  const lo = Math.min(...vals), hi = Math.max(...vals), span = hi - lo || 1;
  const d = points.map((p, i) => `${(i / (points.length - 1)) * 100},${28 - ((p.value - lo) / span) * 24}`).join(' ');
  return <svg viewBox="0 0 100 30" className="w-28 h-8" role="img" aria-label="Trend chart"><polyline fill="none" stroke="#0d9488" strokeWidth="2" points={d} /></svg>;
}

export default function PatientPortal() {
  const [tab, setTab] = useState('home');
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 8000); };
  const [dash, setDash] = useState(null);
  const [reports, setReports] = useState([]);
  const [bio, setBio] = useState([]);
  const [profiles, setProfiles] = useState([]);
  const [picked, setPicked] = useState([]);
  const [date, setDate] = useState(new Date(Date.now() + 86400000).toISOString().slice(0, 10));
  const [slots, setSlots] = useState([]);
  const [slot, setSlot] = useState('');
  const [address, setAddress] = useState('');
  const [bookings, setBookings] = useState([]);
  const [track, setTrack] = useState(null);
  const [bill, setBill] = useState(null);
  const [docs, setDocs] = useState([]);
  const [docKind, setDocKind] = useState('ID_CARD');
  const loadDocs = () => getPatientDocuments().then((r) => r.success && setDocs(r.data));
  const upload = async (e) => { const f = e.target.files[0]; if (!f) return; const r = await uploadPatientDocument(f, docKind); e.target.value = ''; r.success ? (say(true, 'Document uploaded.'), loadDocs()) : say(false, r.error); };

  const loadBookings = useCallback(async () => setBookings(await getBookings()), []);
  const loadSlots = useCallback(async (d = date) => { const r = await getBookingSlots(d); r.success ? setSlots(r.data) : say(false, r.error); }, [date]);

  useEffect(() => {
    if (tab === 'home') getPatientDashboard().then((r) => (r.success ? setDash(r.data) : say(false, r.error)));
    if (tab === 'reports') getPatientReports().then((r) => (r.success ? setReports(r.data) : say(false, r.error)));
    if (tab === 'billing') { getPatientInvoices().then((r) => (r.success ? setBill(r.data) : say(false, r.error))); loadDocs(); }
    if (tab === 'trends') getBiomarkers().then((r) => (r.success ? setBio(r.data) : say(false, r.error)));
    if (tab === 'book') { getProfiles().then(setProfiles); loadSlots(); loadBookings(); }
  }, [tab]); // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => {
    if (!track) return undefined;
    const t = setInterval(async () => { const r = await trackBooking(track.id); if (r.success) setTrack(r.data); }, 15000);
    return () => clearInterval(t);
  }, [track?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  const total = profiles.filter((p) => picked.includes(p.id)).reduce((s, p) => s + Number(p.standard_price), 0);
  const fee = picked.length && total <= 3000 ? 300 : 0;

  const book = async () => {
    const r = await createBooking({ profile_ids: picked, address, slot });
    if (r.success) { say(true, `Visit booked. Pay ${money(r.data.total)} to the phlebotomist at your door.`); setPicked([]); setSlot(''); loadBookings(); loadSlots(); } else say(false, r.error);
  };
  const open = async (id) => { const r = await viewReportPdf(id); if (!r.success) say(false, r.error); };
  const share = async (id) => {
    const r = await createShareLink(id);
    if (!r.success) return say(false, r.error);
    const url = `${window.location.origin}${r.data.path}`;
    try { await navigator.clipboard.writeText(url); say(true, `Link copied. It stops working after ${r.data.expires_in_hours} hours.`); } catch (e) { say(true, `Share link (valid ${r.data.expires_in_hours} h): ${url}`); }
  };
  const doTrack = async (id) => { const r = await trackBooking(id); r.success ? setTrack(r.data) : say(false, r.error); };
  const cancel = async (id) => { const r = await cancelBooking(id); r.success ? (say(true, 'Visit cancelled.'), loadBookings()) : say(false, r.error); };

  const tabs = [['home', User, 'Home'], ['reports', FileText, 'My Reports'], ['trends', LineChart, 'Health Trends'], ['billing', FileText, 'Billing and Documents'], ['book', CalendarPlus, 'Book Home Sampling']];
  const hosted = useSideNav('main', tabs.map(([id, Icon, label]) => ({ id, Icon, label })), tab, (id) => setTab(id));

  return (
    <div className="space-y-6">
      <div className={hosted ? 'hidden' : "flex flex-wrap border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-x-5 text-xs font-semibold"}>
        {tabs.map(([id, Icon, label]) => (<button key={id} onClick={() => setTab(id)} className={`pb-3 flex items-center gap-2 border-b-2 ${tab === id ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}><Icon className="w-4 h-4" /> {label}</button>))}
      </div>
      {notice && (<div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>{notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}

      {tab === 'home' && dash && (
        <div className="space-y-4">
          <h2 className="text-base font-bold text-slate-900">Welcome, {dash.name} <span className="font-mono text-slate-400 text-xs">{dash.mr_number}</span></h2>
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4"><Card label="Reports available" value={dash.reports_available} /><Card label="Results to discuss with your doctor" value={dash.flagged_results} /><Card label="Orders in progress" value={dash.orders_in_progress} />
            <Card label="Next home visit" value={dash.next_home_visit ? new Date(dash.next_home_visit.slot).toLocaleString() : 'None booked'} /></div>
          <p className="text-xs text-slate-500">Results are not medical advice. Please discuss them with your doctor.</p>
        </div>)}

      {tab === 'reports' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6">
          <table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Date</th><th className="py-2 px-3">Order</th><th className="py-2 px-3">Tests</th><th className="py-2 px-3">Flags</th><th className="py-2 px-3">Actions</th></tr></thead>
            <tbody className="divide-y">{reports.length === 0 && <tr><td colSpan={5} className="py-4 text-center text-slate-400">No released reports yet.</td></tr>}
              {reports.map((r) => (<tr key={r.order_id}><td className="py-2 px-3">{new Date(r.date).toLocaleDateString()}</td><td className="py-2 px-3 font-mono">{r.order_number}</td><td className="py-2 px-3">{r.tests.join(', ')}</td><td className="py-2 px-3">{r.flagged ? `${r.flagged} outside range` : 'None'}</td>
                <td className="py-2 px-3 flex gap-2"><button className={btnCls} onClick={() => open(r.order_id)}>Open PDF</button><button className={ghostCls} onClick={() => share(r.order_id)}><Link2 className="inline w-3.5 h-3.5 mr-1" />48 hour doctor link</button></td></tr>))}</tbody></table>
        </div>)}

      {tab === 'trends' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6"><table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Test</th><th className="py-2 px-3">Latest</th><th className="py-2 px-3">Previous</th><th className="py-2 px-3">Range</th><th className="py-2 px-3">Trend</th><th className="py-2 px-3">History</th></tr></thead>
          <tbody className="divide-y">{bio.length === 0 && <tr><td colSpan={6} className="py-4 text-center text-slate-400">Trends appear after your first released report.</td></tr>}
            {bio.map((b) => (<tr key={b.analyte_id}><td className="py-2 px-3 font-bold">{b.analyte}</td><td className={`py-2 px-3 font-mono ${b.abnormal ? 'text-amber-700 font-bold' : ''}`}>{b.latest} {b.unit}</td><td className="py-2 px-3 font-mono">{b.previous ?? '-'}</td><td className="py-2 px-3 font-mono">{b.range || '-'}</td><td className={`py-2 px-3 font-bold ${TREND_TONE[b.trend] || ''}`}>{b.trend}</td><td className="py-2 px-3"><Spark points={b.points} /></td></tr>))}</tbody></table></div>)}

      {tab === 'billing' && bill && (
<div className="space-y-4">
  <div className="grid grid-cols-3 gap-3"><Card label="Billed" value={money(bill.total_billed)} /><Card label="Paid" value={money(bill.total_paid)} /><Card label="Outstanding" value={money(bill.total_dues)} /></div>
  <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6"><table className="w-full text-left text-xs"><thead className="bg-slate-50 border-b text-slate-600 font-semibold"><tr><th className="py-2 px-3">Invoice</th><th className="py-2 px-3">Date</th><th className="py-2 px-3">Net</th><th className="py-2 px-3">Paid</th><th className="py-2 px-3">Dues</th></tr></thead>
    <tbody className="divide-y">{bill.invoices.length === 0 && <tr><td colSpan="5" className="py-4 text-center text-slate-400">No invoices yet.</td></tr>}{bill.invoices.map((i) => (<tr key={i.invoice_number}><td className="py-2 px-3 font-mono">{i.invoice_number}</td><td className="py-2 px-3">{i.date}</td><td className="py-2 px-3">{money(i.net)}</td><td className="py-2 px-3">{money(i.paid)}</td><td className="py-2 px-3">{money(i.dues)}</td></tr>))}</tbody></table></div>
  <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3"><h3 className="font-bold text-sm">My documents</h3>
    <div className="flex gap-2 items-end"><Field label="Type"><select className={inputCls} value={docKind} onChange={(e) => setDocKind(e.target.value)}><option value="ID_CARD">ID card</option><option value="INSURANCE">Insurance card</option><option value="OTHER">Other</option></select></Field><Field label="File (PDF, PNG or JPEG, up to 3 MB)"><input type="file" accept=".pdf,.png,.jpg,.jpeg" className={inputCls} onChange={upload} /></Field></div>
    <ul className="text-xs divide-y">{docs.map((d) => (<li key={d.id} className="py-2 flex justify-between"><span>{d.kind}: {d.name}</span><button className={ghostCls} onClick={() => downloadPatientDocument(d.id, d.name)}>Download</button></li>))}</ul></div>
</div>)}
{tab === 'book' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
            <h3 className="font-bold text-base">Book a home blood draw</h3>
            <div className="grid grid-cols-2 gap-2">{profiles.map((p) => (<label key={p.id} className="flex items-center gap-2 p-2 border rounded-lg bg-slate-50 text-xs"><input type="checkbox" checked={picked.includes(p.id)} onChange={() => setPicked(picked.includes(p.id) ? picked.filter((x) => x !== p.id) : [...picked, p.id])} />{p.name}<span className="ml-auto font-mono">{money(p.standard_price)}</span></label>))}</div>
            <Field label="Date"><input type="date" className={inputCls} value={date} onChange={(e) => { setDate(e.target.value); setSlot(''); loadSlots(e.target.value); }} /></Field>
            <div className="flex flex-wrap gap-2">{slots.map((s) => (<button key={s.hour} type="button" disabled={!s.available || !s.bookable} onClick={() => setSlot(s.slot)} className={`px-2 py-1 rounded border text-xs ${slot === s.slot ? 'bg-teal-600 text-white' : 'bg-white'} disabled:opacity-40`}>{String(s.hour).padStart(2, '0')}:00 ({s.available} left)</button>))}</div>
            <Field label="Full pick-up address"><textarea className={inputCls + ' h-16'} value={address} onChange={(e) => setAddress(e.target.value)} /></Field>
            <div className="text-xs">Tests {money(total)} + home visit fee {money(fee)} (free above PKR 3,000) = <b>{money(total + fee)}</b>, paid to the phlebotomist at your door.</div>
            <button className={btnCls} disabled={!picked.length || !slot || address.trim().length < 10} onClick={book}>Confirm booking</button>
          </div>
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
            <h3 className="font-bold text-base">My visits</h3>
            {bookings.length === 0 && <div className="text-xs text-slate-400">No bookings.</div>}
            {bookings.map((b) => (<div key={b.id} className="border rounded-lg p-3 text-xs space-y-1"><div className="flex justify-between"><b>{new Date(b.slot).toLocaleString()}</b><span>{b.status}</span></div><div>{b.address}</div>
              <div className="flex gap-2">{['ASSIGNED', 'EN_ROUTE', 'ARRIVED'].includes(b.status) && <button className={ghostCls} onClick={() => doTrack(b.id)}><MapPin className="inline w-3.5 h-3.5 mr-1" />Track</button>}{['REQUESTED', 'ASSIGNED'].includes(b.status) && <button className={ghostCls} onClick={() => cancel(b.id)}>Cancel</button>}</div></div>))}
            {track && (<div className="bg-slate-50 rounded-lg p-3 text-xs space-y-1" aria-live="polite"><b>Visit {track.id}: {track.status}</b>{track.phlebotomist && <div>Phlebotomist: {track.phlebotomist}</div>}
              {track.latitude != null ? (<div>Last position {new Date(track.location_updated_at).toLocaleTimeString()}: <a className="underline text-teal-700" target="_blank" rel="noreferrer" href={`https://www.google.com/maps/search/?api=1&query=${track.latitude},${track.longitude}`}>open map</a></div>) : <div>Position appears once the phlebotomist is on the way. Updates every 15 seconds.</div>}</div>)}
          </div>
        </div>)}
    </div>
  );
}
