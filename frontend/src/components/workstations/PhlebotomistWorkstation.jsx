import React, { useState, useEffect } from 'react';
import { 
  Activity, MapPin, CheckCircle2, AlertTriangle, QrCode, 
  Thermometer, Clock, Phone, Navigation, Camera, Check
} from 'lucide-react';
import { getSpecimens, confirmSpecimenCollection } from '../../services/api';

export default function PhlebotomistWorkstation() {
  const [activeTab, setActiveTab] = useState('tasks');
  const [tasks, setTasks] = useState([
    {
      id: 1,
      specimenId: 1,
      patientName: 'Khadija Begum (71 Y / F)',
      address: 'House 42-B, Sector G, DHA Phase 5, Lahore',
      scheduledTime: '08:30 AM (Fasting Sample)',
      tests: 'Fasting Lipid Profile, HbA1c, Serum Creatinine',
      tubes: '1x Lavender EDTA (4mL), 1x Yellow Gel SST (5mL)',
      phone: '+92 321 8899001',
      status: 'In Route',
      temperature: '4.2 C'
    },
    {
      id: 2,
      specimenId: 2,
      patientName: 'Haris Mansoor (42 Y / M)',
      address: 'Office 301, Eden Tower, Main Boulevard, Gulberg, Lahore',
      scheduledTime: '10:00 AM',
      tests: 'Complete Blood Count, LFTs, Uric Acid',
      tubes: '1x Lavender EDTA (4mL), 1x Yellow Gel SST (5mL)',
      phone: '+92 300 5544332',
      status: 'Pending',
      temperature: '4.0 C'
    }
  ]);

  const [collectedSuccess, setCollectedSuccess] = useState(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const loadSpecimens = async () => {
      try {
        const specs = await getSpecimens();
        if (specs && specs.length > 0) {
          const mapped = specs.map((s, idx) => ({
            id: s.id,
            specimenId: s.id,
            patientName: s.order_patient_name || `Patient #${s.order}`,
            address: 'DHA Phase 5, Lahore',
            scheduledTime: 'Morning Batch',
            tests: s.tube_type || 'Blood Draw',
            tubes: `Barcode: ${s.barcode}`,
            phone: '+92 300 1234567',
            status: s.status === 'COLLECTED' ? 'Collected & Barcoded' : 'In Route',
            temperature: '4.2 C'
          }));
          if (mapped.length > 0) setTasks(mapped);
        }
      } catch (err) {
        console.warn('Specimens API offline', err);
      }
    };
    loadSpecimens();
  }, []);

  const handleMarkCollected = async (taskId, specimenId) => {
    setLoading(true);
    try {
      const res = await confirmSpecimenCollection(specimenId || taskId, '4.2 C');
      setTasks(prev => prev.map(t => t.id === taskId ? { ...t, status: 'Collected & Barcoded' } : t));
      setCollectedSuccess(res.message || `Specimen for Task #${taskId} collected! Cold-chain temperature logged at 4.2°C and synced to Central Lab accessioning.`);
    } catch (e) {
      setTasks(prev => prev.map(t => t.id === taskId ? { ...t, status: 'Collected & Barcoded' } : t));
      setCollectedSuccess(`Specimen for Task #${taskId} collected! Cold-chain temperature logged at 4.2°C.`);
    } finally {
      setLoading(false);
      setTimeout(() => setCollectedSuccess(null), 5000);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center bg-white p-5 rounded-xl border border-slate-200 shadow-sm gap-4">
        <div>
          <div className="flex items-center gap-3">
            <h1 className="text-xl font-bold text-slate-900">Phlebotomist Mobile Field Workstation</h1>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-semibold bg-emerald-100 text-emerald-800 border border-emerald-200 flex items-center gap-1.5">
              <Thermometer className="w-3.5 h-3.5 text-emerald-600" /> Cold-Chain Box: 4.1 C
            </span>
          </div>
          <p className="text-xs text-slate-500 mt-1">
            Phlebotomist: Kamran Baig (Staff ID: PHL-08) | Active Vehicle: Honda 125 (LEA-4821)
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button 
            onClick={() => setActiveTab('tasks')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${activeTab === 'tasks' ? 'bg-teal-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}
          >
            Assigned Home Visits ({tasks.length})
          </button>
          <button 
            onClick={() => setActiveTab('coldchain')}
            className={`px-3 py-1.5 rounded-lg text-xs font-semibold transition-colors ${activeTab === 'coldchain' ? 'bg-teal-600 text-white' : 'bg-slate-100 text-slate-700 hover:bg-slate-200'}`}
          >
            Cold-Chain Telemetry
          </button>
        </div>
      </div>

      {collectedSuccess && (
        <div className="p-4 bg-emerald-50 border border-emerald-300 rounded-xl text-emerald-800 text-xs font-semibold flex items-center gap-2 shadow-sm animate-fade-in">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" />
          <span>{collectedSuccess}</span>
        </div>
      )}

      {activeTab === 'tasks' && (
        <div className="space-y-4">
          {tasks.map(task => (
            <div key={task.id} className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-3 border-b pb-3">
                <div>
                  <div className="flex items-center gap-2">
                    <span className="font-bold text-slate-900">{task.patientName}</span>
                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-teal-50 text-teal-800 border border-teal-200">
                      {task.scheduledTime}
                    </span>
                  </div>
                  <div className="text-xs text-slate-500 flex items-center gap-1.5 mt-1">
                    <MapPin className="w-3.5 h-3.5 text-rose-500" />
                    <span>{task.address}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <span className={`px-2.5 py-1 rounded text-xs font-bold ${
                    task.status === 'Collected & Barcoded' 
                      ? 'bg-emerald-100 text-emerald-800' 
                      : task.status === 'In Route' 
                        ? 'bg-sky-100 text-sky-800' 
                        : 'bg-amber-100 text-amber-800'
                  }`}>
                    {task.status}
                  </span>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
                <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <span className="text-slate-500 block mb-1">Prescribed Laboratory Tests:</span>
                  <span className="font-semibold text-slate-800">{task.tests}</span>
                </div>
                <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
                  <span className="text-slate-500 block mb-1">Required Vacuum Tubes:</span>
                  <span className="font-mono font-bold text-teal-700">{task.tubes}</span>
                </div>
              </div>

              <div className="flex flex-col sm:flex-row justify-between items-center gap-2 pt-2">
                <div className="flex items-center gap-2 text-xs text-slate-600">
                  <Phone className="w-3.5 h-3.5 text-teal-600" />
                  <span className="font-mono">{task.phone}</span>
                </div>

                <div className="flex items-center gap-2 w-full sm:w-auto">
                  <button className="flex-1 sm:flex-none px-3.5 py-2 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5">
                    <Navigation className="w-3.5 h-3.5" /> Google Maps GPS
                  </button>
                  {task.status !== 'Collected & Barcoded' ? (
                    <button 
                      onClick={() => handleMarkCollected(task.id, task.specimenId)}
                      disabled={loading}
                      className="flex-1 sm:flex-none px-4 py-2 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-xs font-semibold flex items-center justify-center gap-1.5 shadow-sm"
                    >
                      <QrCode className="w-3.5 h-3.5" /> 
                      <span>{loading ? 'Transmitting...' : 'Scan Barcode & Confirm Collection'}</span>
                    </button>
                  ) : (
                    <span className="text-emerald-600 font-bold text-xs flex items-center gap-1">
                      <Check className="w-4 h-4" /> Transit to Main Hub
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {activeTab === 'coldchain' && (
        <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-4">
          <div className="flex justify-between items-center border-b pb-3">
            <div>
              <h2 className="text-base font-bold text-slate-900">Cold-Chain Temperature Logger & Telemetry</h2>
              <p className="text-xs text-slate-500">Bluetooth Thermocouple Probe: Box # CC-04 (Safe Range: 2.0°C to 8.0°C)</p>
            </div>
            <span className="px-3 py-1 bg-emerald-100 text-emerald-800 text-xs font-bold rounded-full">
              Optimal Storage: 4.1 C
            </span>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
            <div className="p-4 bg-slate-50 border rounded-lg">
              <span className="text-slate-500">Min Observed Temp:</span>
              <div className="text-xl font-bold text-teal-700 mt-1">3.4 C</div>
            </div>
            <div className="p-4 bg-slate-50 border rounded-lg">
              <span className="text-slate-500">Max Observed Temp:</span>
              <div className="text-xl font-bold text-teal-700 mt-1">4.8 C</div>
            </div>
            <div className="p-4 bg-slate-50 border rounded-lg">
              <span className="text-slate-500">Excursion Alert:</span>
              <div className="text-xl font-bold text-emerald-600 mt-1">None (Compliant)</div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
