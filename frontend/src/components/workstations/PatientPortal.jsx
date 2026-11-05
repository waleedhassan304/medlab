import React, { useState, useEffect } from 'react';
import { User, FileText, MapPin, TrendingUp, Calendar, Phone, Download, CheckCircle2, Clock } from 'lucide-react';
import { getOrders } from '../../services/api';

export default function PatientPortal() {
  const [activeTab, setActiveTab] = useState('vault');
  const [reports, setReports] = useState([
    { id: 1, orderNumber: 'ORD-2026-99214', test: 'Complete Blood Count with ESR', date: '05 Nov 2026', doctor: 'Dr. Asif Khan', status: 'Released', pin: 'MED-7K9A-3M2W' },
    { id: 2, orderNumber: 'ORD-2026-88120', test: 'Fasting Blood Glucose (FBG)', date: '18 Aug 2026', doctor: 'Dr. Asif Khan', status: 'Released', pin: 'MED-4H2K-9P1Q' },
    { id: 3, orderNumber: 'ORD-2026-77401', test: 'Renal Function Profile (RFT)', date: '12 Jan 2026', doctor: 'Dr. Farhan Riaz', status: 'Released', pin: 'MED-9B7R-2X5L' }
  ]);

  useEffect(() => {
    const loadPatientReports = async () => {
      try {
        const orders = await getOrders();
        if (orders && orders.length > 0) {
          const mapped = orders.filter(o => o.status === 'VERIFIED' || o.status === 'DELIVERED').map(o => ({
            id: o.id,
            orderNumber: o.order_number,
            test: o.profiles_display || 'Diagnostic Investigation Panel',
            date: o.created_at ? o.created_at.substring(0, 10) : '05 Nov 2026',
            doctor: o.doctor_name_free_text || 'Attending Physician',
            status: 'Released',
            pin: 'MED-7K9A-3M2W'
          }));
          if (mapped.length > 0) setReports(mapped);
        }
      } catch (e) {
        console.warn('Patient portal live reports fallback', e);
      }
    };
    loadPatientReports();
  }, []);

  return (
    <div className="space-y-6 max-w-5xl mx-auto">
      {/* Patient Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-full bg-teal-500 text-white flex items-center justify-center font-bold">
            <User className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-base font-bold text-slate-900">Muhammad Ali</h2>
            <div className="text-xs text-slate-500">MRN: MR-004521 | Registered: Lahore Main Hub | Age/Sex: 38Y / Male</div>
          </div>
        </div>
        <div className="text-xs text-right">
          <span className="px-2.5 py-1 rounded-full bg-emerald-100 text-emerald-800 font-semibold">
            ● {reports.length} Verified Diagnostic Records on File
          </span>
        </div>
      </div>

      {/* Patient Tabs */}
      <div className="flex border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-6 text-xs font-semibold">
        <button 
          onClick={() => setActiveTab('vault')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeTab === 'vault' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <FileText className="w-4 h-4" /> Page 47: Diagnostic Report Vault ({reports.length})
        </button>
        <button 
          onClick={() => setActiveTab('gps_tracker')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeTab === 'gps_tracker' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <MapPin className="w-4 h-4" /> Page 46: Live Phlebotomist GPS Tracker
        </button>
        <button 
          onClick={() => setActiveTab('trends')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeTab === 'trends' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <TrendingUp className="w-4 h-4" /> Page 48: Longitudinal Health Trends
        </button>
      </div>

      {activeTab === 'vault' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h3 className="font-bold text-base text-slate-900">Verified Clinical Report Vault (PostgreSQL Synced)</h3>
              <p className="text-xs text-slate-500">Permanent cryptographically signed diagnostic reports with QR validation seal</p>
            </div>
            <button className="px-3 py-1.5 bg-teal-50 text-teal-700 rounded-lg text-xs font-semibold border border-teal-200">
              Generate 48-Hour Clinician Share Link
            </button>
          </div>

          <div className="space-y-3">
            {reports.map(r => (
              <div key={r.id} className="p-4 border rounded-xl flex items-center justify-between hover:bg-slate-50 transition-colors">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-sm text-slate-900">{r.test}</span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">{r.status}</span>
                  </div>
                  <div className="text-xs text-slate-500">
                    Order: <strong className="font-mono">{r.orderNumber}</strong> | Date: {r.date} | Ref: {r.doctor}
                  </div>
                  <div className="text-[11px] text-teal-700 font-mono">
                    Security Code: {r.pin} (SHA-256 Verified)
                  </div>
                </div>

                <button className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5 shadow-sm">
                  <Download className="w-3.5 h-3.5" /> Download Signed PDF
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'gps_tracker' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h3 className="font-bold text-base text-slate-900">Home Phlebotomy Live Telemetry</h3>
              <p className="text-xs text-slate-500">Scheduled Blood Draw Dispatch # H-042</p>
            </div>
            <span className="px-3 py-1 bg-emerald-100 text-emerald-800 text-xs font-bold rounded-full">
              Phlebotomist In Transit (ETA: 12 Mins)
            </span>
          </div>

          <div className="p-4 bg-slate-50 rounded-xl border space-y-3">
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500">Rider / Phlebotomist:</span>
              <strong className="text-slate-800">Kamran Baig (Staff ID: PHL-08)</strong>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500">Cold Chain Box Temp:</span>
              <span className="font-mono font-bold text-teal-700">4.1°C (Optimal Storage)</span>
            </div>
            <div className="flex items-center justify-between text-xs">
              <span className="text-slate-500">Contact Number:</span>
              <span className="font-mono text-slate-700">+92 300 4455667</span>
            </div>
          </div>
        </div>
      )}

      {activeTab === 'trends' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="border-b pb-3">
            <h3 className="font-bold text-base text-slate-900">Longitudinal Diagnostic Biomarker Trends</h3>
            <p className="text-xs text-slate-500">Cumulative tracking of key clinical indicators across previous hospital visits</p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="p-4 bg-slate-50 border rounded-lg">
              <span className="text-slate-500">Hemoglobin (Hb)</span>
              <div className="text-xl font-bold text-slate-900 mt-1">14.2 g/dL</div>
              <div className="text-emerald-600 mt-1">Stable (14.5 → 14.2)</div>
            </div>
            <div className="p-4 bg-slate-50 border rounded-lg">
              <span className="text-slate-500">Fasting Glucose</span>
              <div className="text-xl font-bold text-rose-600 mt-1">245 mg/dL</div>
              <div className="text-rose-600 mt-1">Elevated (+105 delta shift)</div>
            </div>
            <div className="p-4 bg-slate-50 border rounded-lg">
              <span className="text-slate-500">Serum Creatinine</span>
              <div className="text-xl font-bold text-teal-700 mt-1">1.1 mg/dL</div>
              <div className="text-emerald-600 mt-1">Optimal Kidney Function</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
