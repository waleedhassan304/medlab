import React, { createContext, useContext, useEffect, useRef, useState } from 'react';

const Ctx = createContext(null);

export const SideNavProvider = ({ children }) => {
  const [sources, setSources] = useState({});
  return <Ctx.Provider value={{ sources, setSources }}>{children}</Ctx.Provider>;
};

/** Workstations call this to put their tabs in the left panel. Returns true when a panel hosts them, so the page can hide its own tab bar. */
export function useSideNav(key, items, active, select, parent) {
  const ctx = useContext(Ctx);
  const selectRef = useRef(select);
  selectRef.current = select;
  const sig = JSON.stringify(items.map((i) => [i.id, i.label]));
  useEffect(() => {
    if (!ctx) return;
    ctx.setSources((s) => ({ ...s, [key]: { items, active, parent, select: (id) => selectRef.current(id) } }));
  }, [sig, active]); // eslint-disable-line react-hooks/exhaustive-deps
  useEffect(() => () => { if (ctx) ctx.setSources((s) => { const n = { ...s }; delete n[key]; return n; }); }, []); // eslint-disable-line react-hooks/exhaustive-deps
  return !!ctx;
}

// Labels carry the spec page number (Page 8: Branch Ops). Staff do not need it in the menu.
const PAGE_PREFIX = /^Pages?\s+\d+(?:\s*(?:-|,|and)\s*\d+)*:\s*/;

const Item = ({ it, active, onSelect, depth }) => {
  const Icon = it.Icon;
  return (
    <button onClick={() => onSelect(it.id)} aria-current={active ? 'page' : undefined}
      className={`w-full flex items-center gap-2.5 py-2 rounded-lg transition-colors text-left text-xs ${depth ? 'pl-8 pr-3' : 'px-3'} ${active ? 'bg-teal-600 text-white font-semibold shadow-sm' : 'hover:bg-slate-800 text-slate-300'}`}>
      {Icon && <Icon className="w-4 h-4 flex-shrink-0" />}
      <span className="truncate">{it.label.replace(PAGE_PREFIX, '')}</span>
    </button>
  );
};

/** Renders the registered tabs. A source whose parent is an item of another source is shown nested under that item. */
export const SideNavList = () => {
  const ctx = useContext(Ctx);
  const sources = ctx ? Object.values(ctx.sources) : [];
  const roots = sources.filter((s) => !s.parent);
  const render = (src, depth) => src.items.map((it) => (
    <React.Fragment key={`${depth}-${it.id}`}>
      <Item it={it} active={src.active === it.id} onSelect={src.select} depth={depth} />
      {sources.filter((c) => c.parent === it.id && src.active === it.id).map((c) => render(c, depth + 1))}
    </React.Fragment>
  ));
  if (!roots.length) return <div className="px-3 py-2 text-[11px] text-slate-500">No sub-sections. Everything is on this page.</div>;
  return <div className="space-y-1">{roots.map((r) => render(r, 0))}</div>;
};
