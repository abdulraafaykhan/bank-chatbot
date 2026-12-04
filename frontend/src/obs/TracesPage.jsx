import ui from '../../../config/ui.json';
import { StatusPill } from '../components/Badge.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { ms, num, short, time, usd } from './format.js';
import { Block, Boundary, DemoBadge, LoadMore } from './PageState.jsx';
import { useObsPages } from './obsState.js';

/** Trace list (turns, ingestion jobs, script runs) newest first. The top-bar filters apply; rows open the trace. */
export function TracesPage() {
  const query = useObsPages('/traces');
  return <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={ui.obs.no_data}>{data => <Block title={ui.obs.pages[2]} note={ui.obs.traces_note}>
    <DataTable label={ui.obs.pages[2]} pageSize={15} filterKeys={['status', 'kind', 'path']} footer={<LoadMore query={query} />} defaultSort={{ key: 'started_at', direction: -1 }}
      rows={data.items.map(row => ({ ...row, id: row.trace_id }))} rowHref={row => `/observability/traces/${row.trace_id}`}
      columns={[
        { key: 'started_at', label: ui.obs.col_time, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> },
        { key: 'trace_id', label: ui.obs.col_trace, mono: true },
        { key: 'status', label: ui.obs.col_status, render: row => <StatusPill status={row.status} /> },
        { key: 'kind', label: ui.obs.col_kind },
        { key: 'path', label: ui.obs.col_path, filterValue: row => row.path || '–', render: row => row.path || '–' },
        { key: 'duration_ms', label: ui.obs.col_duration, align: 'right', render: row => ms(row.duration_ms) },
        { key: 'tokens_in', label: ui.obs.col_tokens, align: 'right', render: row => `${num(row.tokens_in)} / ${num(row.tokens_out)}` },
        { key: 'shadow_cost_usd', label: ui.obs.col_shadow, align: 'right', render: row => usd(row.shadow_cost_usd) },
        { key: 'models_used', label: ui.obs.col_models, sortValue: row => row.models_used.join(), render: row => row.models_used.join(', ') || '–' },
        { key: 'tool_calls', label: ui.obs.col_tools, align: 'right' },
        { key: 'user_message', label: ui.obs.col_message, render: row => short(row.user_message || row.error_summary, 70) },
      ]} />
  </Block>}</Boundary>;
}
