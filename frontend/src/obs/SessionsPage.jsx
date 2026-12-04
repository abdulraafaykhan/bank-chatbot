import { Link, useParams } from 'react-router';
import { Bot, CircleDot, FileUp, GitBranch, LogIn, LogOut, User, Workflow } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Badge, StatusPill } from '../components/Badge.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { ms, num, seconds, short, time, usd } from './format.js';
import { Block, Boundary, DemoBadge, LoadMore } from './PageState.jsx';
import { useObs, useObsDetail, useObsPages } from './obsState.js';
import styles from './SessionsPage.module.css';

const MARKER = { start: CircleDot, auth: LogIn, flow: Workflow, upload: FileUp, end: LogOut };

/** Sessions list: start, duration, turns, auth state, tokens, cost, errors, end reason. Rows open the session. */
export function SessionsPage() {
  const query = useObsPages('/sessions');
  return <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={ui.obs.no_sessions}>{data => <Block title={ui.obs.pages[1]} note={ui.obs.sessions_note}>
    <DataTable label={ui.obs.pages[1]} pageSize={15} filterKeys={['auth_state', 'end_reason']} footer={<LoadMore query={query} />} defaultSort={{ key: 'started_at', direction: -1 }}
      rows={data.items.map(row => ({ ...row, id: row.session_id }))} rowHref={row => `/observability/sessions/${row.session_id}`}
      columns={[
        { key: 'started_at', label: ui.obs.col_started, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> },
        { key: 'session_id', label: ui.obs.col_session, mono: true, render: row => row.session_id.slice(0, 10) },
        { key: 'duration_s', label: ui.obs.col_duration, align: 'right', render: row => seconds(row.duration_s) },
        { key: 'turn_count', label: ui.obs.col_turns, align: 'right' },
        { key: 'auth_state', label: ui.obs.col_auth, render: row => <Badge tone={row.auth_state === 'VERIFIED' ? 'success' : 'neutral'}>{row.auth_state}</Badge> },
        { key: 'tokens_in', label: ui.obs.col_tokens, align: 'right', render: row => `${num(row.tokens_in)} / ${num(row.tokens_out)}` },
        { key: 'cost_usd_est', label: ui.obs.col_cost, align: 'right', render: row => `${usd(row.cost_usd_est)} / ${usd(row.shadow_cost_usd)}` },
        { key: 'error_count', label: ui.obs.col_errors, align: 'right', render: row => (row.error_count ? <Badge tone="danger">{row.error_count}</Badge> : 0) },
        { key: 'end_reason', label: ui.obs.col_end, filterValue: row => row.end_reason || ui.obs.open, render: row => row.end_reason || ui.obs.open },
      ]} />
  </Block>}</Boundary>;
}

/** One session: totals, the conversation timeline with auth, flow and upload markers, per-turn tokens and latency, files, and links to each trace. */
export function SessionDetailPage() {
  const { id } = useParams(), { filters } = useObs();
  const query = useObsDetail(`/sessions/${id}`);
  return <Boundary query={query}>{data => {
    const { session } = data;
    const items = [
      ...data.timeline.filter(entry => entry.type !== 'flow').map(entry => ({ at: entry.at, marker: entry })),
      ...data.turns.map(turn => ({ at: turn.started_at, turn })),
    ].sort((a, b) => a.at.localeCompare(b.at));
    return <div className={styles.page}>
      <header className={styles.head}>
        <Link to={filters.link('sessions')}>{ui.obs.back_sessions}</Link>
        <h2>{ui.obs.session} <code>{session.session_id}</code> <DemoBadge show={session.seeded} /></h2>
      </header>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.col_turns} value={num(session.turn_count)} />
        <KpiCard label={ui.obs.col_duration} value={seconds(session.duration_s)} />
        <KpiCard label={ui.obs.col_tokens} value={`${num(session.tokens_in)} / ${num(session.tokens_out)}`} />
        <KpiCard label={ui.obs.col_cost} value={`${usd(session.cost_usd_est)} / ${usd(session.shadow_cost_usd)}`} />
        <KpiCard label={ui.obs.col_errors} value={num(session.error_count)} tone={session.error_count ? 'danger' : 'success'} />
        <KpiCard label={ui.obs.col_end} value={session.end_reason || ui.obs.open} />
      </div>
      <Card title={ui.obs.timeline}>
        <ol className={styles.timeline}>{items.map((item, index) => {
          if (item.marker) {
            const Icon = MARKER[item.marker.type] || CircleDot;
            return <li key={index} className={styles.marker}><Icon size={14} aria-hidden="true" /><span>{time(item.at)}</span><strong>{item.marker.label}</strong>{item.marker.trace_id && <Link to={`/observability/traces/${item.marker.trace_id}`}>{ui.obs.open_trace}</Link>}</li>;
          }
          const turn = item.turn;
          return <li key={index} className={styles.turn}>
            <div className={styles.turnHead}><span>{time(turn.started_at)}</span><StatusPill status={turn.status} />
              <Badge>{turn.path}</Badge><Badge>{ms(turn.duration_ms)}</Badge><Badge>{num(turn.tokens_in)} / {num(turn.tokens_out)} {ui.obs.tokens_short}</Badge>
              {turn.flow && <Badge tone="info">{turn.flow.name}: {turn.flow.state_after || ui.obs.flow_done}</Badge>}
              <Link to={`/observability/traces/${turn.trace_id}`}>{ui.obs.open_trace}</Link></div>
            {turn.user_message && <p className={styles.user}><User size={14} aria-hidden="true" /> {turn.user_message}</p>}
            {turn.assistant_message && <p className={styles.bot}><Bot size={14} aria-hidden="true" /> {short(turn.assistant_message, 400)}</p>}
            {!turn.user_message && <p className={styles.muted}>{ui.obs.no_text}</p>}
          </li>;
        })}</ol>
      </Card>
      <Block title={ui.obs.files} note={data.files.length ? null : ui.obs.no_files}>
        {data.files.length > 0 && <DataTable label={ui.obs.files} searchable={false} rows={data.files.map(file => ({ ...file, id: file.doc_id }))} rowHref={row => `/observability/traces/${row.trace_id}`}
          columns={[{ key: 'filename', label: ui.obs.col_file, render: row => row.filename || row.doc_id }, { key: 'doc_id', label: ui.obs.col_doc, mono: true }, { key: 'status', label: ui.obs.col_status, render: row => <StatusPill status={row.status} /> }]} />}
      </Block>
      <p className={styles.muted}><GitBranch size={14} aria-hidden="true" /> {ui.obs.session_hint}</p>
    </div>;
  }}</Boundary>;
}
