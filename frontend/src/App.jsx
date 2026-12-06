import React, { useState, useEffect } from 'react';
import { 
  Activity, Users, DollarSign, Clock, AlertTriangle, ShieldCheck, 
  FileText, CheckCircle2, ChevronRight, BarChart3, Search, Printer,
  Stethoscope, User, QrCode, Building2, MapPin, Lock, WifiOff, LogOut,
  ShieldAlert
} from 'lucide-react';

import SuperAdminDashboard from './components/workstations/SuperAdminDashboard';
import LabAdminDashboard from './components/workstations/LabAdminDashboard';
import TechnicianWorkstation from './components/workstations/TechnicianWorkstation';
import FrontDeskWorkstation from './components/workstations/FrontDeskWorkstation';
import PathologistWorkstation from './components/workstations/PathologistWorkstation';
import DoctorPortal from './components/workstations/DoctorPortal';
import PatientPortal from './components/workstations/PatientPortal';
import PhlebotomistWorkstation from './components/workstations/PhlebotomistWorkstation';
import CorporateFinanceWorkstation from './components/workstations/CorporateFinanceWorkstation';
import PublicVerifyPortal from './components/workstations/PublicVerifyPortal';
import UniversalAuthGateway from './components/workstations/UniversalAuthGateway';
import SystemContingencyConsole from './components/workstations/SystemContingencyConsole';
import SignInScreen from './components/auth/SignInScreen';
import ResetPasswordScreen from './components/auth/ResetPasswordScreen';
import ServerStatusBadge from './components/ServerStatusBadge';
import { getStoredAuthUser, logoutUser, getBranches } from './services/api';

