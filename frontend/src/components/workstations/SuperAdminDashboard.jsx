import React, { useState, useEffect } from 'react';
import { 
  Building2, Activity, ShieldCheck, DollarSign, Cpu, FileText, 
  Search, Plus, CheckCircle2, AlertTriangle, ArrowUpRight, ArrowDownRight, RefreshCw, Key, Save, Percent
} from 'lucide-react';
import { getDashboardStats, getBranches, getProfiles, updateProfileDiscountPolicy } from '../../services/api';

export default function SuperAdminDashboard() {
  const [activeSubTab, setActiveSubTab] = useState('enterprise_kpis');
  const [stats, setStats] = useState({
    total_patients: 1428,
    total_orders: 1428,
    today_orders: 480,
    verified_orders: 395,
    critical_holds: 2,
    total_revenue: 2845900,
    branches_active: 5,
    system_uptime: "99.98%",
    avg_tat_minutes: 54
  });

  const [branchesList, setBranchesList] = useState([]);
  const [profilesList, setProfilesList] = useState([]);
  const [policyUpdates, setPolicyUpdates] = useState({});
  const [policySaving, setPolicySaving] = useState({});
  const [policySuccess, setPolicySuccess] = useState(null);

  useEffect(() => {
    const fetchLiveStats = async () => {
      try {
        const [liveStats, liveBranches, liveProfs] = await Promise.all([
          getDashboardStats(),
          getBranches(),
          getProfiles()
        ]);
        if (liveStats) setStats(liveStats);
        if (liveBranches && liveBranches.length > 0) setBranchesList(liveBranches);
        if (liveProfs && liveProfs.length > 0) {
          setProfilesList(liveProfs);
          const initPolicy = {};
          liveProfs.forEach(p => {
            initPolicy[p.id] = p.max_discount_percentage || 20;
          });
          setPolicyUpdates(initPolicy);
        }
      } catch (e) {
        console.warn('Live stats fetch fallback', e);
      }
    };
    fetchLiveStats();
  }, []);

  const handleSaveDiscountPolicy = async (profileId, profileName) => {
    const newLimit = parseFloat(policyUpdates[profileId]);
    if (isNaN(newLimit) || newLimit < 0 || newLimit > 100) {
      alert('Please enter a valid percentage between 0 and 100.');
      return;
    }
    setPolicySaving({ ...policySaving, [profileId]: true });
    try {
      const res = await updateProfileDiscountPolicy(profileId, newLimit);
      if (res.success) {
        setPolicySuccess(`Enterprise Policy: Max discount for ${profileName} set to ${newLimit}%. Front Desk & Technicians are locked to this ceiling.`);
        setProfilesList(profilesList.map(p => p.id === profileId ? { ...p, max_discount_percentage: newLimit } : p));
      } else {
        alert(res.error || 'Failed to update policy.');
      }
    } catch (e) {
      alert('Error updating policy.');
    } finally {
      setPolicySaving({ ...policySaving, [profileId]: false });
      setTimeout(() => setPolicySuccess(null), 5000);
    }
  };

  return (
    <div className="space-y-6">
      {/* Sub-navigation tabs matching Pages 1-7 */}
      <div className="flex border-b border-slate-200 bg-white px-6 pt-3 rounded-t-xl gap-6 text-xs font-semibold">
        <button 
          onClick={() => setActiveSubTab('enterprise_kpis')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeSubTab === 'enterprise_kpis' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <Activity className="w-4 h-4" /> Page 1: Enterprise KPIs & Command Center
        </button>
        <button 
          onClick={() => setActiveSubTab('test_catalog')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeSubTab === 'test_catalog' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <FileText className="w-4 h-4" /> Page 2: Master Test Catalog Tree
        </button>
        <button 
          onClick={() => setActiveSubTab('commission_rules')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeSubTab === 'commission_rules' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <DollarSign className="w-4 h-4" /> Page 4: Commission Rules Engine
        </button>
        <button 
          onClick={() => setActiveSubTab('audit_log')}
          className={`pb-3 flex items-center gap-2 border-b-2 ${activeSubTab === 'audit_log' ? 'border-teal-600 text-teal-700' : 'border-transparent text-slate-500 hover:text-slate-800'}`}
        >
          <ShieldCheck className="w-4 h-4" /> Page 6: Immutable WORM Audit Log
        </button>
      </div>

      {policySuccess && (
        <div className="p-4 bg-purple-50 border border-purple-300 rounded-xl text-purple-900 text-xs font-semibold flex items-center gap-2 shadow-sm animate-fade-in">
          <CheckCircle2 className="w-5 h-5 text-purple-600 flex-shrink-0" />
          <span>{policySuccess}</span>
        </div>
      )}

      {activeSubTab === 'enterprise_kpis' && (
        <div className="space-y-6">
          {/* Executive KPI Ribbon */}
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase">Consolidated Gross Revenue</div>
              <div className="text-2xl font-bold text-slate-900 mt-2">PKR {Number(stats.total_revenue).toLocaleString()}</div>
              <div className="text-xs text-emerald-600 font-semibold flex items-center gap-1 mt-1">
                <ArrowUpRight className="w-3.5 h-3.5" /> +14.2% vs last Thursday
              </div>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase">Total Patient Accessions</div>
              <div className="text-2xl font-bold text-slate-900 mt-2">{stats.total_patients.toLocaleString()} Patients</div>
              <div className="text-xs text-slate-500 mt-1">
                {stats.today_orders} Today | {stats.verified_orders} Verified
              </div>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase">Turnaround Time (TAT)</div>
              <div className="text-2xl font-bold text-teal-700 mt-2">96.4% On-Time</div>
              <div className="text-xs text-slate-500 mt-1">
                Target ≥ 95.0% | Avg TAT: 2h 15m
              </div>
            </div>

            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
              <div className="text-xs font-semibold text-slate-500 uppercase">Specimen Rejection Rate</div>
              <div className="text-2xl font-bold text-emerald-600 mt-2">1.28%</div>
              <div className="text-xs text-slate-500 mt-1">
                63 rejected / 4,910 total tubes
              </div>
            </div>
          </div>

          {/* Branch Performance Matrix Table */}
          <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="px-5 py-3 border-b border-slate-200 flex justify-between items-center bg-slate-50">
              <div className="font-bold text-xs uppercase text-slate-700">Page 1: Multi-Branch Nationwide Performance Matrix</div>
              <span className="text-xs text-teal-700 font-semibold">14 Active Diagnostic Facilities</span>
            </div>
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-100/70 border-b text-slate-600 font-semibold">
                <tr>
                  <th className="py-2.5 px-4">Branch Identifier</th>
                  <th className="py-2.5 px-4">Location</th>
                  <th className="py-2.5 px-4">Staff Active</th>
                  <th className="py-2.5 px-4">Today's Patients</th>
                  <th className="py-2.5 px-4">Revenue (PKR)</th>
                  <th className="py-2.5 px-4">Avg TAT</th>
                  <th className="py-2.5 px-4">Rejection %</th>
                  <th className="py-2.5 px-4">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-slate-700">
                <tr className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-bold text-slate-900">LHR-HUB-01 (Main Processing)</td>
                  <td className="py-3 px-4">Jail Road, Lahore</td>
                  <td className="py-3 px-4">34 Clocked In</td>
                  <td className="py-3 px-4 font-semibold">480</td>
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">985,400</td>
                  <td className="py-3 px-4">1h 45m</td>
                  <td className="py-3 px-4 text-emerald-600 font-semibold">0.8%</td>
                  <td className="py-3 px-4"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">Normal</span></td>
                </tr>
                <tr className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-bold text-slate-900">LHR-BR-02 (Gulberg Center)</td>
                  <td className="py-3 px-4">Gulberg III, Lahore</td>
                  <td className="py-3 px-4">12 Clocked In</td>
                  <td className="py-3 px-4 font-semibold">195</td>
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">382,100</td>
                  <td className="py-3 px-4">2h 10m</td>
                  <td className="py-3 px-4 text-emerald-600 font-semibold">1.1%</td>
                  <td className="py-3 px-4"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">Normal</span></td>
                </tr>
                <tr className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-bold text-slate-900">KHI-HUB-01 (Clifton Hub)</td>
                  <td className="py-3 px-4">Clifton Block 4, Karachi</td>
                  <td className="py-3 px-4">28 Clocked In</td>
                  <td className="py-3 px-4 font-semibold">412</td>
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">874,200</td>
                  <td className="py-3 px-4">2h 05m</td>
                  <td className="py-3 px-4 text-emerald-600 font-semibold">1.4%</td>
                  <td className="py-3 px-4"><span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">Attention</span></td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeSubTab === 'test_catalog' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h3 className="font-bold text-base text-slate-900">Master Test Catalog & Standard Reference Registry</h3>
              <p className="text-xs text-slate-500">Categories → Diagnostic Profiles → Individual Analytes Tree (LOINC & SNOMED Mapped)</p>
            </div>
            <button className="px-3.5 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-xs font-semibold flex items-center gap-2">
              <Plus className="w-3.5 h-3.5" /> + Create New Profile / Analyte
            </button>
          </div>

          <div className="overflow-x-auto border border-slate-200 rounded-xl">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 border-b text-slate-600 font-semibold">
                <tr>
                  <th className="py-2.5 px-3">Code</th>
                  <th className="py-2.5 px-3">Test Profile Name</th>
                  <th className="py-2.5 px-3">Specimen Tube</th>
                  <th className="py-2.5 px-3">LOINC</th>
                  <th className="py-2.5 px-3 text-right">Standard Fee</th>
                  <th className="py-2.5 px-3 text-center">Max Allowed Discount (%)</th>
                  <th className="py-2.5 px-3 text-center">Lock Ceilings</th>
                </tr>
              </thead>
              <tbody className="divide-y text-slate-700">
                {profilesList.length > 0 ? (
                  profilesList.map((p) => {
                    const currentVal = policyUpdates[p.id] !== undefined ? policyUpdates[p.id] : (p.max_discount_percentage || 20);
                    const isSaving = policySaving[p.id];
                    return (
                      <tr key={p.id} className="hover:bg-slate-50 font-medium">
                        <td className="py-2.5 px-3 font-mono font-bold text-teal-800">{p.code}</td>
                        <td className="py-2.5 px-3 font-bold text-slate-900">{p.name}</td>
                        <td className="py-2.5 px-3 text-slate-500">{p.specimen_type || 'EDTA Whole Blood'}</td>
                        <td className="py-2.5 px-3 font-mono text-slate-500">{p.loinc_code || '58410-2'}</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-800 text-right">
                          PKR {Number(p.standard_price).toLocaleString()}
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          <div className="inline-flex items-center gap-1.5">
                            <input
                              type="number"
                              min="0"
                              max="100"
                              value={currentVal}
                              onChange={(e) => setPolicyUpdates({ ...policyUpdates, [p.id]: e.target.value })}
                              className="w-16 px-2 py-1 text-center bg-teal-50 border border-teal-300 rounded font-bold font-mono text-xs focus:ring-2 focus:ring-teal-500"
                            />
                            <span className="font-bold text-slate-600">%</span>
                          </div>
                        </td>
                        <td className="py-2.5 px-3 text-center">
                          <button
                            type="button"
                            onClick={() => handleSaveDiscountPolicy(p.id, p.name)}
                            disabled={isSaving}
                            className="px-3 py-1 bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white rounded font-bold text-xs flex items-center gap-1 mx-auto shadow-sm transition-all"
                          >
                            <Save className="w-3.5 h-3.5" />
                            <span>{isSaving ? 'Locking...' : 'Lock Ceiling'}</span>
                          </button>
                        </td>
                      </tr>
                    );
                  })
                ) : (
                  <tr>
                    <td colSpan={7} className="py-6 text-center text-slate-400 italic">
                      Loading master test catalog from PostgreSQL...
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {activeSubTab === 'commission_rules' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h3 className="font-bold text-base text-slate-900">Page 4: Referring Doctor Commission Rules Engine</h3>
              <p className="text-xs text-slate-500">Safe Harbor Fair Market Value Allocations & Percentage-of-Net Contracts</p>
            </div>
            <button className="px-3.5 py-2 bg-teal-600 text-white rounded-lg text-xs font-semibold">
              + Add Doctor Commission Agreement
            </button>
          </div>

          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 border-b text-slate-600 font-semibold">
              <tr>
                <th className="py-2.5 px-3">Clinician Name</th>
                <th className="py-2.5 px-3">PMDC Registration</th>
                <th className="py-2.5 px-3">Affiliated Clinic</th>
                <th className="py-2.5 px-3">Rule Type</th>
                <th className="py-2.5 px-3">Rate Parameter</th>
                <th className="py-2.5 px-3">Minimum Invoice</th>
                <th className="py-2.5 px-3">Compliance Status</th>
              </tr>
            </thead>
            <tbody className="divide-y text-slate-700">
              <tr>
                <td className="py-3 px-3 font-bold text-slate-900">Dr. Asif Khan</td>
                <td className="py-3 px-3 font-mono">PMDC 45812-S</td>
                <td className="py-3 px-3">Khan Clinic & Maternity</td>
                <td className="py-3 px-3"><span className="px-2 py-0.5 rounded text-[10px] bg-blue-100 text-blue-800 font-semibold">Percentage</span></td>
                <td className="py-3 px-3 font-bold text-slate-900">15.0% Net Revenue</td>
                <td className="py-3 px-3 font-mono">PKR 1,000</td>
                <td className="py-3 px-3"><span className="px-2 py-0.5 rounded text-[10px] bg-emerald-100 text-emerald-800 font-bold">Cleared / Verified</span></td>
              </tr>
              <tr>
                <td className="py-3 px-3 font-bold text-slate-900">Dr. Sara Malik</td>
                <td className="py-3 px-3 font-mono">PMDC 66201-P</td>
                <td className="py-3 px-3">City Medical Complex</td>
                <td className="py-3 px-3"><span className="px-2 py-0.5 rounded text-[10px] bg-purple-100 text-purple-800 font-semibold">Flat Fee</span></td>
                <td className="py-3 px-3 font-bold text-slate-900">PKR 250 / Profile</td>
                <td className="py-3 px-3 font-mono">None</td>
                <td className="py-3 px-3"><span className="px-2 py-0.5 rounded text-[10px] bg-emerald-100 text-emerald-800 font-bold">Safe Harbor</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      )}

      {activeSubTab === 'audit_log' && (
        <div className="bg-white rounded-xl border border-slate-200 shadow-sm p-6 space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h3 className="font-bold text-base text-slate-900">Page 6: Global Immutable Audit Trail (WORM Storage)</h3>
              <p className="text-xs text-slate-500">Forensic 5-Ws: Who, What, Where, When, Why with Cryptographic SHA-256 Signatures</p>
            </div>
            <button className="px-3.5 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-emerald-600" /> Export PHC Audit Bundle
            </button>
          </div>

          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-slate-50 border-b text-slate-600 font-sans font-semibold">
              <tr>
                <th className="py-2.5 px-3">Timestamp</th>
                <th className="py-2.5 px-3">Actor</th>
                <th className="py-2.5 px-3">Host IP</th>
                <th className="py-2.5 px-3">Target Entity</th>
                <th className="py-2.5 px-3">Action</th>
                <th className="py-2.5 px-3">Justification Reason</th>
              </tr>
            </thead>
            <tbody className="divide-y text-slate-700">
              <tr>
                <td className="py-2.5 px-3 text-slate-500">13:12:04 PKT</td>
                <td className="py-2.5 px-3 text-slate-900 font-sans">Dr. Shireen A. (EMP-1042)</td>
                <td className="py-2.5 px-3 text-slate-500">192.168.1.42</td>
                <td className="py-2.5 px-3 font-bold text-teal-700">RES-44120</td>
                <td className="py-2.5 px-3 text-amber-700 font-semibold font-sans">Result Override</td>
                <td className="py-2.5 px-3 text-slate-600 font-sans">"EDTA clump resolved by manual peripheral smear scan"</td>
              </tr>
              <tr>
                <td className="py-2.5 px-3 text-slate-500">13:08:44 PKT</td>
                <td className="py-2.5 px-3 text-slate-900 font-sans">Hina Shah (EMP-3044)</td>
                <td className="py-2.5 px-3 text-slate-500">192.168.1.18</td>
                <td className="py-2.5 px-3 font-bold text-teal-700">INV-88124</td>
                <td className="py-2.5 px-3 text-purple-700 font-semibold font-sans">Discount 10%</td>
                <td className="py-2.5 px-3 text-slate-600 font-sans">"Referring doctor concession card shown"</td>
              </tr>
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

