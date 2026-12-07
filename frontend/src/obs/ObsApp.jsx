import { useEffect, useRef, useState } from 'react';
import { NavLink, Route, Routes, useLocation } from 'react-router';
import { useQueryClient } from '@tanstack/react-query';
import { Activity, AlertOctagon, Bot, ChevronsLeft, ChevronsRight, FileScan, FileSearch, FileText, Filter, FolderOpen, GitBranch, ClipboardCheck, Layers, LayoutDashboard, LogOut, Menu as MenuIcon, MessageSquare, Radio, RefreshCw, Search, Server, ShieldCheck, Users, Wrench } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Button, IconButton } from '../components/Button.jsx';
import { EmptyState } from '../components/Feedback.jsx';
import { Input, Select } from '../components/Form.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { ThemeToggle } from '../components/ThemeToggle.jsx';
import { TimeRangePicker } from '../components/TimeRangePicker.jsx';
import { obsGet } from './obsApi.js';
import { ObsContext, useFilters, useObs } from './obsState.js';
import { DocumentsPage } from './DocumentsPage.jsx';
import { ErrorsPage } from './ErrorsPage.jsx';
import { EvaluationPage } from './EvaluationPage.jsx';
import { FunnelsPage } from './FunnelsPage.jsx';
import { IngestionPage } from './IngestionPage.jsx';
import { LlmPage } from './LlmPage.jsx';
import { OcrPage } from './OcrPage.jsx';
import { SecurityPage } from './SecurityPage.jsx';
import { SystemPage } from './SystemPage.jsx';
import { OverviewPage } from './OverviewPage.jsx';
import { RagPage } from './RagPage.jsx';
import { RetrievedPage } from './RetrievedPage.jsx';
import { SessionDetailPage, SessionsPage } from './SessionsPage.jsx';
import { ToolsPage } from './ToolsPage.jsx';
import { TraceDetailPage } from './TraceDetailPage.jsx';
import { TracesPage } from './TracesPage.jsx';
import styles from './ObsApp.module.css';

// The pages of docs/08 section 7 and 7b (labels in ui.json, same order); the two file pages come last so the earlier positions stay put.
export const PAGES = [['', LayoutDashboard], ['sessions', Users], ['traces', GitBranch], ['llm', Bot], ['tools', Wrench], ['rag', Search], ['ingestion', Layers], ['ocr', FileScan], ['funnels', Activity], ['errors', AlertOctagon], ['security', ShieldCheck], ['system', Server], ['documents', FolderOpen], ['retrieved', FileSearch], ['evaluation', ClipboardCheck]];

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
  const { filters } = useObs();
  return <nav aria-label={ui.obs.sidebar} className={styles.nav}>
    {PAGES.map(([path, Icon], index) => {
      const label = ui.obs.pages[index];
      return <NavLink key={path} to={filters.link(path)} end={path === ''} className={({ isActive }) => `${styles.link} ${isActive ? styles.active : ''}`} onClick={onNavigate} title={collapsed ? label : undefined}>
        <Icon size={18} aria-hidden="true" /><span className={collapsed ? 'visually-hidden' : undefined}>{label}</span>
      </NavLink>;
    })}
  </nav>;
}

function FilterBar({ filters }) {
  return <div className={styles.filterBar} role="group" aria-label={ui.obs.filters}>
    <Input label={ui.obs.filter_session} value={filters.session_id} onChange={event => filters.set({ session_id: event.target.value.trim() })} />
    <Input label={ui.obs.filter_model} value={filters.model} onChange={event => filters.set({ model: event.target.value.trim() })} />
    <Input label={ui.obs.filter_tool} value={filters.tool} onChange={event => filters.set({ tool: event.target.value.trim() })} />
    <Select label={ui.obs.filter_status} value={filters.status} onChange={event => filters.set({ status: event.target.value })}
      options={[{ value: '', label: ui.obs.status_any }, ...['ok', 'partial', 'error'].map(value => ({ value, label: value }))]} />
    <Button size="sm" onClick={() => filters.set({ session_id: '', model: '', tool: '', status: '', outcome: '', intent: '', reason: '', include_eval: '', from: '', to: '' })}>{ui.obs.clear}</Button>
  </div>;
}

