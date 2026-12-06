import React, { useEffect, useRef, useState } from 'react';
import { ChevronDown, LogOut, Lock, QrCode, WifiOff, Repeat } from 'lucide-react';

const EXTRA = { universal_auth: ['Account & Security', Lock], public_verify: ['Verify a report (QR)', QrCode], contingency: ['System status & offline buffer', WifiOff] };
export const MENU_ONLY = Object.keys(EXTRA);

export default function AccountMenu({ user, workstations, activeRole, onSelect, onSignOut }) {
  const [open, setOpen] = useState(false);
  const box = useRef(null);
  useEffect(() => {
    if (!open) return undefined;
    const away = (e) => { if (box.current && !box.current.contains(e.target)) setOpen(false); };
    const esc = (e) => { if (e.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', away);
    document.addEventListener('keydown', esc);
    return () => { document.removeEventListener('mousedown', away); document.removeEventListener('keydown', esc); };
  }, [open]);
  const operational = workstations.filter((w) => !MENU_ONLY.includes(w.id));
  const extras = workstations.filter((w) => MENU_ONLY.includes(w.id));
  const go = (id) => { setOpen(false); onSelect(id); };
  const row = 'w-full flex items-center gap-2.5 px-3 py-2 text-xs text-left hover:bg-slate-100 rounded-lg';
  const name = user.full_name || user.username;
  return (
    <div className="relative" ref={box}>
      <button aria-label="Account menu" aria-haspopup="menu" aria-expanded={open} onClick={() => setOpen(!open)}
        className="flex items-center gap-2 pl-2 pr-2 py-1 rounded-lg border border-slate-200 hover:bg-slate-50">
        <span className="w-8 h-8 rounded-full bg-teal-100 border border-teal-300 text-teal-800 font-bold text-xs flex items-center justify-center">{name.charAt(0).toUpperCase()}</span>
        <span className="text-left hidden md:block">
          <span className="block text-xs font-bold text-slate-800 leading-tight">{name}</span>
          <span className="block text-[10px] text-teal-700 font-semibold leading-tight">{user.role_display || user.role}</span>
        </span>
        <ChevronDown className="w-3.5 h-3.5 text-slate-500" />
      </button>
      {open && (
        <div role="menu" className="absolute right-0 mt-2 w-72 bg-white border border-slate-200 rounded-xl shadow-xl z-50 p-2">
          <div className="px-3 py-2 border-b border-slate-100 mb-1">
            <div className="text-sm font-bold text-slate-900 truncate">{name}</div>
            <div className="text-[11px] text-slate-500">{user.role_display || user.role}{user.employee_id ? ` • ${user.employee_id}` : ''}</div>
            <div className="text-[11px] text-slate-500">{user.assigned_branch?.name || 'All branches'}</div>
          </div>
          {operational.length > 1 && (
            <div className="pb-1 mb-1 border-b border-slate-100">
              <div className="px-3 py-1 text-[10px] font-bold text-slate-400 uppercase tracking-wider flex items-center gap-1"><Repeat className="w-3 h-3" /> Switch workstation</div>
              {operational.map((w) => { const Icon = w.icon; return (
                <button key={w.id} role="menuitem" className={`${row} ${activeRole === w.id ? 'bg-teal-50 text-teal-800 font-semibold' : 'text-slate-700'}`} onClick={() => go(w.id)}>
                  <Icon className="w-4 h-4" /> <span className="truncate">{w.label}</span>
                </button>); })}
            </div>
          )}
          {extras.map((w) => { const [label, Icon] = EXTRA[w.id]; return (
            <button key={w.id} role="menuitem" className={`${row} ${activeRole === w.id ? 'bg-teal-50 text-teal-800 font-semibold' : 'text-slate-700'}`} onClick={() => go(w.id)}>
              <Icon className="w-4 h-4" /> {label}
            </button>); })}
          <button role="menuitem" className={`${row} text-rose-700 hover:bg-rose-50 mt-1 border-t border-slate-100`} onClick={() => { setOpen(false); onSignOut(); }}>
            <LogOut className="w-4 h-4" /> Sign Out
          </button>
        </div>
      )}
    </div>
  );
}

export const MENU_TITLES = Object.fromEntries(Object.entries(EXTRA).map(([k, v]) => [k, v[0]]));
