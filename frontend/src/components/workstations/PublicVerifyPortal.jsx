import React, { useState, useEffect } from 'react';
import { ShieldCheck, ShieldAlert, SearchX, FileDown } from 'lucide-react';
import { verifyReportCode, reportFraud, openCertificate } from '../../services/api';

const inputCls = 'w-full px-3 py-2 border border-slate-300 rounded-lg text-sm font-mono uppercase focus:ring-2 focus:ring-amber-500';

const formatCode = (raw) => {
  const c = raw.toUpperCase().replace(/[^A-Z0-9]/g, '').replace(/^MED/, '').slice(0, 8);
  return c.length > 4 ? `MED-${c.slice(0, 4)}-${c.slice(4)}` : c ? `MED-${c}` : '';
};

export default function PublicVerifyPortal({ initialCode = '', standalone = false }) {
  const [code, setCode] = useState(initialCode);
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [fraud, setFraud] = useState(null);
  const [note, setNote] = useState(null);

  const check = async (c = code) => {
    setBusy(true); setNote(null);
    const r = await verifyReportCode(c);
    setBusy(false);
    setResult(r.success ? r.data : { status: 'NOT_FOUND', message: r.error === 'Unable to reach the server.' ? r.error : 'No report matches this code.' });
  };
  useEffect(() => { if (initialCode) check(initialCode); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  const sendFraud = async (e) => {
    e.preventDefault();
    const r = await reportFraud({ code, contact: fraud.contact, description: fraud.description });
    if (r.success) { setNote(r.data.message); setFraud(null); } else setNote(r.error);
  };

  const body = (
    <div className="max-w-xl mx-auto space-y-4">
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-3">
        <h1 className="text-lg font-bold text-slate-900">Verify a MedLab report</h1>
        <p className="text-xs text-slate-500">Enter the code printed under the QR code on the report (format MED-XXXX-XXXX). Results are never shown here. Only whether the report is genuine and unaltered.</p>
        <form onSubmit={(e) => { e.preventDefault(); check(); }} className="flex gap-2">
          <input aria-label="Report code" className={inputCls} placeholder="MED-XXXX-XXXX" value={code} onChange={(e) => setCode(formatCode(e.target.value))} />
          <button disabled={busy || code.length < 13} className="px-4 py-2 bg-amber-500 hover:bg-amber-600 disabled:opacity-50 text-white rounded-lg text-xs font-bold">Verify</button>
        </form>
      </div>
      {result && (
        <div role="status" className={`rounded-xl border p-6 space-y-2 ${result.status === 'VERIFIED' ? 'bg-emerald-50 border-emerald-300' : 'bg-rose-50 border-rose-300'}`}>
          <div className="flex items-center gap-2 font-bold text-sm">
            {result.status === 'VERIFIED' ? <ShieldCheck className="w-5 h-5 text-emerald-700" /> : result.status === 'NOT_FOUND' ? <SearchX className="w-5 h-5 text-rose-700" /> : <ShieldAlert className="w-5 h-5 text-rose-700" />}
            {result.status === 'VERIFIED' ? 'Official verified record' : result.status === 'NOT_FOUND' ? 'No matching report' : 'Integrity check failed'}
          </div>
          <p className="text-xs">{result.message}</p>
          {result.facility && (<dl className="text-xs grid grid-cols-3 gap-y-1">
            <dt className="text-slate-500">Issued by</dt><dd className="col-span-2">{result.facility}</dd>
            <dt className="text-slate-500">Patient</dt><dd className="col-span-2">{result.patient}</dd>
            <dt className="text-slate-500">Collected</dt><dd className="col-span-2">{result.collected_on}</dd>
            <dt className="text-slate-500">Verified by</dt><dd className="col-span-2">{result.pathologist || '-'}</dd>
            <dt className="text-slate-500">Tests</dt><dd className="col-span-2">{result.tests}</dd>
            <dt className="text-slate-500">SHA-256</dt><dd className="col-span-2 font-mono break-all">{result.hash}</dd></dl>)}
          {result.facility && <button className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 rounded-lg text-xs font-semibold" onClick={() => openCertificate(code)}><FileDown className="inline w-3.5 h-3.5 mr-1" />Verification certificate (PDF)</button>}
        </div>)}
      <div className="text-center">
        <button className="text-xs underline text-slate-600" onClick={() => setFraud(fraud ? null : { contact: '', description: '' })}>Report a suspected altered report</button>
      </div>
      {fraud && (
        <form onSubmit={sendFraud} className="bg-white rounded-xl border p-5 space-y-2">
          <input aria-label="Your contact" required placeholder="Your phone or email" className="w-full px-3 py-2 border rounded-lg text-xs" value={fraud.contact} onChange={(e) => setFraud({ ...fraud, contact: e.target.value })} />
          <textarea aria-label="What did you notice" required minLength={10} placeholder="What did you notice?" className="w-full px-3 py-2 border rounded-lg text-xs h-20" value={fraud.description} onChange={(e) => setFraud({ ...fraud, description: e.target.value })} />
          <button className="px-3 py-1.5 bg-rose-600 text-white rounded-lg text-xs font-semibold">Send to compliance</button>
        </form>)}
      {note && <div role="status" className="text-xs text-center text-slate-700">{note}</div>}
    </div>
  );
  return standalone ? <div className="min-h-screen bg-slate-100 p-6">{body}</div> : body;
}
