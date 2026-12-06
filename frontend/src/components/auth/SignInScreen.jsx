import React, { useState } from 'react';
import { 
  Lock, User, KeyRound, ShieldCheck, AlertCircle, ArrowRight, 
  Building2, CheckCircle2, Stethoscope, Activity, Users, DollarSign, MapPin
} from 'lucide-react';
import { loginUser, verifyMfa, requestPasswordReset } from '../../services/api';
import PatientRegisterForm from './PatientRegisterForm';

const QUICK_ROLES = [
  { username: 'admin', label: 'Super Admin', role: 'SUPER_ADMIN', icon: Building2, color: 'text-amber-500' },
  { username: 'labadmin', label: 'Lab Admin', role: 'LAB_ADMIN', icon: Activity, color: 'text-sky-500' },
  { username: 'pathologist', label: 'Pathologist', role: 'PATHOLOGIST', icon: ShieldCheck, color: 'text-rose-500' },
  { username: 'technician', label: 'Technician', role: 'TECHNICIAN', icon: Activity, color: 'text-emerald-500' },
  { username: 'receptionist', label: 'Front Desk', role: 'RECEPTIONIST', icon: Users, color: 'text-purple-500' },
  { username: 'phlebotomist', label: 'Phlebotomist', role: 'PHLEBOTOMIST', icon: MapPin, color: 'text-orange-500' },
  { username: 'finance', label: 'Corp Finance', role: 'FINANCE', icon: DollarSign, color: 'text-teal-500' },
  { username: 'drasif', label: 'Referring Doctor', role: 'REFERRING_DOCTOR', icon: Stethoscope, color: 'text-blue-500' },
  { username: 'patient', label: 'Patient', role: 'PATIENT', icon: User, color: 'text-teal-300' },
];

// Demo helpers (prefilled credentials, quick role buttons). Build with VITE_DEMO_LOGIN=false for real use.
const DEMO = import.meta.env.VITE_DEMO_LOGIN !== 'false';