// Strict Role-Based Access Control (RBAC) Workstation Permission Matrix
const ROLE_WORKSTATION_MAP = {
  SUPER_ADMIN: [
    { id: 'super_admin', label: 'Super Administrator', icon: Building2, color: 'text-amber-400', section: 'Admin' },
    { id: 'lab_admin', label: 'Lab Administrator', icon: Clock, color: 'text-sky-400', section: 'Admin' },
    { id: 'technician', label: 'Laboratory Technician', icon: Activity, color: 'text-emerald-400', section: 'Clinical' },
    { id: 'front_desk', label: 'Front Desk & POS', icon: Users, color: 'text-purple-400', section: 'Clinical' },
    { id: 'pathologist', label: 'Consultant Pathologist', icon: ShieldCheck, color: 'text-rose-400', section: 'Clinical' },
    { id: 'finance', label: 'Corporate Finance', icon: DollarSign, color: 'text-teal-400', section: 'Finance' },
    { id: 'public_verify', label: 'Page 60: QR Verify Portal', icon: QrCode, color: 'text-amber-300', section: 'Portals' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'System' },
  ],
  LAB_ADMIN: [
    { id: 'lab_admin', label: 'Lab Administrator', icon: Clock, color: 'text-sky-400', section: 'Admin' },
    { id: 'technician', label: 'Laboratory Technician', icon: Activity, color: 'text-emerald-400', section: 'Clinical' },
    { id: 'front_desk', label: 'Front Desk & POS', icon: Users, color: 'text-purple-400', section: 'Clinical' },
    { id: 'pathologist', label: 'Consultant Pathologist', icon: ShieldCheck, color: 'text-rose-400', section: 'Clinical' },
    { id: 'public_verify', label: 'Page 60: QR Verify Portal', icon: QrCode, color: 'text-amber-300', section: 'Portals' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'System' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
  ],
  RECEPTIONIST: [
    { id: 'front_desk', label: 'Front Desk & POS', icon: Users, color: 'text-purple-400', section: 'Reception & POS' },
    { id: 'public_verify', label: 'QR Authenticity Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'System' },
  ],
  TECHNICIAN: [
    { id: 'technician', label: 'Laboratory Technician', icon: Activity, color: 'text-emerald-400', section: 'Bench Work' },
    { id: 'public_verify', label: 'QR Report Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'Contingency' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
  ],
  TECHNOLOGIST: [
    { id: 'technician', label: 'Medical Technologist Bench', icon: Activity, color: 'text-emerald-400', section: 'Bench Work' },
    { id: 'public_verify', label: 'QR Report Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'Contingency' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
  ],
  PATHOLOGIST: [
    { id: 'pathologist', label: 'Consultant Pathologist', icon: ShieldCheck, color: 'text-rose-400', section: 'Verification' },
    { id: 'public_verify', label: 'QR Report Seal Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'System' },
  ],
  PHLEBOTOMIST: [
    { id: 'phlebotomist', label: 'Phlebotomist Mobile', icon: MapPin, color: 'text-orange-400', section: 'Field Collection' },
    { id: 'public_verify', label: 'QR Tube Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'System' },
  ],
  FINANCE: [
    { id: 'finance', label: 'Corporate Finance & WHT', icon: DollarSign, color: 'text-teal-400', section: 'Ledgers' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
    { id: 'contingency', label: 'Page 59: Offline Buffer', icon: WifiOff, color: 'text-amber-400', section: 'System' },
  ],
  REFERRING_DOCTOR: [
    { id: 'doctor_portal', label: 'Referring Doctor Portal', icon: Stethoscope, color: 'text-blue-400', section: 'Clinical' },
    { id: 'public_verify', label: 'QR Report Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
  ],
  PATIENT: [
    { id: 'patient_portal', label: 'Patient Health Vault', icon: User, color: 'text-teal-300', section: 'Health Records' },
    { id: 'public_verify', label: 'QR Report Verify', icon: QrCode, color: 'text-amber-300', section: 'Verification' },
    { id: 'universal_auth', label: 'Pages 57-58: Account & Security', icon: Lock, color: 'text-indigo-400', section: 'System' },
  ]
};

const BranchSwitcher = () => {
  const [list, setList] = useState([]);
  useEffect(() => { getBranches().then((r) => setList(Array.isArray(r) ? r : (r && r.results) || [])); }, []);
  return (
    <select aria-label="Active branch" className="text-xs border border-slate-300 rounded px-2 py-1" value={localStorage.getItem('medlab_active_branch') || ''}
      onChange={(e) => { e.target.value ? localStorage.setItem('medlab_active_branch', e.target.value) : localStorage.removeItem('medlab_active_branch'); window.location.reload(); }}>
      <option value="">All branches</option>
      {list.map((b) => <option key={b.id} value={b.id}>{b.name}</option>)}
    </select>
  );
};
export default function App() {
  const [currentUser, setCurrentUser] = useState(getStoredAuthUser());
  const [activeRole, setActiveRole] = useState(() => {
    const stored = getStoredAuthUser();
    return stored?.default_workstation || 'front_desk';
  });

  // Calculate allowed tabs based on user's specific role
  const userRole = currentUser?.role || 'RECEPTIONIST';
  const allowedWorkstations = ROLE_WORKSTATION_MAP[userRole] || ROLE_WORKSTATION_MAP.RECEPTIONIST;

  // Enforce access control: If active workstation is not allowed for this role, auto-switch to first allowed workstation
  useEffect(() => {
    if (currentUser && allowedWorkstations.length > 0) {
      const isAllowed = allowedWorkstations.some(w => w.id === activeRole);
      if (!isAllowed) {
        setActiveRole(allowedWorkstations[0].id);
      }
    }
  }, [currentUser, activeRole, userRole]);

  const handleLoginSuccess = (user) => {
    setCurrentUser(user);
    const userAllowed = ROLE_WORKSTATION_MAP[user.role] || ROLE_WORKSTATION_MAP.RECEPTIONIST;
    if (user.default_workstation && userAllowed.some(w => w.id === user.default_workstation)) {
      setActiveRole(user.default_workstation);
    } else if (userAllowed.length > 0) {
      setActiveRole(userAllowed[0].id);
    }
  };

  const handleLogout = async () => {
    await logoutUser();
    setCurrentUser(null);
  };

  // If not authenticated, display the unified Sign In Screen
  const verifyMatch = window.location.pathname.match(/^\/v\/([A-Za-z0-9-]+)/);
  if (verifyMatch) {
    return <PublicVerifyPortal initialCode={verifyMatch[1]} standalone />;
  }
  if (window.location.pathname === '/reset') {
    return <ResetPasswordScreen />;
  }
  if (!currentUser) {
    return <SignInScreen onLoginSuccess={handleLoginSuccess} />;
  }

  return (
    <div className="flex h-screen bg-slate-50 font-sans text-slate-800 antialiased overflow-hidden">
      {/* Sidebar Navigation */}
      <aside className="w-64 bg-slate-900 text-slate-200 flex flex-col justify-between shadow-xl flex-shrink-0">
        <div>
          {/* Brand */}
          <div className="p-4 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-9 h-9 rounded-lg bg-teal-500 flex items-center justify-center text-white font-bold text-lg shadow-md shadow-teal-500/20">
                M
              </div>
              <div>
                <div className="font-bold text-white tracking-wide text-sm">MEDLAB LIMS</div>
                <div className="text-[10px] text-teal-400 font-medium">PHC & ISO 15189 CERTIFIED</div>
              </div>
            </div>
          </div>

          {/* Role Navigation Workstations — Filtered strictly by User Role */}
          <nav className="p-3 space-y-1 text-xs font-medium overflow-y-auto max-h-[calc(100vh-180px)]">
            <div className="px-3 py-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center justify-between">
              <span>{currentUser.role_display || currentUser.role} Access</span>
              <span className="text-[9px] bg-teal-950 text-teal-400 border border-teal-800 px-1.5 py-0.5 rounded font-mono">RBAC SECURED</span>
            </div>

            {allowedWorkstations.map((workstation) => {
              const Icon = workstation.icon;
              const isActive = activeRole === workstation.id;
              return (
                <button 
                  key={workstation.id}
                  onClick={() => setActiveRole(workstation.id)}
                  className={`w-full flex items-center gap-3 px-3 py-2.5 rounded-lg transition-colors text-left ${
                    isActive ? 'bg-teal-600 text-white shadow-sm font-semibold' : 'hover:bg-slate-800 text-slate-300'
                  }`}
                >
                  <Icon className={`w-4 h-4 ${isActive ? 'text-white' : workstation.color}`} />
                  <span className="truncate">{workstation.label}</span>
                </button>
              );
            })}
          </nav>
        </div>

        {/* User Session Profile & Sign Out Footer */}
        <div className="p-3 border-t border-slate-800 bg-slate-950/40 text-[11px] text-slate-400 flex-shrink-0">
          <div className="flex items-center justify-between mb-2">
            <div className="flex items-center gap-2 overflow-hidden">
              <div className="w-8 h-8 rounded-full bg-teal-600/30 border border-teal-500/50 flex items-center justify-center text-teal-300 font-bold text-xs flex-shrink-0">
                {currentUser.full_name ? currentUser.full_name.charAt(0).toUpperCase() : 'U'}
              </div>
              <div className="truncate">
                <div className="font-semibold text-slate-200 truncate">{currentUser.full_name || currentUser.username}</div>
                <div className="text-[10px] text-teal-400 font-medium truncate">
                  {currentUser.role_display || currentUser.role}
                </div>
              </div>
            </div>
            <button
              onClick={handleLogout}
              title="Sign Out"
              className="p-1.5 rounded-lg hover:bg-rose-950/40 hover:text-rose-400 text-slate-400 border border-transparent hover:border-rose-900/50 transition-colors flex-shrink-0"
            >
              <LogOut className="w-3.5 h-3.5" />
            </button>
          </div>

          <div className="pt-2 border-t border-slate-800/80 flex items-center justify-between text-[10px]">
            <div className="flex items-center gap-1.5">
              <span className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse"></span>
              <span className="text-slate-300 truncate max-w-[120px]">{currentUser.assigned_branch?.name || "Lahore Main Hub"}</span>
            </div>
            <button 
              onClick={handleLogout}
              className="text-[10px] text-rose-400 hover:text-rose-300 font-semibold"
            >
              Sign Out
            </button>
          </div>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top Header */}
        <header className="h-14 bg-white border-b border-slate-200 px-6 flex items-center justify-between shadow-sm z-10 flex-shrink-0">
          <div className="flex items-center gap-4">
            {currentUser && currentUser.role === 'SUPER_ADMIN' && <BranchSwitcher />}
            <h1 className="text-sm font-bold text-slate-900 uppercase tracking-wide">
              {activeRole === 'super_admin' && 'Enterprise Command Center (Pages 1-7 and 56)'}
              {activeRole === 'lab_admin' && 'Branch Operations (Pages 8-18)'}
              {activeRole === 'technician' && 'Laboratory Bench (Pages 19-27)'}
              {activeRole === 'front_desk' && 'Front Desk, POS and Collection (Pages 28-37)'}
              {activeRole === 'doctor_portal' && 'Referring Doctor Portal (Pages 38-43)'}
              {activeRole === 'patient_portal' && 'Patient Portal (Pages 44-48)'}
              {activeRole === 'pathologist' && 'Pathologist Verification (Pages 49-52)'}
              {activeRole === 'phlebotomist' && 'Home Collection (Pages 53-54)'}
              {activeRole === 'finance' && 'Corporate and Insurance Billing (Page 55)'}
              {activeRole === 'public_verify' && 'Tamper-Proof Cryptographic QR Verification (Page 60)'}
              {activeRole === 'universal_auth' && 'Account, Security & Preferences (Pages 57 and 58)'}
              {activeRole === 'contingency' && 'System Status, Offline Cache & Error Contingency Console (Page 59)'}
            </h1>
            <ServerStatusBadge />
          </div>

          <div className="flex items-center gap-3">
            {/* Current User Badge */}
            <div className="flex items-center gap-2 pl-2 border-l border-slate-200">
              <div className="w-8 h-8 rounded-full bg-teal-100 border border-teal-300 text-teal-800 font-bold text-xs flex items-center justify-center">
                {currentUser.full_name ? currentUser.full_name.charAt(0).toUpperCase() : 'U'}
              </div>
              <div className="text-left hidden md:block">
                <div className="text-xs font-bold text-slate-800 leading-tight">
                  {currentUser.full_name || currentUser.username}
                </div>
                <div className="text-[10px] text-teal-700 font-semibold leading-tight">
                  {currentUser.role_display || currentUser.role}
                  {currentUser.employee_id && ` • ${currentUser.employee_id}`}
                </div>
              </div>
            </div>

            {/* Header Sign Out Button */}
            <button 
              onClick={handleLogout}
              className="px-3 py-1.5 bg-slate-100 hover:bg-rose-50 text-slate-700 hover:text-rose-700 border border-slate-200 hover:border-rose-200 rounded-lg text-xs font-semibold flex items-center gap-1.5 transition-colors shadow-sm"
            >
              <LogOut className="w-3.5 h-3.5 text-rose-500" />
              <span>Sign Out</span>
            </button>
          </div>
        </header>

        {/* Dynamic Workspace Container */}
        <section className="flex-1 overflow-auto p-6 bg-slate-50">
          {activeRole === 'super_admin' && <SuperAdminDashboard />}
          {activeRole === 'lab_admin' && <LabAdminDashboard />}
          {activeRole === 'technician' && <TechnicianWorkstation />}
          {activeRole === 'front_desk' && <FrontDeskWorkstation />}
          {activeRole === 'pathologist' && <PathologistWorkstation />}
          {activeRole === 'phlebotomist' && <PhlebotomistWorkstation />}
          {activeRole === 'finance' && <CorporateFinanceWorkstation />}
          {activeRole === 'doctor_portal' && <DoctorPortal />}
          {activeRole === 'patient_portal' && <PatientPortal />}
          {activeRole === 'public_verify' && <PublicVerifyPortal />}
          {activeRole === 'universal_auth' && <UniversalAuthGateway />}
          {activeRole === 'contingency' && <SystemContingencyConsole />}
        </section>
      </main>
    </div>
  );
}
