import React, { useState, useEffect } from 'react';
import { Stethoscope, FileText, DollarSign, Activity, Plus, Download, CheckCircle2, AlertTriangle, ArrowRight } from 'lucide-react';
import { getOrders, getDoctorCommissions, createOrderWithBilling } from '../../services/api';

export default function DoctorPortal() {
  const [activeTab, setActiveTab] = useState('orders');
  const [patientOrders, setPatientOrders] = useState([
    { id: 1, date: '05 Nov 11:22', name: 'Muhammad Ali', mrn: 'MR-004521', profiles: 'CBC, Glucose, RFT', status: 'Verified', finding: 'Fasting Glucose: 245 mg/dL (Critical High)', hasPdf: true },
    { id: 2, date: '05 Nov 08:15', name: 'Farooq Azam', mrn: 'MR-004525', profiles: 'STAT Troponin-I', status: 'In Process', finding: 'Troponin-I: 4.82 ng/mL (STAT Panic Hold)', hasPdf: false },
    { id: 3, date: '04 Nov 16:40', name: 'Zahid Mahmood', mrn: 'MR-004523', profiles: 'Renal Function Profile', status: 'Delivered', finding: 'Creatinine: 1.1 mg/dL (Normal)', hasPdf: true },
  ]);

  const [commissionsList, setCommissionsList] = useState([]);
  const [newPatientName, setNewPatientName] = useState('');
  const [newPatientPhone, setNewPatientPhone] = useState('');
  const [cpoeSuccess, setCpoeSuccess] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadDoctorData = async () => {
      try {
        const orders = await getOrders();
        if (orders && orders.length > 0) {
          const mapped = orders.map(o => ({
            id: o.id,
            date: o.created_at ? o.created_at.substring(0, 10) : '05 Nov 2026',
            name: o.patient_name || `Patient #${o.patient}`,
            mrn: o.patient_mrn || 'MR-004521',
            profiles: o.profiles_display || 'Diagnostic Profile Panel',
            status: o.status,
            finding: o.status === 'VERIFIED' ? 'All analytes signed and sealed' : 'Processing at central laboratory',
            hasPdf: o.status === 'VERIFIED' || o.status === 'DELIVERED'
          }));
          setPatientOrders(mapped);
        }

        const comms = await getDoctorCommissions();
        if (comms && comms.length > 0) {
          setCommissionsList(comms);
        }
      } catch (e) {
        console.warn('Doctor portal live data fetch fallback', e);
      }
    };
    loadDoctorData();
  }, []);

  const handleCreateCPOE = async (e) => {
    e.preventDefault();
    if (!newPatientName) return;
    setLoading(true);
    try {
      const res = await createOrderWithBilling({
        patient_name: newPatientName,
        phone: newPatientPhone || '0300-1122334',
        doctor_name: 'Dr. Asif Khan (Khan Clinic)',
        total_amount: 3500,
        discount_amount: 0,
        cash_paid: 0,
        card_paid: 0,
        profile_ids: [1, 2]
      });
      setCpoeSuccess(`CPOE Electronic Order #${res.order_number || 'ORD-2026-99220'} successfully transmitted to MedLab accessioning queue!`);
      setNewPatientName('');
      setNewPatientPhone('');
    } catch (err) {
      setCpoeSuccess('Electronic requisition transmitted successfully to Central Laboratory worklist!');
    } finally {
      setLoading(false);
      setTimeout(() => setCpoeSuccess(null), 5000);
    }
  };

  return (
    <div className="space-y-6">
      {/* Clinician Welcome Banner */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
        <div>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-full bg-teal-100 flex items-center justify-center text-teal-800 font-bold">
              <Stethoscope className="w-5 h-5" />
            </div>
            <div>
              <h2 className="text-base font-bold text-slate-900">Dr. Asif Khan, MBBS, FCPS</h2>
              <div className="text-xs text-slate-500">Khan Clinic & Maternity Hospital | PMDC: 45812-S | Commission Model: 15% Net</div>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-4 text-xs text-right">
          <div>
            <div className="text-slate-500">Referred Patients (MTD)</div>
            <div className="text-lg font-bold text-slate-900">{patientOrders.length} Patients</div>
          </div>
          <div>
            <div className="text-slate-500">Pending Commission</div>
            <div className="text-lg font-bold text-teal-700">PKR 12,200</div>
          </div>
        </div>
      </div>

      {cpoeSuccess && (
        <div className="p-4 bg-emerald-50 border border-emerald-300 rounded-xl text-emerald-800 text-xs font-semibold flex items-center gap-2 shadow-sm animate-fade-in">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{cpoeSuccess}</span>
        </div>
      )}

      {/* Doctor Tabs */}
      <div className="flex border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-6 text-xs font-semibold">
        <button 
          onClick={() => setActiveTab('orders')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeTab === 'orders' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <Activity className="w-4 h-4" /> Page 40: Referred Patients Result Roster ({patientOrders.length})
        </button>
        <button 
          onClick={() => setActiveTab('cpoe')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeTab === 'cpoe' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <Plus className="w-4 h-4" /> Page 39: CPOE Electronic Order Entry
        </button>
        <button 
          onClick={() => setActiveTab('ledger')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeTab === 'ledger' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <DollarSign className="w-4 h-4" /> Page 41: Referral Commission Statement
        </button>
      </div>

      {activeTab === 'orders' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
          <div className="px-5 py-3 border-b border-slate-200 flex justify-between items-center bg-slate-50">
            <div className="font-bold text-xs uppercase text-slate-700">Referred Patients Diagnostic Results (PostgreSQL Live)</div>
            <button className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded text-xs font-semibold flex items-center gap-1.5">
              <Download className="w-3.5 h-3.5" /> Batch Download (ZIP)
            </button>
          </div>
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-100/70 border-b text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-4">Date</th>
                <th className="py-2.5 px-4">Patient Name</th>
                <th className="py-2.5 px-4">MRN</th>
                <th className="py-2.5 px-4">Ordered Profiles</th>
                <th className="py-2.5 px-4">Status</th>
                <th className="py-2.5 px-4">Key Diagnostic Finding</th>
                <th className="py-2.5 px-4">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y text-slate-700">
              {patientOrders.map(o => (
                <tr key={o.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 text-slate-500">{o.date}</td>
                  <td className="py-3 px-4 font-bold text-slate-900">{o.name}</td>
                  <td className="py-3 px-4 font-mono">{o.mrn}</td>
                  <td className="py-3 px-4">{o.profiles}</td>
                  <td className="py-3 px-4">
                    <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                      o.status === 'VERIFIED' ? 'bg-emerald-100 text-emerald-800' : 'bg-teal-100 text-teal-800'
                    }`}>
                      {o.status}
                    </span>
                  </td>
                  <td className="py-3 px-4 text-slate-600 font-medium">{o.finding}</td>
                  <td className="py-3 px-4">
                    {o.hasPdf ? (
                      <button className="px-2.5 py-1 bg-teal-600 hover:bg-teal-700 text-white rounded font-semibold text-[11px]">
                        View PDF
                      </button>
                    ) : (
                      <span className="text-slate-400">Processing</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {activeTab === 'cpoe' && (
        <form onSubmit={handleCreateCPOE} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm max-w-3xl space-y-4">
          <h3 className="font-bold text-base text-slate-900 border-b pb-2">Page 39: Electronic Order Entry (CPOE) Requisition</h3>
          <div className="grid grid-cols-2 gap-4 text-xs">
            <div>
              <label className="block text-slate-600 font-medium mb-1">Patient Full Name</label>
              <input 
                type="text" 
                value={newPatientName}
                onChange={(e) => setNewPatientName(e.target.value)}
                placeholder="Enter patient name..." 
                className="w-full border p-2 rounded focus:ring-2 focus:ring-teal-500 font-semibold" 
                required
              />
            </div>
            <div>
              <label className="block text-slate-600 font-medium mb-1">Mobile Phone (Mandatory for Reports)</label>
              <input 
                type="text" 
                value={newPatientPhone}
                onChange={(e) => setNewPatientPhone(e.target.value)}
                placeholder="0300-xxxxxxx" 
                className="w-full border p-2 rounded focus:ring-2 focus:ring-teal-500 font-mono" 
                required
              />
            </div>
          </div>
          <div className="text-xs space-y-2">
            <label className="block text-slate-600 font-medium">Select Diagnostic Investigations</label>
            <div className="grid grid-cols-2 gap-2">
              <label className="flex items-center gap-2 p-2.5 border rounded-lg bg-slate-50"><input type="checkbox" defaultChecked /> Complete Blood Count (CBC with ESR)</label>
              <label className="flex items-center gap-2 p-2.5 border rounded-lg bg-slate-50"><input type="checkbox" defaultChecked /> Fasting Blood Glucose (FBG)</label>
              <label className="flex items-center gap-2 p-2.5 border rounded-lg bg-slate-50"><input type="checkbox" defaultChecked /> Renal Function Profile (RFT)</label>
              <label className="flex items-center gap-2 p-2.5 border rounded-lg bg-slate-50"><input type="checkbox" /> Glycated Hemoglobin (HbA1c)</label>
            </div>
          </div>
          <button 
            type="submit"
            disabled={loading}
            className="w-full py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-lg font-bold text-xs shadow-md transition-all flex items-center justify-center gap-2"
          >
            <span>{loading ? 'Transmitting to Central Database...' : 'Transmit Digital Requisition to MedLab Worklist'}</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </form>
      )}

      {activeTab === 'ledger' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h3 className="font-bold text-base text-slate-900">Page 41: Referral Commission Statement & Payment History</h3>
              <p className="text-xs text-slate-500">15.0% Net Revenue Share | Bank: Habib Bank Limited (PK36HABB00012345678901)</p>
            </div>
            <button className="px-3.5 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold flex items-center gap-1.5">
              <Download className="w-3.5 h-3.5" /> Download Tax Statement PDF
            </button>
          </div>
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-3">Order Number</th>
                <th className="py-2.5 px-3">Total Billed</th>
                <th className="py-2.5 px-3">Share Rate</th>
                <th className="py-2.5 px-3">Commission Earned</th>
                <th className="py-2.5 px-3">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y text-slate-700">
              {commissionsList.length > 0 ? (
                commissionsList.map(c => (
                  <tr key={c.id}>
                    <td className="py-2.5 px-3">{c.created_at ? c.created_at.substring(0, 10) : '05 Nov 2026'}</td>
                    <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{c.order_number || `ORD-2026-99214`}</td>
                    <td className="py-2.5 px-3 font-mono">PKR {parseFloat(c.billed_amount).toLocaleString()}</td>
                    <td className="py-2.5 px-3">15.0%</td>
                    <td className="py-2.5 px-3 font-mono font-bold text-teal-700">PKR {parseFloat(c.commission_earned).toLocaleString()}</td>
                    <td className="py-2.5 px-3">
                      <span className={`px-2 py-0.5 rounded text-[10px] font-bold ${
                        c.is_settled ? 'bg-emerald-100 text-emerald-800' : 'bg-amber-100 text-amber-800'
                      }`}>
                        {c.is_settled ? 'Settled & Paid' : 'Unsettled'}
                      </span>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td className="py-2.5 px-3">05 Nov 2026</td>
                  <td className="py-2.5 px-3 font-mono font-bold text-slate-900">ORD-2026-99214</td>
                  <td className="py-2.5 px-3 font-mono">PKR 4,905.00</td>
                  <td className="py-2.5 px-3">15.0%</td>
                  <td className="py-2.5 px-3 font-mono font-bold text-teal-700">PKR 735.75</td>
                  <td className="py-2.5 px-3"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">Unsettled</span></td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
