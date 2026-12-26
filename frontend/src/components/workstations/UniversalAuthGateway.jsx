import React, { useState, useEffect } from 'react';
import { KeyRound, ShieldCheck, SlidersHorizontal, LogOut, CheckCircle2, AlertTriangle } from 'lucide-react';
import {
  changeMyPassword, getMyPreferences, saveMyPreferences, mfaSetup, mfaEnable, mfaDisable, signOutEverywhere,
  getMyProfile, updateMyProfile, setStoredAuthUser, logoutUser
} from '../../services/api';
import { getTheme, setTheme } from '../../theme';

const inputCls = 'w-full px-2 py-1.5 border border-slate-300 rounded text-xs focus:ring-2 focus:ring-indigo-500';
const btnCls = 'px-3 py-1.5 bg-indigo-600 hover:bg-indigo-700 disabled:opacity-50 text-white rounded-lg text-xs font-semibold';
const ghostCls = 'px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg text-xs font-semibold';
const Field = ({ label, children }) => (<label className="block text-xs font-semibold text-slate-600 space-y-1"><span>{label}</span>{children}</label>);

export default function UniversalAuthGateway() {
  const [notice, setNotice] = useState(null);
  const say = (ok, text) => { setNotice({ ok, text }); setTimeout(() => setNotice(null), 8000); };
  const [me, setMe] = useState(null);
  const [profile, setProfile] = useState({});
  const [pw, setPw] = useState({ current: '', next: '', again: '' });
  const [prefs, setPrefs] = useState({ worklist_refresh_seconds: 5, high_contrast: false, audio_alerts: true, language: 'en', font_size: 'normal', theme: getTheme() });
  const [setup, setSetup] = useState(null);
  const [code, setCode] = useState('');
  const [off, setOff] = useState({ password: '', code: '' });

  const load = async () => {
    const p = await getMyProfile();
    if (p.success) { setMe(p.data); setProfile(p.data); }
    const r = await getMyPreferences();
    if (r.success) setPrefs((x) => ({ ...x, ...r.data, theme: getTheme() }));
  };
  useEffect(() => { load(); }, []);

  const endSession = async () => { setStoredAuthUser(null); window.location.reload(); };
  const changePw = async (e) => {
    e.preventDefault();
    if (pw.next !== pw.again) return say(false, 'The new passwords do not match.');
    const r = await changeMyPassword(pw.current, pw.next);
    if (r.success) { say(true, r.data.message); setTimeout(endSession, 1500); } else say(false, r.error);
  };
  const saveProfile = async (e) => {
    e.preventDefault();
    const r = await updateMyProfile({ first_name: profile.first_name, last_name: profile.last_name, email: profile.email, phone_number: profile.phone_number });
    r.success ? (setMe(r.data), say(true, 'Profile saved.')) : say(false, r.error);
  };
  const savePrefs = async () => { const r = await saveMyPreferences(prefs); r.success ? say(true, 'Preferences saved.') : say(false, r.error); };
  // applied and saved at once, so what you see is what is stored
  const chooseTheme = async (theme) => { setTheme(theme); setPrefs((x) => ({ ...x, theme })); const r = await saveMyPreferences({ theme }); if (!r.success) say(false, r.error); };
  const startMfa = async () => { const r = await mfaSetup(); r.success ? setSetup(r.data) : say(false, r.error); };
  const enableMfa = async () => { const r = await mfaEnable(setup.pending, code); if (r.success) { say(true, 'Two-factor sign-in is on.'); setSetup(null); setCode(''); load(); } else say(false, r.error); };
  const disableMfa = async () => { const r = await mfaDisable(off.password, off.code); if (r.success) { say(true, 'Two-factor sign-in is off.'); setOff({ password: '', code: '' }); load(); } else say(false, r.error); };
  const everywhere = async () => { const r = await signOutEverywhere(); if (r.success) endSession(); else say(false, r.error); };

  const mfaOn = me && me.mfa_enabled !== undefined ? me.mfa_enabled : false;

  return (
    <div className="space-y-4 max-w-4xl">
      {notice && (<div role="status" className={`p-3 border rounded-xl text-xs font-semibold flex items-center gap-2 ${notice.ok ? 'bg-emerald-50 border-emerald-300 text-emerald-900' : 'bg-rose-50 border-rose-300 text-rose-900'}`}>{notice.ok ? <CheckCircle2 className="w-4 h-4" /> : <AlertTriangle className="w-4 h-4" />}<span>{notice.text}</span></div>)}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <form onSubmit={saveProfile} className="bg-white p-5 rounded-xl border shadow-sm space-y-3">
          <h3 className="font-bold text-sm flex items-center gap-2"><SlidersHorizontal className="w-4 h-4" /> Profile</h3>
          <div className="text-xs text-slate-500">{me?.username} | {me?.role} | Branch {me?.branch || '-'}. Role and employee ID are managed by administrators.</div>
          <Field label="First name"><input className={inputCls} value={profile.first_name || ''} onChange={(e) => setProfile({ ...profile, first_name: e.target.value })} /></Field>
          <Field label="Last name"><input className={inputCls} value={profile.last_name || ''} onChange={(e) => setProfile({ ...profile, last_name: e.target.value })} /></Field>
          <Field label="Email"><input type="email" className={inputCls} value={profile.email || ''} onChange={(e) => setProfile({ ...profile, email: e.target.value })} /></Field>
          <Field label="Phone"><input className={inputCls} value={profile.phone_number || ''} onChange={(e) => setProfile({ ...profile, phone_number: e.target.value })} /></Field>
          <button className={btnCls}>Save profile</button>
        </form>

        <form onSubmit={changePw} className="bg-white p-5 rounded-xl border shadow-sm space-y-3">
          <h3 className="font-bold text-sm flex items-center gap-2"><KeyRound className="w-4 h-4" /> Change password</h3>
          <Field label="Current password"><input type="password" autoComplete="current-password" className={inputCls} value={pw.current} onChange={(e) => setPw({ ...pw, current: e.target.value })} /></Field>
          <Field label="New password"><input type="password" autoComplete="new-password" className={inputCls} value={pw.next} onChange={(e) => setPw({ ...pw, next: e.target.value })} /></Field>
          <Field label="Repeat new password"><input type="password" autoComplete="new-password" className={inputCls} value={pw.again} onChange={(e) => setPw({ ...pw, again: e.target.value })} /></Field>
          <p className="text-xs text-slate-500">You will be signed out and must sign in again.</p>
          <button className={btnCls} disabled={!pw.current || !pw.next}>Change password</button>
        </form>

        <div className="bg-white p-5 rounded-xl border shadow-sm space-y-3">
          <h3 className="font-bold text-sm flex items-center gap-2"><ShieldCheck className="w-4 h-4" /> Two-factor sign-in (authenticator app)</h3>
          {!mfaOn && !setup && <button className={btnCls} onClick={startMfa}>Set up</button>}
          {setup && (<div className="space-y-2 text-xs">
            <div>Add this key to your authenticator app (Google Authenticator, Microsoft Authenticator or similar):</div>
            <code className="block p-2 bg-slate-100 rounded break-all">{setup.secret}</code>
            <a className="underline text-indigo-700" href={setup.uri}>Open in authenticator app</a>
            <Field label="Enter the 6-digit code it shows"><input inputMode="numeric" maxLength={6} className={inputCls} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ''))} /></Field>
            <div className="flex gap-2"><button className={btnCls} disabled={code.length !== 6} onClick={enableMfa}>Turn on</button><button className={ghostCls} onClick={() => setSetup(null)}>Cancel</button></div></div>)}
          {mfaOn && (<div className="space-y-2 text-xs"><div className="font-semibold text-emerald-700">Two-factor sign-in is on.</div>
            <Field label="Password to turn it off"><input type="password" className={inputCls} value={off.password} onChange={(e) => setOff({ ...off, password: e.target.value })} /></Field>
            <Field label="Current 6-digit code"><input inputMode="numeric" maxLength={6} className={inputCls} value={off.code} onChange={(e) => setOff({ ...off, code: e.target.value.replace(/\D/g, '') })} /></Field>
            <button className={ghostCls} disabled={!off.password || off.code.length !== 6} onClick={disableMfa}>Turn off</button></div>)}
        </div>

        <div className="bg-white p-5 rounded-xl border shadow-sm space-y-3">
          <h3 className="font-bold text-sm">Display and alerts</h3>
          <Field label="Worklist refresh"><select className={inputCls} value={prefs.worklist_refresh_seconds} onChange={(e) => setPrefs({ ...prefs, worklist_refresh_seconds: Number(e.target.value) })}><option value={5}>Every 5 seconds</option><option value={30}>Every 30 seconds</option><option value={0}>Manual</option></select></Field>
          <Field label="Language"><select className={inputCls} value={prefs.language} onChange={(e) => setPrefs({ ...prefs, language: e.target.value })}><option value="en">English</option><option value="ur">Urdu</option></select></Field>
          <Field label="Theme"><select className={inputCls} value={prefs.theme} onChange={(e) => chooseTheme(e.target.value)}><option value="light">Light</option><option value="dark">Dark (night)</option><option value="system">Same as this device</option></select></Field>
          <Field label="Text size"><select className={inputCls} value={prefs.font_size} onChange={(e) => setPrefs({ ...prefs, font_size: e.target.value })}><option value="normal">Normal</option><option value="large">Large</option></select></Field>
          <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={!!prefs.high_contrast} onChange={(e) => setPrefs({ ...prefs, high_contrast: e.target.checked })} /> High contrast critical colours</label>
          <label className="flex items-center gap-2 text-xs"><input type="checkbox" checked={!!prefs.audio_alerts} onChange={(e) => setPrefs({ ...prefs, audio_alerts: e.target.checked })} /> Sound for incoming STAT samples</label>
          <button className={btnCls} onClick={savePrefs}>Save preferences</button>
        </div>
      </div>
      <div className="bg-white p-5 rounded-xl border shadow-sm flex items-center justify-between">
        <div><h3 className="font-bold text-sm">Sign out of every device</h3><p className="text-xs text-slate-500">Ends all your sessions, including this one.</p></div>
        <button className={ghostCls} onClick={everywhere}><LogOut className="inline w-3.5 h-3.5 mr-1" />Sign out everywhere</button>
      </div>
    </div>
  );
}
