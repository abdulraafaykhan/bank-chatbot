import { useState } from 'react';
import { NavLink, Route, Routes, useLocation } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { Activity, AlertOctagon, Bot, ChevronsLeft, ChevronsRight, FileScan, FileText, GitBranch, Layers, LayoutDashboard, LogOut, Menu as MenuIcon, MessageSquare, RefreshCw, Search, Server, ShieldCheck, Users, Wrench } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Button, IconButton } from '../components/Button.jsx';
import { EmptyState } from '../components/Feedback.jsx';
import { Input } from '../components/Form.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { ThemeToggle } from '../components/ThemeToggle.jsx';
import { TimeRangePicker } from '../components/TimeRangePicker.jsx';
import { obsGet } from './obsApi.js';
import { OverviewPage } from './OverviewPage.jsx';
import styles from './ObsApp.module.css';

// The 12 pages of docs/08 section 7 (labels in ui.json, same order). Only Overview is built so far; the others show a placeholder.
const PAGES = [['', LayoutDashboard], ['sessions', Users], ['traces', GitBranch], ['llm', Bot], ['tools', Wrench], ['rag', Search], ['ingestion', Layers], ['ocr', FileScan], ['funnels', Activity], ['errors', AlertOctagon], ['security', ShieldCheck], ['system', Server]];

function TokenGate({ onToken }) {
  const [value, setValue] = useState(''), [error, setError] = useState(''), [checking, setChecking] = useState(false);
  async function submit(event) {
    event.preventDefault(); setChecking(true); setError('');
    try { await obsGet(value, '/system', { limit: 1 }); onToken(value); }
    catch (err) { setError(err.status === 401 ? ui.obs.token_bad : err.message); }
    finally { setChecking(false); }
  }
  return <main className={styles.gate}>
    <form className={styles.gateCard} onSubmit={submit}>
      <span className={styles.gateIcon}><ShieldCheck size={22} aria-hidden="true" /></span>
      <h1>{ui.obs.token_title}</h1>
      <p>{ui.obs.token_hint}</p>
      <Input label={ui.obs.token_label} type="password" autoComplete="off" value={value} onChange={event => setValue(event.target.value)} />
      {error && <p role="alert" className={styles.gateError}>{error}</p>}
      <Button type="submit" variant="primary" loading={checking} disabled={!value}>{ui.obs.token_submit}</Button>
    </form>
  </main>;
}

function Nav({ collapsed, onNavigate }) {
  return <nav aria-label={ui.obs.sidebar} className={styles.nav}>
    {PAGES.map(([path, Icon], index) => { const label = ui.obs.pages[index]; return <NavLink key={path} to={`/observability/${path}`} end={path === ''} className={({ isActive }) => `${styles.link} ${isActive ? styles.active : ''}`} onClick={onNavigate} title={collapsed ? label : undefined}>
      <Icon size={18} aria-hidden="true" /><span className={collapsed ? 'visually-hidden' : undefined}>{label}</span>
    </NavLink>; })}
  </nav>;
}

/** /observability/*: asks for the admin token once (kept in memory only), then shows the shell and the pages. */
export function ObsApp() {
  const [token, setToken] = useState(''), [range, setRange] = useState('24h');
  const [collapsed, setCollapsed] = useState(false), [drawer, setDrawer] = useState(false);
  const client = useQueryClient(), here = useLocation().pathname.split('/')[2] || '';
  if (!token) return <TokenGate onToken={setToken} />;
  return <div className={`${styles.shell} ${collapsed ? styles.collapsed : ''}`}>
    <aside className={styles.sidebar}>
      <div className={styles.brand}><MessageSquare size={18} aria-hidden="true" /><span className={collapsed ? 'visually-hidden' : undefined}>{ui.title}</span></div>
      <Nav collapsed={collapsed} />
      <IconButton icon={collapsed ? ChevronsRight : ChevronsLeft} label={collapsed ? ui.obs.expand : ui.obs.collapse} onClick={() => setCollapsed(value => !value)} className={styles.collapse} />
    </aside>
    <Drawer open={drawer} side="left" title={ui.obs.sidebar} onClose={() => setDrawer(false)}><Nav onNavigate={() => setDrawer(false)} /></Drawer>
    <div className={styles.main}>
      <header className={styles.top}>
        <IconButton icon={MenuIcon} label={ui.obs.open_nav} className={styles.menuButton} onClick={() => setDrawer(true)} />
        <h1>{ui.obs.pages[Math.max(0, PAGES.findIndex(([path]) => path === here))]}</h1>
        <div className={styles.filters}>
          <TimeRangePicker value={range} onChange={setRange} />
          <IconButton icon={RefreshCw} label={ui.obs.refresh} onClick={() => client.invalidateQueries({ queryKey: ['obs'] })} />
          <NavLink to="/" className={styles.back}><FileText size={16} aria-hidden="true" />{ui.chat}</NavLink>
          <ThemeToggle />
          <IconButton icon={LogOut} label={ui.obs.sign_out} onClick={() => setToken('')} />
        </div>
      </header>
      <main className={styles.page}>
        <Routes>
          <Route index element={<OverviewPage token={token} range={range} />} />
          <Route path="*" element={<EmptyState icon={Layers} title={ui.obs.soon_title}>{ui.obs.soon}</EmptyState>} />
        </Routes>
      </main>
    </div>
  </div>;
}
