import ui from '../../../config/ui.json';
import { DataTable } from '../components/DataTable.jsx';
import { short, time } from './format.js';
import { Block, Boundary, DemoBadge, LoadMore } from './PageState.jsx';
import { useObsPages } from './obsState.js';

/** Errors: failed spans and failed traces grouped by error type and component, with count, first and last seen, and an example trace. */
export function ErrorsPage() {
  const query = useObsPages('/errors');
  return <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={ui.obs.no_errors_title} emptyHint={ui.obs.no_errors_hint}>{data => <Block title={ui.obs.pages[9]} note={ui.obs.errors_note}>
    <DataTable label={ui.obs.pages[9]} filterKeys={['component', 'type']} footer={<LoadMore query={query} />} defaultSort={{ key: 'count', direction: -1 }}
      rows={data.items.map(group => ({ ...group, id: `${group.type}|${group.component}` }))} rowHref={row => `/observability/traces/${row.example_trace_id}`}
      columns={[
        { key: 'type', label: ui.obs.col_type, render: row => <>{row.type} <DemoBadge show={row.seeded} /></> }, { key: 'component', label: ui.obs.col_component },
        { key: 'count', label: ui.obs.col_count, align: 'right' }, { key: 'first_seen', label: ui.obs.col_first, render: row => time(row.first_seen) }, { key: 'last_seen', label: ui.obs.col_last, render: row => time(row.last_seen) },
        { key: 'example_trace_id', label: ui.obs.col_example, mono: true }, { key: 'example_message', label: ui.obs.col_summary, render: row => short(row.example_message, 120) },
      ]} />
  </Block>}</Boundary>;
}