export default function SignInScreen({ onLoginSuccess }) {
  const [username, setUsername] = useState(DEMO ? 'admin' : '');
  const [password, setPassword] = useState(DEMO ? 'MedLab2026!' : '');
  const [challenge, setChallenge] = useState(null);
  const [mfaCode, setMfaCode] = useState('');
  const [showForgot, setShowForgot] = useState(false);
  const [forgotMsg, setForgotMsg] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [showRegister, setShowRegister] = useState(false);

  const handleSubmit = async (e) => {
    if (e) e.preventDefault();
    setError(null);
    setLoading(true);

    try {
      const result = challenge ? await verifyMfa(challenge, mfaCode) : await loginUser(username, password);
      if (result.success) {
        onLoginSuccess(result.user);
      } else if (result.mfaRequired) {
        setChallenge(result.challengeId);
      } else {
        setError(result.error || 'Authentication failed. Please verify credentials.');
      }
    } catch (err) {
      setError('Connection error to Django backend. Ensure docker container is running.');
    } finally {
      setLoading(false);
    }
  };

  const handleQuickSelect = (u) => {
    setUsername(u);
    setPassword('MedLab2026!');
    setError(null);
  };

  return (
    <div className="min-h-screen bg-slate-900 flex flex-col justify-center items-center p-6 antialiased font-sans">
      {/* Background Glow */}
      <div className="absolute inset-0 overflow-hidden pointer-events-none">
        <div className="absolute top-1/4 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[600px] h-[600px] bg-teal-500/10 rounded-full blur-3xl"></div>
      </div>

      <div className="relative w-full max-w-md">
        {/* Brand Header */}
        <div className="text-center mb-8">
          <div className="inline-flex items-center justify-center w-14 h-14 rounded-2xl bg-teal-500 text-white font-black text-2xl shadow-xl shadow-teal-500/30 mb-3 border border-teal-400/30">
            M
          </div>
          <h1 className="text-2xl font-bold text-white tracking-wide">MEDLAB LIMS ENTERPRISE</h1>
          <p className="text-xs text-teal-400 font-semibold tracking-wider mt-1">
            PHC & ISO 15189 CERTIFIED CLINICAL SYSTEM
          </p>
          <p className="text-xs text-slate-400 mt-1">
            Sign in to access your clinical & financial workstation
          </p>
        </div>

        {/* Main Card */}
        <div className="bg-slate-800/90 backdrop-blur-md border border-slate-700/80 rounded-2xl p-6 shadow-2xl space-y-6">
          {error && (
            <div className="p-3.5 rounded-xl bg-rose-500/10 border border-rose-500/30 text-rose-300 text-xs flex items-center gap-2.5">
              <AlertCircle className="w-4 h-4 flex-shrink-0 text-rose-400" />
              <span>{error}</span>
            </div>
          )}

          {challenge && (
            <form onSubmit={handleSubmit} className="space-y-3" aria-label="Verification code">
              <label className="block text-xs font-semibold text-slate-300">
                6-digit code from your authenticator app
                <input autoFocus inputMode="numeric" autoComplete="one-time-code" maxLength={6} value={mfaCode} onChange={(e) => setMfaCode(e.target.value.replace(/\D/g, ''))}
                  className="mt-1 w-full bg-slate-900/80 border border-slate-700 rounded-xl px-3 py-2.5 text-center tracking-widest text-sm text-slate-200 focus:outline-none focus:ring-2 focus:ring-teal-500" />
              </label>
              <button disabled={loading || mfaCode.length !== 6} className="w-full py-2.5 rounded-xl bg-teal-500 hover:bg-teal-600 disabled:opacity-50 text-white text-xs font-bold">Verify and sign in</button>
              <button type="button" onClick={() => { setChallenge(null); setMfaCode(''); setError(null); }} className="w-full text-xs text-slate-400 underline">Back</button>
            </form>
          )}
          <form onSubmit={handleSubmit} className={`space-y-4 ${challenge ? 'hidden' : ''}`}>
            <div>
              <label className="block text-xs font-semibold text-slate-300 mb-1.5">
                Username or Staff Email
              </label>
              <div className="relative">
                <User className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                <input
                  type="text"
                  required
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="e.g. admin, pathologist, drasif"
                  className="w-full bg-slate-900/80 border border-slate-700 rounded-xl pl-9 pr-3 py-2.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent transition-all"
                />
              </div>
            </div>

            <div>
              <div className="flex items-center justify-between mb-1.5">
                <label className="text-xs font-semibold text-slate-300">
                  Password
                </label>
                {DEMO && <span className="text-[11px] text-slate-400">Demo password: <code className="text-teal-400">MedLab2026!</code></span>}
              </div>
              <div className="relative">
                <KeyRound className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
                <input
                  type="password"
                  required
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••••••"
                  className="w-full bg-slate-900/80 border border-slate-700 rounded-xl pl-9 pr-3 py-2.5 text-xs text-slate-200 placeholder-slate-500 focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent transition-all"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={loading}
              className="w-full mt-2 py-3 px-4 rounded-xl bg-teal-500 hover:bg-teal-600 disabled:opacity-50 text-white text-xs font-bold shadow-lg shadow-teal-500/20 flex items-center justify-center gap-2 transition-all"
            >
              {loading ? (
                <span>Authenticating with Backend...</span>
              ) : (
                <>
                  <span>Sign In to Workstation</span>
                  <ArrowRight className="w-4 h-4" />
                </>
              )}
            </button>
          </form>

          <div className="text-center space-y-2">
            <button type="button" onClick={() => setShowForgot(!showForgot)} className="text-xs text-slate-300 underline">Forgot your password?</button>
            {showForgot && (
              <form onSubmit={async (e) => { e.preventDefault(); const r = await requestPasswordReset(username); setForgotMsg(r.success ? r.data.message : r.error); }} className="space-y-2">
                <p className="text-[11px] text-slate-400">Enter your username or email above. A reset link is emailed if the account exists.</p>
                <button disabled={!username} className="px-3 py-1.5 rounded-lg bg-slate-700 text-white text-xs font-semibold disabled:opacity-50">Email me a reset link</button>
                {forgotMsg && <div role="status" className="text-[11px] text-teal-300">{forgotMsg}</div>}
              </form>)}
          </div>
          <div className="pt-2 text-center">
            <button type="button" onClick={() => setShowRegister(!showRegister)} className="text-xs text-teal-300 underline">New patient? Create an account</button>
            {showRegister && <PatientRegisterForm onDone={(u) => { setUsername(u); setPassword(''); setShowRegister(false); setError(null); }} />}
          </div>
          {/* Quick Demo Role Selector */}
          <div className={DEMO ? 'pt-4 border-t border-slate-700/60' : 'hidden'}>
            <div className="text-[10px] uppercase font-bold text-slate-400 tracking-wider mb-2.5 text-center">
              Quick Role Sign-In (Click to select)
            </div>
            <div className="grid grid-cols-2 gap-2">
              {QUICK_ROLES.map((roleItem) => {
                const Icon = roleItem.icon;
                const isSelected = username === roleItem.username;
                return (
                  <button
                    key={roleItem.username}
                    type="button"
                    onClick={() => handleQuickSelect(roleItem.username)}
                    className={`flex items-center gap-2 p-2 rounded-lg text-left text-xs transition-all border ${
                      isSelected 
                        ? 'bg-teal-500/20 border-teal-500 text-teal-200 font-semibold shadow-sm' 
                        : 'bg-slate-900/50 border-slate-700/60 text-slate-300 hover:bg-slate-700/50'
                    }`}
                  >
                    <Icon className={`w-3.5 h-3.5 ${roleItem.color}`} />
                    <div className="truncate">
                      <div className="truncate leading-tight">{roleItem.label}</div>
                      <div className="text-[9px] text-slate-400 truncate">{roleItem.username}</div>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Footer info */}
        <div className="text-center mt-6 text-[11px] text-slate-500 space-y-1">
          <div>Lahore Main Hub (`LHR-HUB-01`) • Live PostgreSQL Authentication</div>
          <div className="text-slate-600">All 60 screen specs documented in `lab_screen_specifications.md`</div>
        </div>
      </div>
    </div>
  );
}

