import { Inbox } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Badge, StatusPill } from '../components/Badge.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { EmptyState } from '../components/Feedback.jsx';
import { Select } from '../components/Form.jsx';
import { ms, num, short, time, usd } from './format.js';
import { Block, Boundary, DemoBadge, LoadMore } from './PageState.jsx';
import { useObs, useObsPages } from './obsState.js';
import styles from './Pages.module.css';

const BAD = ['declined', 'unsupported', 'error'];

/** Outcome, intent and reason filters. They are server-side, so they narrow the whole range and not just the rows already loaded. */
function Filters({ catalog }) {
  const { filters } = useObs();
  const list = (name, values) => [{ value: '', label: ui.obs.filter_any }, ...(values || []).map(value => ({ value: value.code || value, label: value.code || value }))];
  return <div className={styles.filterRow} role="group" aria-label={ui.obs.filters}>
    <Select label={ui.obs.filter_outcome} value={filters.outcome} onChange={event => filters.set({ outcome: event.target.value })} options={list('outcome', catalog.outcomes)} />
    <Select label={ui.obs.filter_intent} value={filters.intent} onChange={event => filters.set({ intent: event.target.value })} options={list('intent', catalog.intents)} />
    <Select label={ui.obs.filter_reason} value={filters.reason} onChange={event => filters.set({ reason: event.target.value })} options={list('reason', catalog.reasons)} />
  </div>;
}

/** Trace list (turns, ingestion jobs, script runs) newest first. The top-bar filters apply; rows open the trace. */
export function TracesPage() {
  const query = useObsPages('/traces');
  const catalog = query.data?.catalog || {};
  return <Boundary query={query}>{data => <Block title={ui.obs.pages[2]} note={ui.obs.traces_note}>
    <Filters catalog={catalog} />
    {!data.items.length ? <EmptyState icon={Inbox} title={ui.obs.no_data}>{ui.obs.no_data_hint}</EmptyState> :
    <DataTable label={ui.obs.pages[2]} pageSize={15} filterKeys={['status', 'kind', 'path']} footer={<LoadMore query={query} />} defaultSort={{ key: 'started_at', direction: -1 }}
      rows={data.items.map(row => ({ ...row, id: row.trace_id }))} rowHref={row => `/observability/traces/${row.trace_id}`}
      columns={[
        { key: 'started_at', label: ui.obs.col_time, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> },
        { key: 'trace_id', label: ui.obs.col_trace, mono: true },
        { key: 'status', label: ui.obs.col_status, render: row => <StatusPill status={row.status} /> },
        { key: 'outcome', label: ui.obs.col_outcome, filterValue: row => row.outcome || '–', render: row => row.outcome ? <Badge tone={BAD.includes(row.outcome) ? 'warning' : 'success'}>{row.outcome}</Badge> : '–' },
        { key: 'intent', label: ui.obs.col_intent, filterValue: row => row.intent || '–', render: row => row.intent || '–' },
        { key: 'reason_text', label: ui.obs.col_reasons, sortValue: row => (row.reasons || []).length, render: row => (row.reasons || []).length ? <span className={styles.badges}>{row.reasons.map(reason => <Badge key={reason.code} tone={reason.severity === 'danger' ? 'danger' : reason.severity === 'warning' ? 'warning' : 'neutral'} title={reason.sentence}>{reason.code}</Badge>)}</span> : '–' },
        { key: 'kind', label: ui.obs.col_kind },
        { key: 'path', label: ui.obs.col_path, filterValue: row => row.path || '–', render: row => row.path || '–' },
        { key: 'duration_ms', label: ui.obs.col_duration, align: 'right', render: row => ms(row.duration_ms) },
        { key: 'tokens_in', label: ui.obs.col_tokens, align: 'right', render: row => `${num(row.tokens_in)} / ${num(row.tokens_out)}` },
        { key: 'shadow_cost_usd', label: ui.obs.col_shadow, align: 'right', render: row => usd(row.shadow_cost_usd) },
        { key: 'models_used', label: ui.obs.col_models, sortValue: row => row.models_used.join(), render: row => row.models_used.join(', ') || '–' },
        { key: 'tool_calls', label: ui.obs.col_tools, align: 'right' },
        { key: 'user_message', label: ui.obs.col_message, render: row => short(row.user_message || row.error_summary, 70) },
      ]} />}
  </Block>}</Boundary>;
}
