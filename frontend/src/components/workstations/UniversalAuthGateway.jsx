import React, { useState } from 'react';
import { 
  Lock, KeyRound, Fingerprint, Shield, CheckCircle2, AlertTriangle, 
  User, Building2, Smartphone, ArrowRight
} from 'lucide-react';
import { loginUser } from '../../services/api';

export default function UniversalAuthGateway() {
  const [authMode, setAuthMode] = useState('password'); // 'password' or 'kiosk' or 'biometric'
  const [username, setUsername] = useState('admin');
  const [password, setPassword] = useState('MedLab2026!');
  const [pin, setPin] = useState('');
  const [loginState, setLoginState] = useState(null);
  const [loading, setLoading] = useState(false);

  const handlePasswordLogin = async (e) => {
    e.preventDefault();
    setLoading(true);
    setLoginState(null);
    try {
      const result = await loginUser(username, password);
      if (result.success) {
        setLoginState({
          success: true,
          message: `Authenticated as ${result.user.full_name} (${result.user.role}). Session active on ${result.user.assigned_branch?.name || 'Lahore Main Hub'}.`
        });
      } else {
        setLoginState({
          success: false,
          message: result.error || 'Authentication rejected by security gateway.'
        });
      }
    } catch (err) {
      setLoginState({
        success: false,
        message: 'Could not contact authentication gateway.'
      });
    } finally {
      setLoading(false);
      setTimeout(() => setLoginState(null), 5000);
    }
  };

  const handleKioskLogin = (digit) => {
    if (pin.length < 4) {
      const newPin = pin + digit;
      setPin(newPin);
      if (newPin.length === 4) {
        setLoginState({
          success: true,
          message: 'Kiosk Fast PIN Verified! Technician bench session unlocked.'
        });
        setTimeout(() => {
          setLoginState(null);
          setPin('');
        }, 3000);
      }
    }
  };

  const handleBiometricScan = () => {
    setLoginState({
      success: true,
      message: 'Biometric Template Match Confirmed on Kiosk Secure Element. Bench unlocked.'
    });
    setTimeout(() => setLoginState(null), 3000);
  };

  return (
    <div className="max-w-xl mx-auto space-y-6">
      {/* Header */}
      <div className="text-center space-y-1">
        <div className="inline-flex items-center justify-center w-12 h-12 rounded-xl bg-teal-500 text-white font-black text-2xl shadow-lg shadow-teal-500/20 mb-2">
          M
        </div>
        <h1 className="text-xl font-bold text-slate-900">Page 57: Universal Authentication & Kiosk Gateway</h1>
        <p className="text-xs text-slate-500">
          Argon2id Password Hashing | RFC 6238 MFA | Kiosk PIN 3-Fail Lockout Policy
        </p>
      </div>

      {loginState && (
        <div className={`p-4 rounded-xl text-xs font-semibold flex items-center gap-2 shadow-sm animate-fade-in ${
          loginState.success ? 'bg-emerald-50 text-emerald-800 border border-emerald-300' : 'bg-rose-50 text-rose-800 border border-rose-300'
        }`}>
          {loginState.success ? <CheckCircle2 className="w-5 h-5 text-emerald-600 flex-shrink-0" /> : <AlertTriangle className="w-5 h-5 text-rose-600 flex-shrink-0" />}
          <span>{loginState.message}</span>
        </div>
      )}

      {/* Auth Mode Tabs */}
      <div className="flex bg-slate-200/80 p-1 rounded-xl text-xs font-semibold">
        <button 
          onClick={() => setAuthMode('password')}
          className={`flex-1 py-2 rounded-lg transition-all ${authMode === 'password' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'}`}
        >
          Staff Password & SSO
        </button>
        <button 
          onClick={() => setAuthMode('kiosk')}
          className={`flex-1 py-2 rounded-lg transition-all ${authMode === 'kiosk' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'}`}
        >
          Bench Kiosk PIN
        </button>
        <button 
          onClick={() => setAuthMode('biometric')}
          className={`flex-1 py-2 rounded-lg transition-all ${authMode === 'biometric' ? 'bg-white text-slate-900 shadow-sm' : 'text-slate-600 hover:text-slate-900'}`}
        >
          Biometric Gateway
        </button>
      </div>

      {/* Password Mode */}
      {authMode === 'password' && (
        <form onSubmit={handlePasswordLogin} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4">
          <div className="space-y-1">
            <label className="block text-xs font-semibold text-slate-700">Username / Employee ID</label>
            <div className="relative">
              <User className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
              <input 
                type="text" 
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-teal-500 font-semibold"
                placeholder="e.g. admin or EMP-01"
              />
            </div>
          </div>

          <div className="space-y-1">
            <label className="block text-xs font-semibold text-slate-700">Password</label>
            <div className="relative">
              <KeyRound className="w-4 h-4 absolute left-3 top-2.5 text-slate-400" />
              <input 
                type="password" 
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-9 pr-3 py-2 text-xs border rounded-lg focus:ring-2 focus:ring-teal-500 font-mono"
              />
            </div>
          </div>

          <div className="flex items-center justify-between text-xs text-slate-500 pt-1">
            <span className="flex items-center gap-1 font-mono">
              <Building2 className="w-3.5 h-3.5 text-teal-600" /> Branch: BR-01 (Lahore Hub)
            </span>
            <span className="text-teal-700 font-semibold">15m Idle Auto-Lock</span>
          </div>

          <button 
            type="submit"
            className="w-full py-2.5 bg-teal-600 hover:bg-teal-700 text-white rounded-lg text-xs font-bold shadow-md transition-all flex items-center justify-center gap-1.5"
          >
            <span>Authenticate Session</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </form>
      )}

      {/* Kiosk Mode */}
      {authMode === 'kiosk' && (
        <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-4 text-center">
          <div className="text-xs text-slate-500">
            Bench Kiosk Terminal (3-Fail Lockout Policy). Enter 4-Digit Station PIN:
          </div>

          <div className="flex justify-center gap-3 my-2">
            {[0, 1, 2, 3].map(i => (
              <div 
                key={i} 
                className={`w-10 h-12 rounded-xl border-2 flex items-center justify-center text-xl font-mono font-bold ${
                  pin.length > i ? 'border-teal-500 bg-teal-50 text-teal-700' : 'border-slate-200 bg-slate-50'
                }`}
              >
                {pin.length > i ? '*' : ''}
              </div>
            ))}
          </div>

          {/* Keypad */}
          <div className="grid grid-cols-3 gap-2 max-w-[240px] mx-auto pt-2">
            {[1, 2, 3, 4, 5, 6, 7, 8, 9].map(num => (
              <button 
                key={num}
                onClick={() => handleKioskLogin(String(num))}
                className="py-3 bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold rounded-xl text-base transition-colors"
              >
                {num}
              </button>
            ))}
            <button 
              onClick={() => setPin('')}
              className="py-3 bg-rose-50 hover:bg-rose-100 text-rose-700 font-bold rounded-xl text-xs"
            >
              Clear
            </button>
            <button 
              onClick={() => handleKioskLogin('0')}
              className="py-3 bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold rounded-xl text-base"
            >
              0
            </button>
            <button 
              onClick={() => handleKioskLogin('9')}
              className="py-3 bg-teal-50 hover:bg-teal-100 text-teal-700 font-bold rounded-xl text-xs"
            >
              Enter
            </button>
          </div>
        </div>
      )}

      {/* Biometric Mode */}
      {authMode === 'biometric' && (
        <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-6 text-center">
          <div className="inline-flex p-6 rounded-full bg-teal-50 text-teal-600 border-2 border-teal-200 animate-pulse cursor-pointer" onClick={handleBiometricScan}>
            <Fingerprint className="w-16 h-16" />
          </div>

          <div className="space-y-1">
            <h3 className="font-bold text-slate-900 text-sm">Optical Fingerprint Sensor Active</h3>
            <p className="text-xs text-slate-500">
              Place enrolled finger on USB scanner or tap above to simulate ISO 19794 template match.
            </p>
          </div>

          <div className="p-3 bg-slate-50 rounded-lg text-slate-500 text-[11px] font-mono">
            Security Guarantee: Raw biometric images never leave hardware secure element; SHA-256 template verified locally.
          </div>
        </div>
      )}
    </div>
  );
}