/** /observability/*: asks for the admin token once (kept in memory only), then shows the shell and the pages. */
export function ObsApp() {
  const [token, setToken] = useState('');
  const [collapsed, setCollapsed] = useState(false), [drawer, setDrawer] = useState(false), [showFilters, setShowFilters] = useState(false);
  const client = useQueryClient(), filters = useFilters(), location = useLocation(), here = location.pathname.split('/')[2] || '';
  // Row links open detail pages without query parameters; keep the chosen time range across them.
  const remembered = useRef('');
  useEffect(() => {
    if (filters.hasRange) remembered.current = filters.from ? '' : filters.range;
    else if (remembered.current) filters.set({ range: remembered.current });
  }, [location.pathname, location.search]);
  if (!token) return <TokenGate onToken={setToken} />;
  const active = ['session_id', 'model', 'tool', 'status', 'outcome', 'intent', 'reason'].filter(name => filters[name]).length;
  const index = Math.max(0, PAGES.findIndex(([path]) => path === here));
  return <ObsContext value={{ token, filters }}>
    <div className={`${styles.shell} ${collapsed ? styles.collapsed : ''}`}>
      <aside className={styles.sidebar}>
        <div className={styles.brand}><MessageSquare size={18} aria-hidden="true" /><span className={collapsed ? 'visually-hidden' : undefined}>{ui.title}</span></div>
        <Nav collapsed={collapsed} />
        <IconButton icon={collapsed ? ChevronsRight : ChevronsLeft} label={collapsed ? ui.obs.expand : ui.obs.collapse} onClick={() => setCollapsed(value => !value)} className={styles.collapse} />
      </aside>
      <Drawer open={drawer} side="left" title={ui.obs.sidebar} onClose={() => setDrawer(false)}><Nav onNavigate={() => setDrawer(false)} /></Drawer>
      <div className={styles.main}>
        <header className={styles.top}>
          <IconButton icon={MenuIcon} label={ui.obs.open_nav} className={styles.menuButton} onClick={() => setDrawer(true)} />
          <h1>{ui.obs.pages[index]}</h1>
          <div className={styles.filters}>
            <TimeRangePicker value={filters.range} custom={!!(filters.from && filters.to)} onChange={range => filters.set({ range, from: '', to: '' })} />
            <Button size="sm" icon={Filter} aria-expanded={showFilters} onClick={() => setShowFilters(value => !value)}>{ui.obs.filters}{active ? ` (${active})` : ''}</Button>
            <Button size="sm" icon={Radio} aria-pressed={filters.live} variant={filters.live ? 'primary' : 'secondary'} onClick={() => filters.set({ live: filters.live ? '' : '1' })}>{ui.obs.live}</Button>
            <Button size="sm" icon={ClipboardCheck} aria-pressed={!!filters.include_eval} variant={filters.include_eval ? 'primary' : 'secondary'} title={ui.obs.eval_traces_hint} onClick={() => filters.set({ include_eval: filters.include_eval ? '' : '1' })}>{ui.obs.eval_traces}</Button>
            <IconButton icon={RefreshCw} label={ui.obs.refresh} onClick={() => client.invalidateQueries({ queryKey: ['obs'] })} />
            <NavLink to="/" className={styles.back}><FileText size={16} aria-hidden="true" />{ui.chat}</NavLink>
            <ThemeToggle />
            <IconButton icon={LogOut} label={ui.obs.sign_out} onClick={() => setToken('')} />
          </div>
          {showFilters && <FilterBar filters={filters} />}
        </header>
        <main className={styles.page} id="obs-content">
          <Routes>
            <Route index element={<OverviewPage />} />
            <Route path="sessions" element={<SessionsPage />} />
            <Route path="sessions/:id" element={<SessionDetailPage />} />
            <Route path="traces" element={<TracesPage />} />
            <Route path="llm" element={<LlmPage />} />
            <Route path="tools" element={<ToolsPage />} />
            <Route path="rag" element={<RagPage />} />
            <Route path="ingestion" element={<IngestionPage />} />
            <Route path="ocr" element={<OcrPage />} />
            <Route path="funnels" element={<FunnelsPage />} />
            <Route path="errors" element={<ErrorsPage />} />
            <Route path="security" element={<SecurityPage />} />
            <Route path="system" element={<SystemPage />} />
            <Route path="documents" element={<DocumentsPage />} />
            <Route path="retrieved" element={<RetrievedPage />} />
            <Route path="evaluation" element={<EvaluationPage />} />
            <Route path="traces/:id" element={<TraceDetailPage />} />
            <Route path="*" element={<EmptyState icon={Layers} title={ui.obs.soon_title}>{ui.obs.soon}</EmptyState>} />
          </Routes>
        </main>
      </div>
    </div>
  </ObsContext>;
}
