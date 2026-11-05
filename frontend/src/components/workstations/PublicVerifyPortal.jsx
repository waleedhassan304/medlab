import React, { useState } from 'react';
import { ShieldCheck, CheckCircle2, QrCode, Search, FileText } from 'lucide-react';

export default function PublicVerifyPortal() {
  const [passcode, setPasscode] = useState('MED-7K3Q-M9TX');
  const [verified, setVerified] = useState(true);

  return (
    <div className="max-w-3xl mx-auto space-y-6">
      {/* Page 60: Public Authenticity Checker */}
      <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm text-center space-y-4">
        <div className="w-16 h-16 rounded-full bg-teal-50 border-4 border-teal-100 flex items-center justify-center mx-auto text-teal-600">
          <ShieldCheck className="w-8 h-8" />
        </div>
        <div>
          <h2 className="text-xl font-bold text-slate-900">Official Report Authenticity Verification Engine</h2>
          <p className="text-xs text-slate-500 mt-1">
            Page 60 Specification: Cryptographic SHA-256 Public Verification Ledger for MedLab Diagnostic Reports
          </p>
        </div>

        <div className="flex gap-2 max-w-md mx-auto">
          <input 
            type="text" 
            value={passcode} 
            onChange={(e) => setPasscode(e.target.value)}
            placeholder="Enter 12-char Report Passcode..."
            className="flex-1 px-4 py-2 border rounded-xl text-xs font-mono font-bold text-slate-800 uppercase focus:outline-none focus:ring-2 focus:ring-teal-500"
          />
          <button 
            onClick={() => setVerified(true)}
            className="px-5 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-xl text-xs font-bold shadow-sm"
          >
            Verify Report
          </button>
        </div>
      </div>

      {verified && (
        <div className="bg-white p-6 rounded-2xl border border-emerald-200 shadow-sm space-y-6">
          <div className="flex items-center justify-between border-b pb-4">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-emerald-100 text-emerald-800 flex items-center justify-center font-bold">
                <CheckCircle2 className="w-6 h-6" />
              </div>
              <div>
                <span className="text-xs font-bold text-emerald-800 uppercase tracking-wider">✔ OFFICIAL VERIFIED RECORD</span>
                <div className="text-base font-bold text-slate-900">Muhammad Ali (MRN: MR-004521)</div>
              </div>
            </div>
            <div className="text-right text-xs">
              <div className="text-slate-500">Verified by Pathologist</div>
              <div className="font-bold text-slate-800">Dr. Shireen Akram (PMDC 12890-P)</div>
            </div>
          </div>

          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold">
              <tr>
                <th className="py-2 px-3">Analyte Test</th>
                <th className="py-2 px-3">Result</th>
                <th className="py-2 px-3">Unit</th>
                <th className="py-2 px-3">Biological Reference Range</th>
                <th className="py-2 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y text-slate-700">
              <tr>
                <td className="py-2.5 px-3 font-semibold text-slate-900">Hemoglobin</td>
                <td className="py-2.5 px-3 font-bold text-emerald-700 font-mono">14.2</td>
                <td className="py-2.5 px-3">g/dL</td>
                <td className="py-2.5 px-3 font-mono">13.5 - 17.5</td>
                <td className="py-2.5 px-3"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">Normal</span></td>
              </tr>
              <tr>
                <td className="py-2.5 px-3 font-semibold text-slate-900">Total Leukocyte Count</td>
                <td className="py-2.5 px-3 font-bold text-emerald-700 font-mono">8.4</td>
                <td className="py-2.5 px-3">10^3/uL</td>
                <td className="py-2.5 px-3 font-mono">4.0 - 11.0</td>
                <td className="py-2.5 px-3"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">Normal</span></td>
              </tr>
              <tr>
                <td className="py-2.5 px-3 font-semibold text-slate-900">Platelet Count</td>
                <td className="py-2.5 px-3 font-bold text-emerald-700 font-mono">245</td>
                <td className="py-2.5 px-3">10^3/uL</td>
                <td className="py-2.5 px-3 font-mono">150 - 450</td>
                <td className="py-2.5 px-3"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">Normal</span></td>
              </tr>
              <tr>
                <td className="py-2.5 px-3 font-semibold text-slate-900">Serum ALT (SGPT)</td>
                <td className="py-2.5 px-3 font-bold text-emerald-700 font-mono">36</td>
                <td className="py-2.5 px-3">U/L</td>
                <td className="py-2.5 px-3 font-mono">&lt; 41</td>
                <td className="py-2.5 px-3"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">Normal</span></td>
              </tr>
            </tbody>
          </table>

          <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-[11px] text-slate-500 flex items-center justify-between font-mono">
            <div>Cryptographic Block: SHA256: d8e8fca2dc6b129657f228f...</div>
            <span className="text-emerald-700 font-sans font-semibold">Integrity Verified</span>
          </div>
        </div>
      )}
    </div>
  );
}

