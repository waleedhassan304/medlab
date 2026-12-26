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
import AccountMenu, { MENU_ONLY, MENU_TITLES } from './components/AccountMenu';
import { SideNavProvider, SideNavList } from './components/SideNav';
import { getStoredAuthUser, logoutUser, getBranches } from './services/api';
import { setTheme } from './theme';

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
    if (user.preferences?.theme) setTheme(user.preferences.theme);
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
    <SideNavProvider>
    <div className="app-shell flex h-screen font-sans text-slate-800 antialiased overflow-hidden">
      {/* Sidebar Navigation */}
      <aside className="app-sidebar w-64 text-slate-200 flex flex-col justify-between shadow-xl flex-shrink-0">
        <div>
          {/* Brand */}
          <div className="p-4 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="brand-mark w-9 h-9 rounded-lg flex items-center justify-center text-white font-bold text-lg shadow-md shadow-teal-500/20">
                M
              </div>
              <div>
                <div className="font-bold text-white tracking-wide text-sm">MEDLAB LIMS</div>
                <div className="text-[10px] text-teal-400 font-medium">PHC & ISO 15189 CERTIFIED</div>
              </div>
            </div>
          </div>

          <div className="p-3 border-b border-slate-800">
            <div className="px-3 pb-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider">{currentUser.role_display || currentUser.role}</div>
            <div className="px-3 text-sm font-semibold text-white truncate">{MENU_TITLES[activeRole] || allowedWorkstations.find((w) => w.id === activeRole)?.label}</div>
            {MENU_ONLY.includes(activeRole) && allowedWorkstations.find((w) => !MENU_ONLY.includes(w.id)) && (
              <button onClick={() => setActiveRole(allowedWorkstations.find((w) => !MENU_ONLY.includes(w.id)).id)} className="mt-2 mx-3 text-[11px] text-teal-400 hover:text-teal-300 font-semibold">
                Back to {allowedWorkstations.find((w) => !MENU_ONLY.includes(w.id)).label}
              </button>
            )}
          </div>
          {/* Sections of the open workstation; each workstation registers its own */}
          <nav aria-label="Sections" className="p-3 text-xs font-medium overflow-y-auto max-h-[calc(100vh-150px)]">
            <SideNavList />
          </nav>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top Header */}
        <header className="app-header h-14 px-6 flex items-center justify-between shadow-sm z-10 flex-shrink-0">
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
            <AccountMenu user={currentUser} workstations={allowedWorkstations} activeRole={activeRole} onSelect={setActiveRole} onSignOut={handleLogout} />
          </div>
        </header>

        {/* Dynamic Workspace Container */}
        <section className="app-content flex-1 overflow-auto p-6">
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
    </SideNavProvider>
  );
}
