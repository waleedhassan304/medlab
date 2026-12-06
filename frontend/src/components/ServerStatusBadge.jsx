import React, { useState, useEffect } from 'react';
import apiClient from '../services/api';

// Real connection check: calls the health endpoint every 15 seconds and shows the round trip time.
export default function ServerStatusBadge() {
  const [state, setState] = useState({ ok: null, ms: null });

  useEffect(() => {
    let alive = true;
    const ping = async () => {
      const t0 = performance.now();
      try {
        await apiClient.get('/v1/health/ping', { timeout: 5000 });
        if (alive) setState({ ok: true, ms: Math.round(performance.now() - t0) });
      } catch (e) {
        if (alive) setState({ ok: false, ms: null });
      }
    };
    ping();
    const id = setInterval(ping, 15000);
    return () => { alive = false; clearInterval(id); };
  }, []);

  const tone = state.ok === null ? 'bg-slate-50 text-slate-600 border-slate-200' : state.ok ? 'bg-emerald-50 text-emerald-800 border-emerald-200' : 'bg-amber-50 text-amber-800 border-amber-300';
  return (
    <span role="status" className={`inline-flex items-center px-2 py-0.5 rounded text-[11px] font-semibold border ${tone}`}>
      {state.ok === null ? 'Checking server...' : state.ok ? `Server online (${state.ms} ms)` : 'Server unreachable'}
    </span>
  );
}
