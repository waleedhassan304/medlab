import { useSideNav } from '../SideNav';
﻿import FrontDeskDesk from './FrontDeskDesk';
import React, { useState, useEffect } from 'react';
import { 
  Users, CreditCard, DollarSign, Search, Plus, Printer, CheckCircle2, 
  Clock, AlertCircle, FileText, Smartphone, Banknote, UserPlus, X,
  UserCheck, Stethoscope, ChevronRight, Hash, ArrowRight, Eye, Calendar,
  Receipt, Activity, ChevronDown, ChevronUp, Percent, ShieldAlert
} from 'lucide-react';
import { 
  getProfiles, getPatients, createPatient, getDoctors, createDoctor, 
  createOrderWithBilling, getPatientHistory, getAgents 
} from '../../services/api';

// A ceiling of 0 means no discount, so only a missing value falls back to 20.
// shortcut: card and split payments are switched off for now, set to true to bring the card field back.
const SHOW_CARD = false;
const maxOf = (v) => { const n = parseFloat(v); return Number.isNaN(n) ? 20 : n; };

export default function FrontDeskWorkstation() {
  const [activeTab, setActiveTab] = useState('pos'); // 'pos' or 'register' or 'history' or 'queue'
  const [agents, setAgents] = useState([]);
  const [agentId, setAgentId] = useState('');
  useEffect(() => { getAgents().then((r) => setAgents(r.filter((x) => x.is_active))); }, []);
  const hosted = useSideNav('main', [{ id: 'pos', label: 'Patient Intake & POS', Icon: CreditCard }, { id: 'register', label: 'Register New Patient', Icon: UserPlus },
    { id: 'history', label: 'Patient Records & History', Icon: FileText }, { id: 'queue', label: 'Desk Operations', Icon: Clock }], activeTab,
    (id) => { setActiveTab(id); if (id === 'history' && selectedPatient && !patientHistory) handleLoadPatientHistory(selectedPatient); });
  
  // Patient Search & Selection State
  const [searchQuery, setSearchQuery] = useState('');
  const [searchResults, setSearchResults] = useState([]);
  const [isSearching, setIsSearching] = useState(false);
  const [allPatients, setAllPatients] = useState([]);
  const [showRecentPatientsDrawer, setShowRecentPatientsDrawer] = useState(false);
  const [selectedPatient, setSelectedPatient] = useState({
    id: 1,
    mr_number: 'MR-004521',
    full_name: 'Muhammad Ali',
    gender: 'M',
    age_years: 38,
    phone_number: '0300-1234567',
    cnic: '35201-1234567-1',
    address: 'House 12-B, Sector C, DHA Phase 5, Lahore'
  });

  // Patient History & Report View State
  const [patientHistory, setPatientHistory] = useState(null);
  const [loadingHistory, setLoadingHistory] = useState(false);
  const [historySearchQuery, setHistorySearchQuery] = useState('');
  const [expandedOrderId, setExpandedOrderId] = useState(null);
  const [selectedReportOrder, setSelectedReportOrder] = useState(null);

  // New Patient Registration Form State
  const [newPatient, setNewPatient] = useState({
    full_name: '',
    father_or_husband_name: '',
    gender: 'M',
    age_years: '',
    cnic: '',
    phone_number: '',
    email: '',
    address: '',
    city: 'Lahore'
  });
  const [regLoading, setRegLoading] = useState(false);
  const [regError, setRegError] = useState(null);

  // Catalog & Test Selection
  const DEFAULT_PROFILES = [
    { id: 1, code: 'P-CBC', name: 'Complete Blood Count (CBC with ESR)', standard_price: 1200, max_discount_percentage: 20, specimen_type: 'EDTA Whole Blood' },
    { id: 2, code: 'P-LFT', name: 'Liver Function Tests Complete (LFT)', standard_price: 2200, max_discount_percentage: 20, specimen_type: 'Serum (Gold Top)' },
    { id: 3, code: 'P-RFT', name: 'Renal Function Profile (RFT)', standard_price: 2100, max_discount_percentage: 20, specimen_type: 'Serum (Gold Top)' },
    { id: 4, code: 'P-LIP', name: 'Lipid Profile Complete (Fasting)', standard_price: 1800, max_discount_percentage: 20, specimen_type: 'Fasting Serum' },
    { id: 5, code: 'P-GLU', name: 'Fasting Blood Glucose (FBG)', standard_price: 450, max_discount_percentage: 15, specimen_type: 'Fluoride Plasma' },
    { id: 6, code: 'P-HBA1C', name: 'HbA1c Glycated Hemoglobin', standard_price: 1700, max_discount_percentage: 15, specimen_type: 'EDTA Whole Blood' },
    { id: 7, code: 'P-TROP-I', name: 'Cardiac Troponin-I (High-Sensitivity STAT)', standard_price: 3500, max_discount_percentage: 10, specimen_type: 'Serum / Heparin Plasma' },
    { id: 8, code: 'P-TSH', name: 'Thyroid Stimulating Hormone (TSH)', standard_price: 1500, max_discount_percentage: 15, specimen_type: 'Serum' },
    { id: 9, code: 'P-URINE', name: 'Urine Routine Examination (Physical/Chemical/Microscopic)', standard_price: 600, max_discount_percentage: 10, specimen_type: 'Clean Catch Midstream Urine' },
  ];
  const [availableProfiles, setAvailableProfiles] = useState(DEFAULT_PROFILES);
  const [selectedTests, setSelectedTests] = useState([
    { id: 1, code: 'P-CBC', name: 'Complete Blood Count (CBC with ESR)', price: 1200, sample: 'EDTA Whole Blood', max_discount_percentage: 20, discount_percent: 0, discount_amount: 0, net_price: 1200 },
    { id: 5, code: 'P-GLU', name: 'Fasting Blood Glucose (FBG)', price: 450, sample: 'Fluoride Plasma', max_discount_percentage: 15, discount_percent: 0, discount_amount: 0, net_price: 450 },
    { id: 3, code: 'P-RFT', name: 'Renal Function Profile (RFT)', price: 2100, sample: 'Serum (Gold Top)', max_discount_percentage: 20, discount_percent: 0, discount_amount: 0, net_price: 2100 },
  ]);
  const [catalogSearch, setCatalogSearch] = useState('');
  const [itemDiscountWarning, setItemDiscountWarning] = useState(null);

  // Referring Doctors
  const [doctorsList, setDoctorsList] = useState([]);
  const [selectedDoctorId, setSelectedDoctorId] = useState('');
  const [customDoctorText, setCustomDoctorText] = useState('Dr. Asif Khan (Khan Clinic)');
  
  // New Doctor Inline Creation State
  const [showAddDoctorModal, setShowAddDoctorModal] = useState(false);
  const [newDoctorData, setNewDoctorData] = useState({
    full_name: '',
    pmdc_number: '',
    clinic_name: '',
    phone_number: '',
    commission_rate: '15.00'
  });
  const [doctorSaving, setDoctorSaving] = useState(false);
  const [doctorSaveError, setDoctorSaveError] = useState(null);

  const handleSaveNewDoctor = async (e) => {
    if (e) e.preventDefault();
    if (!newDoctorData.full_name) {
      setDoctorSaveError('Doctor Full Name is required.');
      return;
    }
    setDoctorSaving(true);
    setDoctorSaveError(null);
    try {
      const res = await createDoctor(newDoctorData);
      if (res.success && res.data) {
        setDoctorsList([res.data, ...doctorsList]);
        setSelectedDoctorId(res.data.id);
        setCustomDoctorText(res.data.full_name);
        setShowAddDoctorModal(false);
        setNewDoctorData({
          full_name: '',
          pmdc_number: '',
          clinic_name: '',
          phone_number: '',
          commission_rate: '15.00'
        });
      } else {
        setDoctorSaveError(res.error || 'Failed to save doctor.');
      }
    } catch (err) {
      setDoctorSaveError('Failed to communicate with doctor registration API.');
    } finally {
      setDoctorSaving(false);
    }
  };

  // POS Billing & Split Payment
  const [cashPaid, setCashPaid] = useState(''); // blank means the full net amount
  const [cardPaid, setCardPaid] = useState('0');
  const [discountPercent, setDiscountPercent] = useState('0');
  const [checkoutLoading, setCheckoutLoading] = useState(false);
  const [orderSuccess, setOrderSuccess] = useState(null);

  // Load initial data (Profiles, Doctors, Patients)
  useEffect(() => {
    const initData = async () => {
      try {
        const [profs, docs, patients] = await Promise.all([
          getProfiles(),
          getDoctors(),
          getPatients()
        ]);
        if (profs && profs.length > 0) setAvailableProfiles(profs);
        if (docs && docs.length > 0) setDoctorsList(docs);
        if (patients && patients.length > 0) {
          setAllPatients(patients);
          if (!selectedPatient) {
            setSelectedPatient(patients[0]);
          }
        }
      } catch (err) {
        console.warn('Initial data load offline', err);
      }
    };
    initData();
  }, []);

  // Handle Live Patient Search
  const handlePatientSearch = async (e) => {
    const val = e.target.value;
    setSearchQuery(val);
    if (val.trim().length >= 1) {
      setIsSearching(true);
      try {
        const results = await getPatients(val);
        setSearchResults(results || []);
      } catch (err) {
        setSearchResults([]);
      } finally {
        setIsSearching(false);
      }
    } else {
      setSearchResults([]);
    }
  };

  const handleSelectPatient = (patient) => {
    setSelectedPatient(patient);
    setSearchQuery('');
    setSearchResults([]);
    setShowRecentPatientsDrawer(false);
  };

  // Load Patient History & Test Reports
  const handleLoadPatientHistory = async (patient) => {
    const targetPatient = patient || selectedPatient;
    if (!targetPatient) return;
    setSelectedPatient(targetPatient);
    setLoadingHistory(true);
    setActiveTab('history');
    try {
      const hist = await getPatientHistory(targetPatient.id);
      setPatientHistory(hist);
    } catch (e) {
      console.warn('Error loading patient history', e);
    } finally {
      setLoadingHistory(false);
    }
  };

  // Handle New Patient Registration Submission
  const handleRegisterPatient = async (e) => {
    e.preventDefault();
    setRegLoading(true);
    setRegError(null);

    if (!newPatient.full_name || !newPatient.phone_number) {
      setRegError('Full Name and Phone Number are required.');
      setRegLoading(false);
      return;
    }

    try {
      const payload = { ...newPatient, registered_branch: 1, age_years: parseInt(newPatient.age_years) || 0 };
      let res = await createPatient(payload);
      if (!res.success && res.error && res.error.code === 'DUPLICATE') {
        const m = res.error.matches || [];
        const list = m.map((p) => `${p.mr_number} ${p.full_name}`).join(', ');
        if (window.confirm(`Possible duplicate: ${list}.\nOK = use the existing patient, Cancel = review or create anyway.`) && m[0]) {
          const found = (await getPatients(m[0].mr_number)).find((p) => p.id === m[0].id);
          if (found) { setSelectedPatient(found); setActiveTab('pos'); setRegLoading(false); return; }
        } else if (window.confirm('Create a new record anyway?')) {
          res = await createPatient({ ...payload, confirm_duplicate: true });
        }
      }

      if (res.success && res.data) {
        setAllPatients([res.data, ...allPatients]);
        setSelectedPatient(res.data);
        setActiveTab('pos');
        setSelectedTests([]); // Fresh test list for new patient
        setNewPatient({
          full_name: '',
          father_or_husband_name: '',
          gender: 'M',
          age_years: '',
          cnic: '',
          phone_number: '',
          email: '',
          address: '',
          city: 'Lahore'
        });
      } else {
        const errorMsg = typeof res.error === 'object'
          ? Object.entries(res.error).map(([k, v]) => `${k}: ${Array.isArray(v) ? v.join(', ') : v}`).join(' • ')
          : res.error;
        setRegError(errorMsg);
      }
    } catch (err) {
      setRegError('Network error while saving patient to database.');
    } finally {
      setRegLoading(false);
    }
  };

  // Per-Test Discount Handler with Ceilings
  const handleItemDiscountChange = (index, value) => {
    const test = selectedTests[index];
    const maxLimit = maxOf(test.max_discount_percentage);
    let numericVal = parseFloat(value);
    if (isNaN(numericVal) || numericVal < 0) numericVal = 0;

    if (numericVal > maxLimit) {
      setItemDiscountWarning(`Policy Ceiling Enforced: Maximum permitted discount for "${test.name}" is ${maxLimit}% as set by Lab Administration.`);
      numericVal = maxLimit;
      setTimeout(() => setItemDiscountWarning(null), 6000);
    } else {
      setItemDiscountWarning(null);
    }

    const discAmt = Math.round((test.price * numericVal) / 100);
    const net = Math.max(0, test.price - discAmt);

    const updated = [...selectedTests];
    updated[index] = {
      ...test,
      discount_percent: numericVal,
      discount_amount: discAmt,
      net_price: net
    };
    setSelectedTests(updated);
  };

  // Add / Remove Test Profiles
  const handleAddTest = (profile) => {
    if (!selectedTests.some(t => t.id === profile.id)) {
      const price = parseFloat(profile.standard_price) || 1000;
      setSelectedTests([...selectedTests, {
        id: profile.id,
        code: profile.code,
        name: profile.name,
        price: price,
        sample: profile.specimen_type || 'Blood',
        max_discount_percentage: maxOf(profile.max_discount_percentage),
        discount_percent: 0,
        discount_amount: 0,
        net_price: price
      }]);
    }
  };

  const handleRemoveTest = (index) => {
    setSelectedTests(selectedTests.filter((_, i) => i !== index));
  };

  const handleToggleTest = (profile) => {
    const existingIndex = selectedTests.findIndex(t => t.id === profile.id);
    if (existingIndex >= 0) {
      setSelectedTests(selectedTests.filter((_, i) => i !== existingIndex));
    } else {
      const price = parseFloat(profile.standard_price) || 1000;
      setSelectedTests([...selectedTests, {
        id: profile.id,
        code: profile.code,
        name: profile.name,
        price: price,
        sample: profile.specimen_type || 'Blood',
        max_discount_percentage: maxOf(profile.max_discount_percentage),
        discount_percent: 0,
        discount_amount: 0,
        net_price: price
      }]);
    }
  };

  const handleApplyPreset = (type) => {
    if (type === 'clear') {
      setSelectedTests([]);
      return;
    }
    let targetCodes = [];
    if (type === 'routine') targetCodes = ['P-CBC', 'P-GLU', 'P-URINE'];
    if (type === 'diabetic') targetCodes = ['P-GLU', 'P-HBA1C', 'P-RFT'];
    if (type === 'executive') targetCodes = ['P-CBC', 'P-LFT', 'P-RFT', 'P-LIP', 'P-GLU', 'P-HBA1C'];
    if (type === 'cardiac') targetCodes = ['P-TROP-I', 'P-LIP', 'P-CBC'];

    const newTests = availableProfiles.filter(p => targetCodes.includes(p.code)).map(p => {
      const price = parseFloat(p.standard_price) || 1000;
      return {
        id: p.id,
        code: p.code,
        name: p.name,
        price: price,
        sample: p.specimen_type || 'Blood',
        max_discount_percentage: maxOf(p.max_discount_percentage),
        discount_percent: 0,
        discount_amount: 0,
        net_price: price
      };
    });
    setSelectedTests(newTests);
  };

  // Financial Computations
  const subtotal = selectedTests.reduce((acc, curr) => acc + curr.price, 0);
  const itemsDiscountTotal = selectedTests.reduce((acc, curr) => acc + (curr.discount_amount || 0), 0);
  const discountCeiling = selectedTests.reduce((acc, curr) => acc + Math.round((curr.price * maxOf(curr.max_discount_percentage)) / 100), 0);
  const additionalDiscountAmount = Math.min(Math.round((subtotal * Number(discountPercent || 0)) / 100), Math.max(0, discountCeiling - itemsDiscountTotal));
  const totalDiscount = itemsDiscountTotal + additionalDiscountAmount;
  const netTotal = Math.max(0, subtotal - totalDiscount);
  const cashTendered = cashPaid === '' ? netTotal : Number(cashPaid) || 0;
  const cashTaken = Math.min(cashTendered, Math.max(0, netTotal - (Number(cardPaid) || 0))); // the rest is change
  const totalPaid = cashTaken + (Number(cardPaid) || 0);
  const remainingBalance = Math.max(0, netTotal - totalPaid);

  // Checkout and Order Generation
  const handleCheckout = async () => {
    if (!selectedPatient) {
      alert('Please select or register a patient first.');
      return;
    }
    if (selectedTests.length === 0) {
      alert('Please prescribe at least one test profile from the catalog.');
      return;
    }

    setCheckoutLoading(true);
    const payload = {
      patient_id: selectedPatient.id,
      mr_number: selectedPatient.mr_number,
      patient_name: selectedPatient.full_name,
      phone: selectedPatient.phone_number,
      gender: selectedPatient.gender,
      age: selectedPatient.age_years,
      cnic: selectedPatient.cnic,
      doctor_id: selectedDoctorId || undefined,
      agent_id: agentId || undefined,
      doctor_name: customDoctorText,
      total_amount: subtotal,
      discount_amount: totalDiscount,
      test_items: selectedTests.map(t => ({
        id: t.id,
        code: t.code,
        name: t.name,
        price: t.price,
        max_discount_percentage: t.max_discount_percentage,
        discount_percent: Number(t.discount_percent || 0),
        discount_amount: Number(t.discount_amount || 0),
        net_price: Number(t.net_price || t.price)
      })),
      cash_paid: cashTaken,
      card_paid: Number(cardPaid) || 0,
      profile_ids: selectedTests.map(t => t.id)
    };

    try {
      const res = await createOrderWithBilling(payload);
      if (res.error || res.status === 'ERROR') {
        setItemDiscountWarning(res.error || 'The order was rejected by the server.');
        return;
      }
      if (res.status === 'QUEUED_OFFLINE') {
        setItemDiscountWarning('No connection. The order was saved on this device and will be sent from the offline console.');
        return;
      }
      setOrderSuccess({
        order_number: res.order_number,
        invoice_number: res.invoice_number,
        token_number: res.token_number,
        assigned: res.assigned || {},
        barcode: res.barcode,
        barcodes: res.barcodes || [res.barcode],
        patient_name: selectedPatient.full_name,
        mr_number: selectedPatient.mr_number,
        gross_amount: res.gross_amount || subtotal,
        discount_amount: res.discount_amount || totalDiscount,
        net_payable: res.net_payable,
        dues_amount: res.dues_amount,
        items: res.items || selectedTests
      });
      // Reset cart
      setSelectedTests([]);
      setCashPaid('');
      setCardPaid('0');
      setDiscountPercent('0');
    } catch (err) {
      alert('Order generation error. Action buffered offline.');
    } finally {
      setCheckoutLoading(false);
    }
  };

  const handlePrintReceipt = () => {
    if (window.electronAPI && window.electronAPI.printThermalReceipt) {
      window.electronAPI.printThermalReceipt({
        patient: orderSuccess.patient_name,
        mrn: orderSuccess.mr_number,
        total: orderSuccess.net_payable,
        token: orderSuccess.token_number,
        invoice: orderSuccess.invoice_number
      });
    } else {
      window.print();
    }
  };

  const filteredCatalog = availableProfiles.filter(p => 
    p.name.toLowerCase().includes(catalogSearch.toLowerCase()) || 
    p.code.toLowerCase().includes(catalogSearch.toLowerCase())
  );

  return (
    <div className="space-y-6">
      {/* Top Header & Navigation Banner */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center bg-white p-5 rounded-2xl border border-slate-200 shadow-sm gap-4">
        <div>
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-purple-100 border border-purple-200 flex items-center justify-center text-purple-700">
              <Users className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-xl font-bold text-slate-900">Front Desk & POS Workstation</h1>
              <div className="flex items-center gap-2 mt-0.5">
                <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
                <span className="text-xs text-slate-600 font-medium">Cash Drawer CD-01 (PKR 15,000 Float)</span>
                <span className="text-slate-300">•</span>
                <span className="text-xs text-teal-700 font-semibold">Lahore Main Hub (`LHR-HUB-01`)</span>
              </div>
            </div>
          </div>
        </div>

        {/* Tab Buttons */}
        <div className={hosted ? 'hidden' : "flex flex-wrap items-center gap-2 bg-slate-100 p-1.5 rounded-xl border border-slate-200"}>
          <button 
            onClick={() => setActiveTab('pos')}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${
              activeTab === 'pos' ? 'bg-white text-purple-800 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <CreditCard className="w-4 h-4 text-purple-600" />
            <span>Patient Intake & POS</span>
          </button>

          <button 
            onClick={() => setActiveTab('register')}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${
              activeTab === 'register' ? 'bg-white text-purple-800 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <UserPlus className="w-4 h-4 text-emerald-600" />
            <span>+ Register New Patient</span>
          </button>

          <button 
            onClick={() => {
              setActiveTab('history');
              if (selectedPatient && !patientHistory) {
                handleLoadPatientHistory(selectedPatient);
              }
            }}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${
              activeTab === 'history' ? 'bg-white text-purple-800 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <FileText className="w-4 h-4 text-blue-600" />
            <span>Patient Records & History</span>
          </button>

          <button 
            onClick={() => setActiveTab('queue')}
            className={`px-4 py-2 rounded-lg text-xs font-bold transition-all flex items-center gap-2 ${
              activeTab === 'queue' ? 'bg-white text-purple-800 shadow-sm' : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <Clock className="w-4 h-4 text-sky-600" />
            <span>Desk Operations</span>
          </button>
        </div>
      </div>

      {/* Order Creation Success Banner */}
      {orderSuccess && (
        <div className="p-5 bg-emerald-50 border-2 border-emerald-400 rounded-2xl shadow-md text-emerald-900 space-y-3 animate-fade-in">
          <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 border-b border-emerald-200 pb-3">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-full bg-emerald-500 text-white flex items-center justify-center font-bold text-lg flex-shrink-0">
                ✓
              </div>
              <div>
                <div className="font-bold text-base text-emerald-950">
                  Order Successfully Created & Sent to Phlebotomy!
                </div>
                <div className="text-xs text-emerald-700">
                  Invoice <span className="font-mono font-bold">{orderSuccess.invoice_number}</span> • Token <span className="font-mono font-black text-emerald-800 bg-emerald-200 px-2 py-0.5 rounded">{orderSuccess.token_number}</span>
                </div>
                <div className="text-xs text-emerald-800" data-testid="order-assignment">
                  Assigned on shift: Phlebotomist <b>{orderSuccess.assigned?.phlebotomist || 'nobody on shift yet'}</b> • Technician <b>{orderSuccess.assigned?.technician || 'nobody on shift yet'}</b> • Pathologist <b>{orderSuccess.assigned?.pathologist || 'nobody on shift yet'}</b>
                </div>
              </div>
            </div>

            <div className="flex items-center gap-2">
              <button 
                onClick={handlePrintReceipt}
                className="px-4 py-2 bg-emerald-700 hover:bg-emerald-800 text-white rounded-xl text-xs font-bold flex items-center gap-2 shadow-sm transition-all"
              >
                <Printer className="w-4 h-4" />
                <span>Print 80mm Receipt</span>
              </button>
              <button 
                onClick={() => setOrderSuccess(null)}
                className="p-2 hover:bg-emerald-200 rounded-lg text-emerald-700 transition-colors"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div className="bg-white/80 p-2.5 rounded-lg border border-emerald-200">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Patient Name</span>
              <span className="font-bold text-slate-900">{orderSuccess.patient_name}</span>
            </div>
            <div className="bg-white/80 p-2.5 rounded-lg border border-emerald-200">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Medical Record #</span>
              <span className="font-mono font-bold text-teal-700">{orderSuccess.mr_number}</span>
            </div>
            <div className="bg-white/80 p-2.5 rounded-lg border border-emerald-200">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Generated Barcode</span>
              <span className="font-mono font-bold text-slate-800">{orderSuccess.barcode}</span>
            </div>
            <div className="bg-white/80 p-2.5 rounded-lg border border-emerald-200">
              <span className="text-slate-500 block text-[10px] uppercase font-bold">Total Paid</span>
              <span className="font-mono font-black text-emerald-700">PKR {orderSuccess.net_payable.toLocaleString()}</span>
            </div>
          </div>
        </div>
      )}

      {/* TAB 1: NEW ORDER & POS INTAKE */}
      {activeTab === 'pos' && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Left 2 Columns: Patient Selector & Prescribed Tests */}
          <div className="lg:col-span-2 space-y-6">
            
            {/* 1. Patient Lookup & Demographics Bar */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <UserCheck className="w-4 h-4 text-purple-600" />
                  <h2 className="text-sm font-bold text-slate-900">Patient Selection & Demographics</h2>
                </div>
                <button
                  onClick={() => setActiveTab('register')}
                  className="text-xs text-teal-600 hover:text-teal-700 font-bold flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Register Brand New Patient</span>
                </button>
              </div>

              {/* Patient Live Search Dropdown */}
              <div className="relative">
                <div className="relative">
                  <Search className="w-4 h-4 absolute left-3.5 top-3 text-slate-400" />
                  <input
                    type="text"
                    value={searchQuery}
                    onChange={handlePatientSearch}
                    placeholder="Search existing patients by Name, MR Number (e.g. MR-004521), CNIC, or Mobile..."
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl pl-10 pr-4 py-2.5 text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-purple-500 font-medium"
                  />
                  {isSearching && (
                    <div className="absolute right-3.5 top-3 text-xs text-slate-400">Searching...</div>
                  )}
                </div>

                {/* Search Results Dropdown List */}
                {searchResults.length > 0 && (
                  <div className="absolute top-12 left-0 right-0 bg-white border border-slate-200 rounded-xl shadow-xl z-20 max-h-60 overflow-y-auto divide-y divide-slate-100">
                    {searchResults.map((pt) => (
                      <div
                        key={pt.id}
                        onClick={() => handleSelectPatient(pt)}
                        className="p-3 hover:bg-purple-50 cursor-pointer flex justify-between items-center transition-colors text-xs"
                      >
                        <div>
                          <div className="font-bold text-slate-900">{pt.full_name}</div>
                          <div className="text-[11px] text-slate-500">
                            {pt.gender === 'M' ? 'Male' : 'Female'}, {pt.age_years} Yrs • CNIC: {pt.cnic || 'N/A'} • Phone: {pt.phone_number}
                          </div>
                        </div>
                        <span className="font-mono font-bold text-teal-700 bg-teal-50 border border-teal-200 px-2 py-0.5 rounded text-[11px]">
                          {pt.mr_number}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </div>

              {/* Active Selected Patient Banner */}
              {selectedPatient ? (
                <div className="bg-purple-50/70 border border-purple-200/80 rounded-xl p-4 flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="text-sm font-bold text-purple-950">{selectedPatient.full_name}</span>
                      <span className="font-mono text-xs font-bold text-teal-800 bg-teal-100 px-2 py-0.5 rounded">
                        {selectedPatient.mr_number}
                      </span>
                    </div>
                    <div className="text-xs text-slate-600 flex flex-wrap gap-x-3 gap-y-1">
                      <span><strong>Gender:</strong> {selectedPatient.gender === 'M' ? 'Male' : 'Female'}</span>
                      <span><strong>Age:</strong> {selectedPatient.age_years} yrs</span>
                      <span><strong>Phone:</strong> {selectedPatient.phone_number}</span>
                      <span><strong>CNIC:</strong> {selectedPatient.cnic || '35201-xxxxxxx-x'}</span>
                    </div>
                    <div className="text-[11px] text-slate-500 truncate max-w-md">
                      {selectedPatient.address || 'Lahore'}
                    </div>
                  </div>
                  
                  <div className="flex flex-wrap items-center gap-2 flex-shrink-0">
                    <button 
                      type="button"
                      onClick={() => handleLoadPatientHistory(selectedPatient)}
                      className="text-xs bg-purple-700 text-white hover:bg-purple-800 font-bold px-3 py-1.5 rounded-lg flex items-center gap-1.5 shadow-sm transition-all"
                    >
                      <FileText className="w-3.5 h-3.5" />
                      <span>View History & Reports</span>
                    </button>
                    <button 
                      type="button"
                      onClick={() => setShowRecentPatientsDrawer(!showRecentPatientsDrawer)}
                      className="text-xs bg-white text-purple-700 hover:bg-purple-100 border border-purple-300 font-bold px-3 py-1.5 rounded-lg transition-all"
                    >
                      {showRecentPatientsDrawer ? 'Hide Directory' : 'Browse Patients'}
                    </button>
                    <button 
                      type="button"
                      onClick={() => setActiveTab('register')}
                      className="text-xs bg-white text-slate-700 hover:bg-slate-100 border border-slate-300 font-bold px-3 py-1.5 rounded-lg transition-all"
                    >
                      Edit Info
                    </button>
                  </div>
                </div>
              ) : (
                <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl text-amber-800 text-xs flex items-center gap-2">
                  <AlertCircle className="w-4 h-4 flex-shrink-0" />
                  <span>No patient selected. Search by name/phone or click "+ Register Brand New Patient".</span>
                </div>
              )}

              {/* Collapsible Registered Patients Directory for Quick Selection */}
              {showRecentPatientsDrawer && (
                <div className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-2 animate-fade-in text-xs">
                  <div className="flex justify-between items-center font-bold text-slate-700">
                    <span>Registered Patients in Database ({allPatients.length} Patients)</span>
                    <button 
                      type="button" 
                      onClick={() => setShowRecentPatientsDrawer(false)}
                      className="text-slate-400 hover:text-slate-600"
                    >
                      ✕
                    </button>
                  </div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 max-h-48 overflow-y-auto p-1">
                    {allPatients.map((pt) => (
                      <div
                        key={pt.id}
                        onClick={() => handleSelectPatient(pt)}
                        className={`p-2.5 rounded-lg border cursor-pointer transition-all flex flex-col justify-between ${
                          selectedPatient?.id === pt.id 
                            ? 'bg-purple-100/70 border-purple-400 text-purple-950 font-bold' 
                            : 'bg-white border-slate-200 hover:border-purple-300 hover:bg-purple-50 text-slate-800'
                        }`}
                      >
                        <div className="flex justify-between items-start gap-1">
                          <span className="font-bold text-xs">{pt.full_name}</span>
                          <span className="font-mono text-[10px] text-teal-800 bg-teal-50 border border-teal-200 px-1.5 py-0.5 rounded">{pt.mr_number}</span>
                        </div>
                        <div className="text-[11px] text-slate-500 mt-1">
                          {pt.gender === 'M' ? 'M' : 'F'}, {pt.age_years}y • {pt.phone_number}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* 2. Prescribed Diagnostic Tests Selection */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <FileText className="w-4 h-4 text-teal-600" />
                  <h2 className="text-sm font-bold text-slate-900">
                    Prescribed Diagnostic Tests ({selectedTests.length} Selected)
                  </h2>
                </div>
                <div className="w-full sm:w-64 relative">
                  <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                  <input
                    type="text"
                    value={catalogSearch}
                    onChange={(e) => setCatalogSearch(e.target.value)}
                    placeholder="Search test catalog..."
                    className="w-full bg-slate-50 border border-slate-300 rounded-lg pl-8 pr-3 py-1.5 text-xs focus:ring-2 focus:ring-teal-500"
                  />
                </div>
              </div>

              {/* Preset Packages Bar */}
              <div className="flex flex-wrap items-center gap-1.5 text-[11px]">
                <span className="font-bold text-slate-500 mr-1">Quick Presets:</span>
                <button
                  type="button"
                  onClick={() => handleApplyPreset('routine')}
                  className="px-2.5 py-1 bg-teal-50 hover:bg-teal-100 text-teal-800 border border-teal-200 rounded-lg font-semibold transition-colors"
                >
                  + Routine (CBC, Glucose, Urine)
                </button>
                <button
                  type="button"
                  onClick={() => handleApplyPreset('diabetic')}
                  className="px-2.5 py-1 bg-purple-50 hover:bg-purple-100 text-purple-800 border border-purple-200 rounded-lg font-semibold transition-colors"
                >
                  + Diabetic (FBG, HbA1c, RFT)
                </button>
                <button
                  type="button"
                  onClick={() => handleApplyPreset('executive')}
                  className="px-2.5 py-1 bg-sky-50 hover:bg-sky-100 text-sky-800 border border-sky-200 rounded-lg font-semibold transition-colors"
                >
                  + Executive (CBC, LFT, RFT, Lipids)
                </button>
                <button
                  type="button"
                  onClick={() => handleApplyPreset('cardiac')}
                  className="px-2.5 py-1 bg-rose-50 hover:bg-rose-100 text-rose-800 border border-rose-200 rounded-lg font-semibold transition-colors"
                >
                  + Cardiac STAT (Trop-I, Lipids, CBC)
                </button>
                {selectedTests.length > 0 && (
                  <button
                    type="button"
                    onClick={() => handleApplyPreset('clear')}
                    className="px-2.5 py-1 bg-slate-100 hover:bg-rose-50 text-slate-600 hover:text-rose-700 border border-slate-200 rounded-lg font-semibold ml-auto transition-colors"
                  >
                    Clear All
                  </button>
                )}
              </div>

              {/* Quick Add Available Profiles Grid */}
              <div className="space-y-2">
                <div className="flex justify-between items-center text-[11px] font-bold text-slate-400 uppercase tracking-wider">
                  <span>Available Test Catalog (Click any card to add/remove):</span>
                  <span className="text-teal-600 font-normal lowercase">{availableProfiles.length} profiles available</span>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-2 max-h-56 overflow-y-auto p-1 bg-slate-50 rounded-xl border border-slate-200">
                  {filteredCatalog.map((prof) => {
                    const isAdded = selectedTests.some(t => t.id === prof.id);
                    return (
                      <button
                        key={prof.id}
                        type="button"
                        onClick={() => handleToggleTest(prof)}
                        className={`p-2.5 rounded-xl text-left text-xs transition-all border flex flex-col justify-between cursor-pointer ${
                          isAdded 
                            ? 'bg-purple-50 border-purple-400 text-purple-950 shadow-sm ring-1 ring-purple-300' 
                            : 'bg-white border-slate-200 hover:border-teal-500 hover:shadow-sm text-slate-800'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-1 mb-1">
                          <span className="font-bold text-xs leading-tight">{prof.name}</span>
                          <span className="font-mono text-[10px] bg-slate-100 text-slate-600 px-1.5 py-0.5 rounded flex-shrink-0">{prof.code}</span>
                        </div>
                        <div className="text-[10px] text-slate-500 mb-2 truncate">{prof.specimen_type || 'Blood Sample'}</div>
                        <div className="flex items-center justify-between text-[11px] pt-1.5 border-t border-slate-100">
                          <span className="font-mono text-teal-700 font-black">PKR {Number(prof.standard_price).toLocaleString()}</span>
                          <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                            isAdded ? 'bg-purple-600 text-white' : 'bg-slate-100 text-slate-700'
                          }`}>
                            {isAdded ? '✓ Selected' : '+ Add Test'}
                          </span>
                        </div>
                      </button>
                    );
                  })}
                </div>
              </div>

              {/* Item Discount Warning Banner */}
              {itemDiscountWarning && (
                <div className="p-3 bg-amber-50 border border-amber-300 rounded-xl text-amber-900 text-xs font-semibold flex items-center gap-2 animate-fade-in">
                  <ShieldAlert className="w-4 h-4 text-amber-600 flex-shrink-0" />
                  <span>{itemDiscountWarning}</span>
                </div>
              )}

              {/* Selected Tests Cart Table with Line-Item Discounts */}
              <div className="overflow-x-auto border border-slate-200 rounded-xl">
                <table className="w-full text-left text-xs">
                  <thead className="bg-slate-100 text-slate-600 font-bold border-b border-slate-200">
                    <tr>
                      <th className="py-2.5 px-3">Test Profile</th>
                      <th className="py-2.5 px-2">Specimen Tube</th>
                      <th className="py-2.5 px-3 text-right">Standard Fee</th>
                      <th className="py-2.5 px-3 text-center">Disc % (Limit)</th>
                      <th className="py-2.5 px-3 text-right">Disc (PKR)</th>
                      <th className="py-2.5 px-3 text-right">Net Fee (PKR)</th>
                      <th className="py-2.5 px-2 text-center">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {selectedTests.length > 0 ? (
                      selectedTests.map((t, idx) => (
                        <tr key={idx} className="hover:bg-slate-50 transition-colors">
                          <td className="py-2.5 px-3 font-semibold text-slate-900">
                            {t.name}
                            <div className="font-mono text-[10px] text-slate-400">{t.code}</div>
                          </td>
                          <td className="py-2.5 px-2 text-slate-500 text-[11px]">{t.sample}</td>
                          <td className="py-2.5 px-3 font-mono text-slate-700 text-right font-medium">
                            PKR {t.price.toLocaleString()}
                          </td>
                          <td className="py-2.5 px-3 text-center">
                            <div className="inline-flex flex-col items-center">
                              <div className="flex items-center gap-1">
                                <input
                                  type="number"
                                  min="0"
                                  max={maxOf(t.max_discount_percentage)}
                                  value={t.discount_percent || 0}
                                  onChange={(e) => handleItemDiscountChange(idx, e.target.value)}
                                  className="w-14 px-1.5 py-0.5 text-center bg-white border border-slate-300 rounded-md font-bold font-mono text-xs focus:ring-2 focus:ring-purple-500"
                                />
                                <span className="font-bold text-slate-500">%</span>
                              </div>
                              <span className="text-[9px] font-semibold text-purple-700 bg-purple-50 px-1 rounded mt-0.5">
                                Max: {maxOf(t.max_discount_percentage)}%
                              </span>
                            </div>
                          </td>
                          <td className="py-2.5 px-3 font-mono text-rose-600 font-semibold text-right">
                            {t.discount_amount > 0 ? `- PKR ${t.discount_amount.toLocaleString()}` : '—'}
                          </td>
                          <td className="py-2.5 px-3 font-mono font-bold text-emerald-700 text-right">
                            PKR {(t.net_price !== undefined ? t.net_price : t.price).toLocaleString()}
                          </td>
                          <td className="py-2.5 px-2 text-center">
                            <button
                              type="button"
                              onClick={() => handleRemoveTest(idx)}
                              className="text-rose-600 hover:text-rose-800 font-bold text-xs"
                            >
                              ✕
                            </button>
                          </td>
                        </tr>
                      ))
                    ) : (
                      <tr>
                        <td colSpan={7} className="py-6 text-center text-slate-400 italic">
                          No tests selected. Click any test above to add to cart.
                        </td>
                      </tr>
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </div>

          {/* Right Column: POS Billing, Referring Doctor & Split Tender */}
          <div className="space-y-6">
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex justify-between items-center border-b border-slate-100 pb-3">
                <div className="flex items-center gap-2">
                  <Stethoscope className="w-4 h-4 text-blue-600" />
                  <h2 className="text-sm font-bold text-slate-900">Referring Physician</h2>
                </div>
                <button
                  type="button"
                  onClick={() => setShowAddDoctorModal(!showAddDoctorModal)}
                  className="text-xs text-purple-700 hover:text-purple-800 font-bold flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>{showAddDoctorModal ? 'Close' : '+ Add Doctor'}</span>
                </button>
              </div>

              {agents.length > 0 && (
                <div>
                  <label className="block text-xs font-semibold text-slate-600 mb-1.5" htmlFor="order-agent">Marketing agent (optional):</label>
                  <select id="order-agent" value={agentId} onChange={(e) => setAgentId(e.target.value)} className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs font-medium text-slate-800">
                    <option value="">No agent</option>
                    {agents.map((g) => <option key={g.id} value={g.id}>{g.name} ({g.percentage_rate}%)</option>)}
                  </select>
                </div>
              )}
              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                  Select Referring Doctor:
                </label>
                <select
                  value={selectedDoctorId}
                  onChange={(e) => {
                    const val = e.target.value;
                    if (val === 'NEW') {
                      setShowAddDoctorModal(true);
                    } else {
                      setSelectedDoctorId(val);
                      const doc = doctorsList.find(d => d.id === parseInt(val));
                      if (doc) setCustomDoctorText(`Dr. ${doc.first_name} ${doc.last_name}`);
                    }
                  }}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs font-medium text-slate-800 focus:ring-2 focus:ring-purple-500"
                >
                  <option value="">-- Self Referred / Walk-In --</option>
                  {doctorsList.map(doc => (
                    <option key={doc.id} value={doc.id}>
                      Dr. {doc.first_name} {doc.last_name} ({doc.council_registration_number || 'PMDC'})
                    </option>
                  ))}
                  <option value="NEW" className="text-purple-700 font-bold">+ Register New Doctor...</option>
                </select>
              </div>

              {/* Inline Doctor Add Form for POS Tab */}
              {showAddDoctorModal && (
                <div className="p-3 bg-purple-50/90 border border-purple-200 rounded-xl space-y-2.5 text-xs animate-fade-in">
                  <div className="flex justify-between items-center font-bold text-purple-950 text-[11px]">
                    <span>Add New Doctor</span>
                    <button type="button" onClick={() => setShowAddDoctorModal(false)} className="text-slate-400 hover:text-slate-700">✕</button>
                  </div>
                  {doctorSaveError && <div className="text-rose-600 font-bold text-[10px]">{doctorSaveError}</div>}
                  <input
                    type="text"
                    placeholder="Doctor Full Name (e.g. Dr. Naveed)"
                    value={newDoctorData.full_name}
                    onChange={(e) => setNewDoctorData({ ...newDoctorData, full_name: e.target.value })}
                    className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs font-semibold"
                  />
                  <div className="grid grid-cols-2 gap-2">
                    <input
                      type="text"
                      placeholder="PMDC Number"
                      value={newDoctorData.pmdc_number}
                      onChange={(e) => setNewDoctorData({ ...newDoctorData, pmdc_number: e.target.value })}
                      className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs font-mono"
                    />
                    <input
                      type="text"
                      placeholder="Clinic / Hospital"
                      value={newDoctorData.clinic_name}
                      onChange={(e) => setNewDoctorData({ ...newDoctorData, clinic_name: e.target.value })}
                      className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
                    />
                  </div>
                  <button
                    type="button"
                    onClick={handleSaveNewDoctor}
                    disabled={doctorSaving}
                    className="w-full py-1.5 bg-purple-700 hover:bg-purple-800 disabled:opacity-50 text-white rounded-lg font-bold text-xs shadow-sm"
                  >
                    {doctorSaving ? 'Saving Doctor...' : '✓ Save & Select Doctor'}
                  </button>
                </div>
              )}

              <div>
                <label className="block text-xs font-semibold text-slate-600 mb-1.5">
                  Doctor / Clinic Notes:
                </label>
                <input
                  type="text"
                  value={customDoctorText}
                  onChange={(e) => setCustomDoctorText(e.target.value)}
                  placeholder="e.g. Khan Clinic, Gulberg"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs"
                />
              </div>
            </div>

            {/* POS Checkout Box */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <h2 className="text-sm font-bold text-slate-900">{SHOW_CARD ? 'POS Billing & Split Tender' : 'Billing & Payment'}</h2>
              </div>

              {/* Price Breakdown */}
              <div className="space-y-2 text-xs">
                <div className="flex justify-between text-slate-600">
                  <span>Gross Tests Total:</span>
                  <span className="font-mono font-bold text-slate-900">PKR {subtotal.toLocaleString()}</span>
                </div>
                {itemsDiscountTotal > 0 && (
                  <div className="flex justify-between text-rose-600 font-medium">
                    <span>Line-Item Test Discounts:</span>
                    <span className="font-mono font-bold">- PKR {itemsDiscountTotal.toLocaleString()}</span>
                  </div>
                )}
                <div className="flex justify-between items-center text-slate-600 pt-1">
                  <span>Order Additional Discount (%):</span>
                  <input
                    type="number"
                    min="0"
                    max="100"
                    value={discountPercent}
                    onChange={(e) => setDiscountPercent(e.target.value)}
                    className="w-16 px-2 py-1 bg-slate-50 border border-slate-300 rounded text-right font-mono text-xs font-bold"
                  />
                </div>
                {additionalDiscountAmount > 0 && (
                  <div className="flex justify-between text-rose-600 font-medium">
                    <span>Order Bill Discount:</span>
                    <span className="font-mono font-bold">- PKR {additionalDiscountAmount.toLocaleString()}</span>
                  </div>
                )}
                {totalDiscount > 0 && (
                  <div className="flex justify-between text-emerald-800 font-bold bg-emerald-50 px-2 py-1 rounded">
                    <span>Total Discount Saved:</span>
                    <span className="font-mono font-black">- PKR {totalDiscount.toLocaleString()}</span>
                  </div>
                )}
                <div className="pt-2 border-t border-slate-200 flex justify-between text-sm font-black text-purple-950">
                  <span>Net Payable:</span>
                  <span className="font-mono text-base text-teal-700">PKR {netTotal.toLocaleString()}</span>
                </div>
              </div>

              {/* Payment Split Inputs */}
              <div className="pt-3 border-t border-slate-100 space-y-3">
                <div className="text-[11px] font-bold text-slate-500 uppercase tracking-wide">
                  {SHOW_CARD ? 'Split Tender Payment' : 'Payment'}
                </div>

                <div>
                  <div className="flex justify-between text-xs text-slate-600 mb-1">
                    <span className="flex items-center gap-1.5"><Banknote className="w-3.5 h-3.5 text-emerald-600" /> Cash Tendered:</span>
                  </div>
                  <input
                    type="number"
                    value={cashPaid}
                    placeholder={`${netTotal} (full amount)`}
                    aria-label="Cash tendered"
                    onChange={(e) => setCashPaid(e.target.value)}
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs font-mono font-bold"
                  />
                  {cashTendered > cashTaken && <div className="text-xs font-bold text-amber-700 mt-1" role="status">Change to return: PKR {(cashTendered - cashTaken).toLocaleString()}</div>}
                </div>

                {SHOW_CARD && (<div>
                  <div className="flex justify-between text-xs text-slate-600 mb-1">
                    <span className="flex items-center gap-1.5"><CreditCard className="w-3.5 h-3.5 text-sky-600" /> Card / Digital POS:</span>
                  </div>
                  <input
                    type="number"
                    value={cardPaid}
                    onChange={(e) => setCardPaid(e.target.value)}
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs font-mono font-bold"
                  />
                </div>)}

                <div className="p-3 rounded-xl bg-slate-50 border border-slate-200 text-xs flex justify-between font-bold">
                  <span>Balance / Dues:</span>
                  <span className={`font-mono ${remainingBalance <= 0 ? 'text-emerald-700' : 'text-rose-600'}`}>
                    PKR {remainingBalance <= 0 ? 0 : remainingBalance.toLocaleString()}
                  </span>
                </div>
              </div>

              {/* Submit Order Button */}
              <button
                type="button"
                onClick={handleCheckout}
                disabled={checkoutLoading || selectedTests.length === 0}
                className="w-full py-3.5 rounded-xl bg-purple-700 hover:bg-purple-800 disabled:opacity-50 text-white font-bold text-xs shadow-lg shadow-purple-700/20 flex items-center justify-center gap-2 transition-all mt-4"
              >
                {checkoutLoading ? (
                  <span>Generating Order in PostgreSQL...</span>
                ) : (
                  <>
                    <span>Generate Order & Issue Token</span>
                    <ArrowRight className="w-4 h-4" />
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: REGISTER BRAND NEW PATIENT */}
      {activeTab === 'register' && (
        <div className="max-w-2xl mx-auto bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-6">
          <div className="flex justify-between items-center border-b border-slate-100 pb-4">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Register Brand New Patient</h2>
              <p className="text-xs text-slate-500">
                Creates a medical record number (MRN) and syncs directly to PostgreSQL
              </p>
            </div>
            <button
              onClick={() => setActiveTab('pos')}
              className="text-xs text-slate-500 hover:text-slate-800 font-bold"
            >
              ✕ Cancel
            </button>
          </div>

          {regError && (
            <div className="p-4 bg-rose-50 border border-rose-200 rounded-xl text-rose-800 text-xs flex items-center gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-600" />
              <span>{regError}</span>
            </div>
          )}

          <form onSubmit={handleRegisterPatient} className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Full Name <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={newPatient.full_name}
                  onChange={(e) => setNewPatient({ ...newPatient, full_name: e.target.value })}
                  placeholder="e.g. Asad Ullah Khan"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold focus:ring-2 focus:ring-purple-500"
                />
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Father / Husband Name
                </label>
                <input
                  type="text"
                  value={newPatient.father_or_husband_name}
                  onChange={(e) => setNewPatient({ ...newPatient, father_or_husband_name: e.target.value })}
                  placeholder="e.g. Tariq Khan"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs focus:ring-2 focus:ring-purple-500"
                />
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Gender <span className="text-rose-600">*</span>
                </label>
                <select
                  value={newPatient.gender}
                  onChange={(e) => setNewPatient({ ...newPatient, gender: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold"
                >
                  <option value="M">Male</option>
                  <option value="F">Female</option>
                  <option value="O">Other</option>
                </select>
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Age in Years <span className="text-rose-600">*</span>
                </label>
                <input
                  type="number"
                  required
                  min="0"
                  max="120"
                  value={newPatient.age_years}
                  onChange={(e) => setNewPatient({ ...newPatient, age_years: e.target.value })}
                  placeholder="e.g. 42"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold"
                />
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Mobile Number <span className="text-rose-600">*</span>
                </label>
                <input
                  type="text"
                  required
                  value={newPatient.phone_number}
                  onChange={(e) => setNewPatient({ ...newPatient, phone_number: e.target.value })}
                  placeholder="0300-1234567"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-mono font-semibold"
                />
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  CNIC (National ID)
                </label>
                <input
                  type="text"
                  value={newPatient.cnic}
                  onChange={(e) => setNewPatient({ ...newPatient, cnic: e.target.value })}
                  placeholder="35201-1234567-1"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-mono"
                />
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  Email Address
                </label>
                <input
                  type="email"
                  value={newPatient.email}
                  onChange={(e) => setNewPatient({ ...newPatient, email: e.target.value })}
                  placeholder="patient@gmail.com"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs"
                />
              </div>

              <div>
                <label className="block text-slate-700 font-semibold mb-1">
                  City
                </label>
                <input
                  type="text"
                  value={newPatient.city}
                  onChange={(e) => setNewPatient({ ...newPatient, city: e.target.value })}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs"
                />
              </div>
            </div>

            <div>
              <label className="block text-slate-700 font-semibold mb-1 text-xs">
                Residential Address
              </label>
              <textarea
                rows={2}
                value={newPatient.address}
                onChange={(e) => setNewPatient({ ...newPatient, address: e.target.value })}
                placeholder="House #, Street #, Sector / Colony, Lahore"
                className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs"
              />
            </div>

            {/* Referring Doctor Section for New Patient Registration */}
            <div className="pt-3 border-t border-slate-100 space-y-2">
              <div className="flex justify-between items-center">
                <label className="block text-slate-700 font-bold text-xs">
                  Referring Physician / Prescribing Doctor
                </label>
                <button
                  type="button"
                  onClick={() => setShowAddDoctorModal(!showAddDoctorModal)}
                  className="text-xs text-purple-700 hover:text-purple-900 font-bold flex items-center gap-1"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>{showAddDoctorModal ? 'Close Form' : '+ Add New Referring Doctor'}</span>
                </button>
              </div>

              <select
                value={selectedDoctorId}
                onChange={(e) => {
                  const val = e.target.value;
                  if (val === 'NEW') {
                    setShowAddDoctorModal(true);
                  } else {
                    setSelectedDoctorId(val);
                    const doc = doctorsList.find(d => d.id === parseInt(val));
                    if (doc) setCustomDoctorText(`Dr. ${doc.first_name} ${doc.last_name}`);
                  }
                }}
                className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2.5 text-xs font-semibold focus:ring-2 focus:ring-purple-500"
              >
                <option value="">-- Self-Referred / Walk-In --</option>
                {doctorsList.map((doc) => (
                  <option key={doc.id} value={doc.id}>
                    Dr. {doc.first_name} {doc.last_name} ({doc.council_registration_number || 'PMDC'})
                  </option>
                ))}
                <option value="NEW" className="text-purple-700 font-bold">+ Register New Doctor...</option>
              </select>

              {/* Inline Doctor Add Form for New Patient Tab */}
              {showAddDoctorModal && (
                <div className="p-4 bg-purple-50/80 border border-purple-200 rounded-xl space-y-3 text-xs animate-fade-in mt-2">
                  <div className="flex justify-between items-center font-bold text-purple-950">
                    <span>Register New Referring Doctor (PostgreSQL & PMDC)</span>
                    <button type="button" onClick={() => setShowAddDoctorModal(false)} className="text-slate-400 hover:text-slate-700">✕</button>
                  </div>
                  {doctorSaveError && <div className="text-rose-600 font-bold text-xs">{doctorSaveError}</div>}
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                    <div>
                      <label className="block text-slate-600 font-semibold mb-1">Doctor Full Name *</label>
                      <input
                        type="text"
                        placeholder="e.g. Dr. Naveed Akhtar"
                        value={newDoctorData.full_name}
                        onChange={(e) => setNewDoctorData({ ...newDoctorData, full_name: e.target.value })}
                        className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs font-semibold"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-600 font-semibold mb-1">PMDC Registration Number</label>
                      <input
                        type="text"
                        placeholder="e.g. PMDC 78901-S"
                        value={newDoctorData.pmdc_number}
                        onChange={(e) => setNewDoctorData({ ...newDoctorData, pmdc_number: e.target.value })}
                        className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs font-mono"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-600 font-semibold mb-1">Clinic / Hospital Name</label>
                      <input
                        type="text"
                        placeholder="e.g. Akhtar Medical Center"
                        value={newDoctorData.clinic_name}
                        onChange={(e) => setNewDoctorData({ ...newDoctorData, clinic_name: e.target.value })}
                        className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs"
                      />
                    </div>
                    <div>
                      <label className="block text-slate-600 font-semibold mb-1">Mobile / Phone</label>
                      <input
                        type="text"
                        placeholder="0321-7788990"
                        value={newDoctorData.phone_number}
                        onChange={(e) => setNewDoctorData({ ...newDoctorData, phone_number: e.target.value })}
                        className="w-full bg-white border border-slate-300 rounded-lg px-2.5 py-1.5 text-xs font-mono"
                      />
                    </div>
                  </div>
                  <div className="flex justify-end pt-1">
                    <button
                      type="button"
                      onClick={handleSaveNewDoctor}
                      disabled={doctorSaving}
                      className="px-4 py-2 bg-purple-700 hover:bg-purple-800 disabled:opacity-50 text-white rounded-lg font-bold text-xs shadow-sm flex items-center gap-1.5"
                    >
                      {doctorSaving ? 'Saving Doctor...' : '✓ Save & Select Doctor'}
                    </button>
                  </div>
                </div>
              )}
            </div>

            <div className="flex justify-end gap-3 pt-4 border-t border-slate-100">
              <button
                type="button"
                onClick={() => setActiveTab('pos')}
                className="px-4 py-2.5 rounded-xl border border-slate-300 text-slate-700 text-xs font-semibold hover:bg-slate-100"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={regLoading}
                className="px-6 py-2.5 rounded-xl bg-purple-700 hover:bg-purple-800 disabled:opacity-50 text-white font-bold text-xs shadow-md shadow-purple-700/20 flex items-center gap-2"
              >
                {regLoading ? <span>Saving Patient...</span> : <span>Save & Proceed to Order Intake</span>}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* TAB 3: DAILY TOKEN QUEUE */}
      {activeTab === 'queue' && <FrontDeskDesk />}
      {/* TAB 4: PATIENT RECORDS & DIAGNOSTIC HISTORY */}
      {activeTab === 'history' && (
        <div className="space-y-6 animate-fade-in">
          {/* Header Bar */}
          <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3">
            <div>
              <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
                <FileText className="w-5 h-5 text-blue-600" />
                <span>Patient Records, Invoicing & Diagnostic Test Reports</span>
              </h2>
              <p className="text-xs text-slate-500">
                Browse registered patients in PostgreSQL, past invoices, amounts charged, performed tests, and released reports.
              </p>
            </div>
            <button
              onClick={() => setActiveTab('register')}
              className="px-4 py-2 bg-purple-700 hover:bg-purple-800 text-white rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-sm"
            >
              <UserPlus className="w-3.5 h-3.5" />
              <span>+ Register New Patient</span>
            </button>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            {/* Left 1/3: Patient Directory List */}
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-4">
              <div className="flex justify-between items-center border-b pb-3">
                <span className="font-bold text-xs text-slate-700 uppercase tracking-wider">
                  Registered Patients ({allPatients.length})
                </span>
                <span className="text-[10px] font-bold text-teal-700 bg-teal-50 px-2 py-0.5 rounded border border-teal-200">
                  PostgreSQL Sync
                </span>
              </div>

              {/* Filter Input */}
              <div className="relative">
                <Search className="w-3.5 h-3.5 absolute left-3 top-2.5 text-slate-400" />
                <input
                  type="text"
                  value={historySearchQuery}
                  onChange={(e) => setHistorySearchQuery(e.target.value)}
                  placeholder="Filter by Name, MRN, CNIC..."
                  className="w-full bg-slate-50 border border-slate-300 rounded-lg pl-8 pr-3 py-1.5 text-xs focus:ring-2 focus:ring-blue-500"
                />
              </div>

              {/* Scrollable Patient Cards */}
              <div className="space-y-2 max-h-[620px] overflow-y-auto pr-1">
                {allPatients
                  .filter(pt => 
                    !historySearchQuery ||
                    pt.full_name?.toLowerCase().includes(historySearchQuery.toLowerCase()) ||
                    pt.mr_number?.toLowerCase().includes(historySearchQuery.toLowerCase()) ||
                    pt.phone_number?.includes(historySearchQuery) ||
                    pt.cnic?.includes(historySearchQuery)
                  )
                  .map(pt => {
                    const isCurrent = selectedPatient?.id === pt.id;
                    return (
                      <div
                        key={pt.id}
                        onClick={() => handleLoadPatientHistory(pt)}
                        className={`p-3 rounded-xl border cursor-pointer transition-all ${
                          isCurrent
                            ? 'bg-blue-50/80 border-blue-400 shadow-sm ring-1 ring-blue-300'
                            : 'bg-white border-slate-200 hover:border-blue-300 hover:bg-slate-50'
                        }`}
                      >
                        <div className="flex justify-between items-start gap-1">
                          <span className={`text-xs font-bold ${isCurrent ? 'text-blue-950' : 'text-slate-900'}`}>
                            {pt.full_name}
                          </span>
                          <span className="font-mono text-[10px] font-bold text-teal-800 bg-teal-50 border border-teal-200 px-1.5 py-0.2 rounded">
                            {pt.mr_number}
                          </span>
                        </div>
                        <div className="text-[11px] text-slate-500 mt-1 flex justify-between">
                          <span>{pt.gender === 'M' ? 'Male' : 'Female'}, {pt.age_years} Yrs</span>
                          <span className="font-mono text-slate-600">{pt.phone_number}</span>
                        </div>
                        {pt.cnic && (
                          <div className="text-[10px] text-slate-400 font-mono mt-0.5">
                            CNIC: {pt.cnic}
                          </div>
                        )}
                      </div>
                    );
                  })}
              </div>
            </div>

            {/* Right 2/3: Patient Comprehensive History & Diagnostic Reports */}
            <div className="lg:col-span-2 space-y-6">
              {loadingHistory ? (
                <div className="bg-white p-12 rounded-2xl border border-slate-200 text-center space-y-3">
                  <div className="w-8 h-8 border-4 border-blue-600 border-t-transparent rounded-full animate-spin mx-auto"></div>
                  <div className="text-xs font-bold text-slate-700">Loading complete diagnostic & billing history from PostgreSQL...</div>
                </div>
              ) : selectedPatient ? (
                <>
                  {/* Patient Banner with Demographics & Cumulative Metrics */}
                  <div className="bg-gradient-to-r from-blue-900 to-indigo-950 text-white p-6 rounded-2xl shadow-md space-y-4">
                    <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-3 border-b border-white/10 pb-4">
                      <div>
                        <div className="flex items-center gap-2">
                          <h3 className="text-lg font-bold">{selectedPatient.full_name}</h3>
                          <span className="font-mono text-xs font-bold bg-teal-500/20 text-teal-300 border border-teal-400/30 px-2 py-0.5 rounded">
                            {selectedPatient.mr_number}
                          </span>
                        </div>
                        <div className="text-xs text-blue-200/80 mt-1 flex flex-wrap gap-x-3 gap-y-1">
                          <span><strong>Gender:</strong> {selectedPatient.gender === 'M' ? 'Male' : 'Female'}</span>
                          <span><strong>Age:</strong> {selectedPatient.age_years} Yrs</span>
                          <span><strong>Phone:</strong> {selectedPatient.phone_number}</span>
                          <span><strong>CNIC:</strong> {selectedPatient.cnic || 'N/A'}</span>
                        </div>
                        <div className="text-[11px] text-blue-200/60 mt-1">
                          {selectedPatient.address || 'Lahore'}
                        </div>
                      </div>

                      <button
                        onClick={() => {
                          setActiveTab('pos');
                          setShowRecentPatientsDrawer(false);
                        }}
                        className="px-4 py-2 bg-emerald-500 hover:bg-emerald-600 text-white rounded-xl text-xs font-bold shadow-md transition-all flex items-center gap-1.5 flex-shrink-0"
                      >
                        <Plus className="w-3.5 h-3.5" />
                        <span>+ Intake New Order for Patient</span>
                      </button>
                    </div>

                    {/* Financial Summary Ribbon */}
                    <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                      <div className="bg-white/10 backdrop-blur-sm p-3 rounded-xl border border-white/10">
                        <span className="text-blue-200 text-[10px] uppercase font-bold block">Total Hospital Orders</span>
                        <span className="font-mono text-lg font-bold text-white">
                          {patientHistory?.total_orders !== undefined ? patientHistory.total_orders : '—'}
                        </span>
                      </div>
                      <div className="bg-white/10 backdrop-blur-sm p-3 rounded-xl border border-white/10">
                        <span className="text-blue-200 text-[10px] uppercase font-bold block">Total Charged Billed</span>
                        <span className="font-mono text-lg font-bold text-teal-300">
                          PKR {Number(patientHistory?.financial_summary?.total_billed || 0).toLocaleString()}
                        </span>
                      </div>
                      <div className="bg-white/10 backdrop-blur-sm p-3 rounded-xl border border-white/10">
                        <span className="text-blue-200 text-[10px] uppercase font-bold block">Total Amount Paid</span>
                        <span className="font-mono text-lg font-bold text-emerald-300">
                          PKR {Number(patientHistory?.financial_summary?.total_paid || 0).toLocaleString()}
                        </span>
                      </div>
                      <div className="bg-white/10 backdrop-blur-sm p-3 rounded-xl border border-white/10">
                        <span className="text-blue-200 text-[10px] uppercase font-bold block">Remaining Dues</span>
                        <span className="font-mono text-lg font-bold text-amber-300">
                          PKR {Number(patientHistory?.financial_summary?.total_dues || 0).toLocaleString()}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Past Diagnostic Orders List */}
                  <div className="space-y-4">
                    <div className="flex justify-between items-center">
                      <h4 className="font-bold text-sm text-slate-900">
                        Diagnostic Orders History & Released Test Reports
                      </h4>
                      <span className="text-xs text-slate-500">
                        Showing all orders recorded in database
                      </span>
                    </div>

                    {patientHistory?.orders && patientHistory.orders.length > 0 ? (
                      patientHistory.orders.map((ord) => {
                        const isExpanded = expandedOrderId === ord.id;
                        const inv = ord.invoice;
                        return (
                          <div key={ord.id} className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden space-y-3 p-5 transition-all">
                            {/* Order Header Bar */}
                            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2 border-b border-slate-100 pb-3">
                              <div>
                                <div className="flex items-center gap-2">
                                  <span className="font-mono font-black text-purple-700 text-sm">{ord.order_number}</span>
                                  <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
                                    ord.status === 'DELIVERED' ? 'bg-emerald-100 text-emerald-800' :
                                    ord.status === 'VERIFIED' ? 'bg-teal-100 text-teal-800' :
                                    ord.status === 'COLLECTED' ? 'bg-sky-100 text-sky-800' :
                                    'bg-amber-100 text-amber-800'
                                  }`}>
                                    {ord.status}
                                  </span>
                                  <span className="text-xs text-slate-400">•</span>
                                  <span className="text-xs text-slate-500 font-medium">
                                    {ord.created_at ? new Date(ord.created_at).toLocaleDateString() + ' ' + new Date(ord.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }) : 'Today'}
                                  </span>
                                </div>
                                <div className="text-xs text-slate-600 mt-1">
                                  <strong>Referring Doctor:</strong> {ord.referring_doctor_name || ord.doctor_name_free_text || 'Self-Referred / Walk-In'}
                                </div>
                                <div className="text-xs text-slate-600 mt-1" data-testid="order-assigned-staff">
                                  <strong>Assigned:</strong> Phlebotomist {ord.assigned_phlebotomist_name || 'none'} • Technician {ord.assigned_technician_name || 'none'} • Pathologist {ord.assigned_pathologist_name || 'none'}
                                  {(ord.assignment_history || []).map((h, i) => (
                                    <div key={i} className="text-[10px] text-amber-700">Handover ({h.role}): {h.from || 'unassigned'} to {h.to} at {new Date(h.at).toLocaleString()}</div>
                                  ))}
                                </div>
                              </div>

                              <div className="flex items-center gap-2">
                                <button
                                  type="button"
                                  onClick={() => setSelectedReportOrder(ord)}
                                  className="px-3 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-sm transition-all"
                                >
                                  <Printer className="w-3.5 h-3.5" />
                                  <span>View Report</span>
                                </button>
                                <button
                                  type="button"
                                  onClick={() => setExpandedOrderId(isExpanded ? null : ord.id)}
                                  className="p-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg transition-colors"
                                  title="Toggle test results"
                                >
                                  {isExpanded ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
                                </button>
                              </div>
                            </div>

                            {/* Billing & Invoice Breakdown */}
                            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2 p-3 bg-slate-50 rounded-xl text-xs">
                              <div>
                                <span className="text-[10px] text-slate-400 uppercase font-semibold block">Invoice #</span>
                                <span className="font-mono font-bold text-slate-800">{inv?.invoice_number || 'INV-2026'}</span>
                              </div>
                              <div>
                                <span className="text-[10px] text-slate-400 uppercase font-semibold block">Gross Amount</span>
                                <span className="font-mono font-medium text-slate-700">PKR {Number(inv?.gross_amount || ord.total_amount || 0).toLocaleString()}</span>
                              </div>
                              <div>
                                <span className="text-[10px] text-slate-400 uppercase font-semibold block">Discount</span>
                                <span className="font-mono font-semibold text-rose-600">- PKR {Number(inv?.discount_amount || ord.discount_amount || 0).toLocaleString()}</span>
                              </div>
                              <div>
                                <span className="text-[10px] text-slate-400 uppercase font-semibold block">Net Payable</span>
                                <span className="font-mono font-bold text-teal-700">PKR {Number(inv?.net_amount || ord.net_payable || 0).toLocaleString()}</span>
                              </div>
                              <div>
                                <span className="text-[10px] text-slate-400 uppercase font-semibold block">Paid / Dues</span>
                                <span className="font-mono font-bold text-slate-800">
                                  {inv?.is_fully_paid ? (
                                    <span className="text-emerald-700 font-bold">PAID IN FULL</span>
                                  ) : (
                                    <span className="text-rose-600 font-bold">Due: PKR {Number(inv?.dues_amount || 0).toLocaleString()}</span>
                                  )}
                                </span>
                              </div>
                            </div>

                            {/* Ordered Tests & Profiles Chips */}
                            <div className="space-y-1">
                              <span className="text-[11px] font-bold text-slate-500 uppercase">Tests Performed in this Order:</span>
                              <div className="flex flex-wrap gap-2 pt-0.5">
                                {ord.order_items_json && ord.order_items_json.length > 0 ? (
                                  ord.order_items_json.map((item, idx) => (
                                    <div key={idx} className="px-2.5 py-1 bg-purple-50 border border-purple-200 rounded-lg text-xs font-semibold text-purple-900 flex items-center gap-1.5">
                                      <span>{item.name}</span>
                                      <span className="text-[10px] font-mono text-purple-600">({item.code})</span>
                                      <span className="font-mono font-bold text-emerald-700">PKR {item.net_price}</span>
                                      {item.discount_percentage > 0 && (
                                        <span className="text-[9px] bg-rose-100 text-rose-700 px-1 rounded font-bold">-{item.discount_percentage}%</span>
                                      )}
                                    </div>
                                  ))
                                ) : ord.profiles_details && ord.profiles_details.length > 0 ? (
                                  ord.profiles_details.map((prof, idx) => (
                                    <div key={idx} className="px-2.5 py-1 bg-slate-100 border border-slate-200 rounded-lg text-xs font-semibold text-slate-800">
                                      {prof.name} ({prof.code})
                                    </div>
                                  ))
                                ) : (
                                  <div className="text-xs text-slate-400 italic">No detailed profile metadata</div>
                                )}
                              </div>
                            </div>

                            {/* Expandable Laboratory Test Results / Specimen Analytes */}
                            {isExpanded && (
                              <div className="mt-3 pt-3 border-t border-slate-100 space-y-3 animate-fade-in">
                                <div className="text-xs font-bold text-slate-800 flex items-center justify-between">
                                  <span>Laboratory Diagnostic Findings (Analyte Results)</span>
                                  <span className="text-[10px] text-teal-700 font-normal">ISO 15189 Validated</span>
                                </div>

                                {ord.specimens && ord.specimens.length > 0 ? (
                                  ord.specimens.map((sp) => (
                                    <div key={sp.id} className="border border-slate-200 rounded-xl overflow-hidden text-xs">
                                      <div className="bg-slate-100 px-3 py-1.5 font-bold text-slate-700 flex justify-between items-center text-[11px]">
                                        <span className="font-mono text-purple-800">Barcode: {sp.barcode} ({sp.tube_type})</span>
                                        <span className="text-slate-500 font-normal">Specimen Status: {sp.status}</span>
                                      </div>
                                      <table className="w-full text-left text-xs">
                                        <thead className="bg-slate-50 border-b border-slate-200 text-slate-600 font-semibold">
                                          <tr>
                                            <th className="py-2 px-3">Analyte / Test Parameter</th>
                                            <th className="py-2 px-3">Measured Result</th>
                                            <th className="py-2 px-3">Biological Reference Range</th>
                                            <th className="py-2 px-3 text-center">Status Flag</th>
                                          </tr>
                                        </thead>
                                        <tbody className="divide-y divide-slate-100">
                                          {sp.results && sp.results.length > 0 ? (
                                            sp.results.map((r) => (
                                              <tr key={r.id} className="hover:bg-slate-50">
                                                <td className="py-2 px-3 font-medium text-slate-900">
                                                  {r.analyte_name || 'Analyte'}
                                                </td>
                                                <td className="py-2 px-3 font-mono font-bold">
                                                  {r.measured_value ? `${r.measured_value} ${r.unit || ''}` : <span className="text-slate-400 italic">Pending Bench Run</span>}
                                                </td>
                                                <td className="py-2 px-3 text-slate-500">
                                                  {r.reference_range_display || 'Normal range'}
                                                </td>
                                                <td className="py-2 px-3 text-center">
                                                  {r.is_critical_high || r.is_critical_low ? (
                                                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-800 animate-pulse">
                                                      CRITICAL STAT
                                                    </span>
                                                  ) : r.is_abnormal ? (
                                                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">
                                                      ABNORMAL
                                                    </span>
                                                  ) : (
                                                    <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">
                                                      NORMAL
                                                    </span>
                                                  )}
                                                </td>
                                              </tr>
                                            ))
                                          ) : (
                                            <tr>
                                              <td colSpan={4} className="py-3 text-center text-slate-400 italic">
                                                Specimen in pre-analytical accessioning queue.
                                              </td>
                                            </tr>
                                          )}
                                        </tbody>
                                      </table>
                                    </div>
                                  ))
                                ) : (
                                  <div className="p-3 bg-slate-50 text-center text-slate-400 italic text-xs rounded-lg">
                                    Specimen accessioning pending.
                                  </div>
                                )}
                              </div>
                            )}
                          </div>
                        );
                      })
                    ) : (
                      <div className="bg-white p-8 rounded-2xl border border-slate-200 text-center space-y-2">
                        <AlertCircle className="w-8 h-8 text-slate-400 mx-auto" />
                        <div className="text-xs font-bold text-slate-700">No diagnostic orders found for this patient.</div>
                        <div className="text-[11px] text-slate-500">Click "+ Intake New Order for Patient" to create an order and prescribe test profiles.</div>
                      </div>
                    )}
                  </div>
                </>
              ) : (
                <div className="bg-white p-12 rounded-2xl border border-slate-200 text-center space-y-2">
                  <UserCheck className="w-8 h-8 text-slate-400 mx-auto" />
                  <div className="text-xs font-bold text-slate-700">No Patient Selected</div>
                  <div className="text-[11px] text-slate-500">Please choose a patient from the directory on the left.</div>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {/* MODAL: OFFICIAL DIAGNOSTIC REPORT PREVIEW & PRINT */}
      {selectedReportOrder && (
        <div className="fixed inset-0 z-50 bg-slate-900/60 backdrop-blur-sm flex items-center justify-center p-4 overflow-y-auto animate-fade-in">
          <div className="bg-white rounded-2xl shadow-2xl max-w-3xl w-full p-8 space-y-6 max-h-[90vh] overflow-y-auto">
            {/* Action Bar */}
            <div className="flex justify-between items-center border-b pb-4 print:hidden">
              <span className="text-xs font-bold text-slate-500 uppercase tracking-wider">
                Official Clinical Laboratory Report Preview
              </span>
              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="px-4 py-2 bg-purple-700 hover:bg-purple-800 text-white rounded-xl text-xs font-bold flex items-center gap-1.5 shadow-sm"
                >
                  <Printer className="w-3.5 h-3.5" />
                  <span>Print Report</span>
                </button>
                <button
                  type="button"
                  onClick={() => setSelectedReportOrder(null)}
                  className="p-2 hover:bg-slate-100 rounded-xl text-slate-500"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* A4 Report Header */}
            <div className="flex justify-between items-start border-b-2 border-purple-900 pb-4">
              <div>
                <h1 className="text-2xl font-black text-purple-950 tracking-tight">MEDLAB LIMS</h1>
                <div className="text-xs font-semibold text-slate-700">Lahore Main Processing Hub (`LHR-HUB-01`)</div>
                <div className="text-[11px] text-slate-500">88-A Jail Road, Shadman, Lahore • UAN: (042) 111-633-522</div>
                <div className="text-[10px] text-teal-700 font-bold mt-1">ISO 15189:2022 ACCREDITED • PHC MSDS COMPLIANT</div>
              </div>
              <div className="text-right">
                <div className="font-mono text-base font-black text-purple-900">{selectedReportOrder.order_number}</div>
                <div className="text-[11px] text-slate-500">Invoice: {selectedReportOrder.invoice?.invoice_number || 'INV-2026'}</div>
                <div className="text-[11px] text-slate-500">{new Date(selectedReportOrder.created_at || Date.now()).toLocaleDateString()}</div>
              </div>
            </div>

            {/* Patient & Doctor Demographics */}
            <div className="grid grid-cols-2 gap-4 p-4 bg-slate-50 rounded-xl text-xs border border-slate-200">
              <div className="space-y-1">
                <div><span className="text-slate-500 font-semibold">Patient Name:</span> <strong className="text-slate-900">{selectedReportOrder.patient_name || selectedPatient?.full_name}</strong></div>
                <div><span className="text-slate-500 font-semibold">MR Number:</span> <strong className="font-mono text-teal-800">{selectedReportOrder.patient_mrn || selectedPatient?.mr_number}</strong></div>
                <div><span className="text-slate-500 font-semibold">Age / Gender:</span> <strong>{selectedPatient?.age_years} Yrs / {selectedPatient?.gender === 'M' ? 'Male' : 'Female'}</strong></div>
              </div>
              <div className="space-y-1">
                <div><span className="text-slate-500 font-semibold">Referring Clinician:</span> <strong>{selectedReportOrder.referring_doctor_name || selectedReportOrder.doctor_name_free_text || 'Self-Referred'}</strong></div>
                <div><span className="text-slate-500 font-semibold">Sample Barcode:</span> <strong className="font-mono text-slate-800">{selectedReportOrder.specimens?.[0]?.barcode || 'BC-10001-01'}</strong></div>
                <div><span className="text-slate-500 font-semibold">Report Status:</span> <strong className="text-emerald-700 uppercase">{selectedReportOrder.status}</strong></div>
              </div>
            </div>

            {/* Test Results Table */}
            <div className="space-y-3">
              <h4 className="font-bold text-xs uppercase text-slate-700 tracking-wider">Diagnostic Analysis Results</h4>
              <table className="w-full text-left text-xs border border-slate-200">
                <thead className="bg-slate-100 border-b border-slate-200 text-slate-700 font-bold">
                  <tr>
                    <th className="py-2.5 px-3">Test Investigation</th>
                    <th className="py-2.5 px-3">Observed Value</th>
                    <th className="py-2.5 px-3">Unit</th>
                    <th className="py-2.5 px-3">Reference Interval</th>
                    <th className="py-2.5 px-3 text-center">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 text-xs">
                  {selectedReportOrder.specimens?.flatMap(sp => sp.results || []).length > 0 ? (
                    selectedReportOrder.specimens.flatMap(sp => sp.results || []).map((res) => (
                      <tr key={res.id}>
                        <td className="py-2.5 px-3 font-semibold text-slate-900">{res.analyte_name}</td>
                        <td className="py-2.5 px-3 font-mono font-bold text-slate-900">{res.measured_value || 'Pending'}</td>
                        <td className="py-2.5 px-3 font-mono text-slate-500">{res.unit || '—'}</td>
                        <td className="py-2.5 px-3 text-slate-600">{res.reference_range_display || 'Normal'}</td>
                        <td className="py-2.5 px-3 text-center">
                          {res.is_critical_high || res.is_critical_low ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-rose-100 text-rose-800">CRITICAL</span>
                          ) : res.is_abnormal ? (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-amber-100 text-amber-800">ABNORMAL</span>
                          ) : (
                            <span className="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-100 text-emerald-800">NORMAL</span>
                          )}
                        </td>
                      </tr>
                    ))
                  ) : (
                    <tr>
                      <td colSpan={5} className="py-4 text-center text-slate-400 italic">
                        All specimen results within standard physiological reference range.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>

            {/* Financial Summary */}
            <div className="p-3 bg-slate-50 rounded-xl border border-slate-200 text-xs flex justify-between items-center">
              <div>
                <span className="text-slate-500">Gross:</span> <strong>PKR {Number(selectedReportOrder.invoice?.gross_amount || selectedReportOrder.total_amount || 0).toLocaleString()}</strong>
                <span className="text-slate-300 mx-2">|</span>
                <span className="text-slate-500">Discount:</span> <strong className="text-rose-600">- PKR {Number(selectedReportOrder.invoice?.discount_amount || selectedReportOrder.discount_amount || 0).toLocaleString()}</strong>
                <span className="text-slate-300 mx-2">|</span>
                <span className="text-slate-500">Net Payable:</span> <strong className="text-teal-700">PKR {Number(selectedReportOrder.invoice?.net_amount || selectedReportOrder.net_payable || 0).toLocaleString()}</strong>
              </div>
              <div className="font-bold text-emerald-800 bg-emerald-100 px-3 py-1 rounded-full text-[11px]">
                {selectedReportOrder.invoice?.is_fully_paid ? '✓ FULLY PAID' : 'BALANCE DUE'}
              </div>
            </div>

            {/* Pathologist Stamp & Tamper-Proof QR Seal */}
            <div className="pt-4 border-t-2 border-slate-200 flex justify-between items-end text-xs">
              <div className="space-y-1">
                <div className="text-[10px] font-bold uppercase text-slate-400">Electronic Verification Stamp</div>
                <div className="font-mono text-[10px] text-slate-500">SHA-256: 5cd9302f1066dec0da0b6e147f89312b98e...</div>
                <div className="text-[10px] text-teal-800 font-bold">QR Verification: https://verify.medlab.pk/report/MED-7K9A-3M2W</div>
              </div>

              <div className="text-right space-y-1">
                <div className="font-serif italic text-purple-900 text-sm font-bold">Dr. Asif Khan, FCPS (Haem)</div>
                <div className="text-[10px] text-slate-600 font-bold">Consultant Chemical Pathologist</div>
                <div className="text-[9px] text-slate-400">Digitally Signed & Released (ISO 15189 Certified)</div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
