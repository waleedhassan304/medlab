import React, { useState } from 'react';
import { 
  WifiOff, RefreshCw, AlertTriangle, FileText, Database, ShieldAlert, 
  CheckCircle2, Clock, Phone, Server, HardDrive, ArrowRight
} from 'lucide-react';

export default function SystemContingencyConsole() {
  const [networkState, setNetworkState] = useState('offline'); // 'online' or 'offline'
  const [offlineQueue, setOfflineQueue] = useState([
    { id: 'ACT-901', client_id: 'CLI-001', type: 'ResultEntry', entity: 'BC-99214-01', payload: 'Hb: 14.2 g/dL, WBC: 11.8', timestamp: '14:22:10 PKT', status: 'Buffered in SQLite' },
    { id: 'ACT-902', client_id: 'CLI-002', type: 'OrderIntake', entity: 'MR-004526', payload: 'Patient: Farooq Azam, Test: Trop-I', timestamp: '14:25:04 PKT', status: 'Buffered in SQLite' },
    { id: 'ACT-903', client_id: 'CLI-003', type: 'PhleboCollection', entity: 'BC-99215-02', payload: 'Temp: 4.2 C, Status: Collected', timestamp: '14:28:40 PKT', status: 'Buffered in SQLite' },
  ]);

  const [syncInProgress, setSyncInProgress] = useState(false);
  const [syncStatus, setSyncStatus] = useState(null);

  const handleTriggerSync = () => {
    setSyncInProgress(true);
    setTimeout(() => {
      setSyncInProgress(false);
      setNetworkState('online');
      setOfflineQueue([]);
      setSyncStatus('Successfully synchronized all 3 offline buffered actions into PostgreSQL cloud database!');
      setTimeout(() => setSyncStatus(null), 5000);
    }, 2000);
  };

  return (
    <div className="space-y-6">
      {/* Page 59 Header */}
      <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-slate-900">Page 59: Platform Error, Offline Mode & Maintenance States</h1>
            <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold flex items-center gap-1.5 ${
              networkState === 'offline' 
                ? 'bg-amber-100 text-amber-900 border border-amber-300' 
                : 'bg-emerald-100 text-emerald-800 border border-emerald-300'
            }`}>
              {networkState === 'offline' ? (
                <>
                  <WifiOff className="w-3.5 h-3.5 text-amber-600 animate-pulse" />
                  <span>State 1: Offline SQLite Local Cache Active</span>
                </>
              ) : (
                <>
                  <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600" />
                  <span>Online & Synchronized</span>
                </>
              )}
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Emergency Downtime Protocol Reference: <strong>SOP-ADM-18 (Physical Paper Contingency)</strong>
          </p>
        </div>

        <div className="flex items-center gap-2">
          {networkState === 'offline' ? (
            <button 
              onClick={handleTriggerSync}
              disabled={syncInProgress}
              className="px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-xs font-semibold flex items-center gap-1.5 shadow-sm"
            >
              <RefreshCw className={`w-3.5 h-3.5 ${syncInProgress ? 'animate-spin' : ''}`} />
              <span>{syncInProgress ? 'Flushing SQLite Buffer...' : 'Retry Connection & Sync Queue'}</span>
            </button>
          ) : (
            <button 
              onClick={() => setNetworkState('offline')}
              className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold"
            >
              Simulate Network Downtime
            </button>
          )}
        </div>
      </div>

      {syncStatus && (
        <div className="p-4 bg-emerald-50 border border-emerald-300 rounded-xl text-emerald-800 text-xs font-semibold flex items-center gap-2 shadow-sm animate-fade-in">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{syncStatus}</span>
        </div>
      )}

      {/* State 1: Flashing Offline Alert Banner */}
      {networkState === 'offline' && (
        <div className="p-4 bg-amber-50 border-2 border-amber-400 rounded-xl flex items-start gap-3 shadow-sm">
          <AlertTriangle className="w-6 h-6 text-amber-600 flex-shrink-0 mt-0.5" />
          <div className="text-xs text-amber-900 space-y-1">
            <div className="font-bold uppercase tracking-wide">
              OFFLINE MODE ENGAGED — Local Network Connectivity Disrupted. System operating on Local SQLite Buffer.
            </div>
            <p className="text-amber-800">
              Continue entering observations. All records are cryptographically stored locally and will automatically synchronize with cloud central database upon connection restoration.
            </p>
            <div className="font-mono font-semibold pt-1 text-[11px]">
              Local Cache Count: {offlineQueue.length} Inbound Test Observations Queued Locally
            </div>
          </div>
        </div>
      )}

      {/* State 2 & 3: Contingency States Card */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* State 2: 404 Specimen / Record Not Found */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
          <div className="flex items-center gap-2 text-rose-600 border-b pb-2">
            <ShieldAlert className="w-5 h-5" />
            <h2 className="text-sm font-bold text-slate-900">State 2: 404 - Clinical Resource Not Found</h2>
          </div>
          <div className="text-xs text-slate-600 space-y-1">
            <div className="font-semibold text-slate-800">SPECIMEN OR RECORD NOT LOCATED</div>
            <p className="text-slate-500">
              The requested Specimen Barcode, MR Number, or Patient File does not exist or has been archived.
            </p>
          </div>
          <div className="flex items-center gap-2 pt-2">
            <button className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded text-xs font-semibold">
              Scan Another Barcode
            </button>
            <button className="px-3 py-1.5 bg-teal-600 hover:bg-teal-700 text-white rounded text-xs font-semibold">
              Return to Active Worklist
            </button>
          </div>
        </div>

        {/* State 3: 500 - Server Exception Contingency */}
        <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-3">
          <div className="flex items-center gap-2 text-amber-600 border-b pb-2">
            <Server className="w-5 h-5" />
            <h2 className="text-sm font-bold text-slate-900">State 3: 500 - Subsystem Exception Contingency</h2>
          </div>
          <div className="text-xs text-slate-600 space-y-1">
            <div className="font-semibold text-slate-800">DIAGNOSTIC SUBSYSTEM ENCOUNTERED AN EXCEPTION</div>
            <p className="text-slate-500">
              Incident Reference: <span className="font-mono font-bold text-slate-800">ERR-2026-1105-9941</span> (Logged in Hash-Chained Audit Trail).
            </p>
          </div>
          <div className="p-2.5 bg-slate-50 rounded border text-[11px] text-slate-600 italic">
            "Refer to Physical Paper Downtime SOP (SOP-ADM-18). Use manual triplicate requisition slips until restored."
          </div>
          <div className="flex items-center justify-between pt-1 text-xs">
            <span className="text-slate-500 flex items-center gap-1 font-mono">
              <Phone className="w-3.5 h-3.5 text-teal-600" /> 24/7 IT Hotline: 111-MEDLAB
            </span>
            <button className="text-teal-700 hover:underline font-semibold">
              Download SOP PDF
            </button>
          </div>
        </div>
      </div>

      {/* Offline SQLite Buffer Queue Table */}
      <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="p-4 border-b bg-slate-50 flex justify-between items-center">
          <div className="text-xs font-bold text-slate-800 uppercase tracking-wide flex items-center gap-2">
            <HardDrive className="w-4 h-4 text-teal-600" />
            <span>Local SQLite Cryptographic Buffer Workqueue ({offlineQueue.length})</span>
          </div>
          <span className="text-xs text-slate-500 font-mono">SQLCipher AES-256 Encrypted</span>
        </div>

        <table className="w-full text-left text-xs">
          <thead className="bg-slate-100 text-slate-600 font-semibold border-b">
            <tr>
              <th className="py-2.5 px-4">Action ID</th>
              <th className="py-2.5 px-4">Action Type</th>
              <th className="py-2.5 px-4">Entity Identifier</th>
              <th className="py-2.5 px-4">Payload Snapshot</th>
              <th className="py-2.5 px-4">Offline Stamp</th>
              <th className="py-2.5 px-4 text-center">Local Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {offlineQueue.length === 0 ? (
              <tr>
                <td colSpan="6" className="py-6 text-center text-slate-400">
                  Local cache queue is empty. Central database is fully synchronized.
                </td>
              </tr>
            ) : (
              offlineQueue.map(item => (
                <tr key={item.id} className="hover:bg-slate-50">
                  <td className="py-3 px-4 font-mono font-bold text-slate-900">{item.id}</td>
                  <td className="py-3 px-4 font-semibold text-teal-700">{item.type}</td>
                  <td className="py-3 px-4 font-mono text-slate-700">{item.entity}</td>
                  <td className="py-3 px-4 text-slate-600">{item.payload}</td>
                  <td className="py-3 px-4 text-slate-500 font-mono">{item.timestamp}</td>
                  <td className="py-3 px-4 text-center">
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">
                      {item.status}
                    </span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

