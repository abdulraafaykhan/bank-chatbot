import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { BarList } from '../components/BarList.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { ms, num, percent, short } from './format.js';
import { Block, Boundary } from './PageState.jsx';
import { useObs, useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

/**
 * Tools: per tool calls, outcomes (ok, validation failed, blocked, error), latency and top error codes; sampled arguments;
 * tools that were offered but never called; how often each limit was hit; how often each tool was visible to the model.
 */
export function ToolsPage() {
  const { filters } = useObs();
  const query = useObsQuery('/tools');
  return <Boundary query={query} isEmpty={data => !data.tools.length && !data.never_called.length} emptyTitle={ui.obs.no_tool_calls}>{data => {
    const calls = data.tools.reduce((sum, tool) => sum + tool.calls, 0), bad = data.tools.reduce((sum, tool) => sum + tool.calls - tool.ok, 0);
    const samples = data.tools.flatMap(tool => tool.sampled_args.map(sample => ({ ...sample, tool: tool.tool, id: `${tool.tool}-${sample.trace_id}` })));
    const total = Math.max(1, ...Object.values(data.visibility));
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.tool_calls} value={num(calls)} />
        <KpiCard label={ui.obs.not_ok} value={num(bad)} tone={bad ? 'warning' : 'success'} hint={percent(calls ? bad / calls : 0)} />
        <KpiCard label={ui.obs.never_called} value={num(data.never_called.length)} />
        <KpiCard label={ui.obs.limit_hits} value={num(Object.values(data.limit_hits).reduce((sum, count) => sum + count, 0))} tone={Object.keys(data.limit_hits).length ? 'warning' : 'success'} />
      </div>
      <Block title={ui.obs.tools_table} note={ui.obs.tools_note}>
        <DataTable label={ui.obs.tools_table} filterKeys={['health']} rowHref={row => filters.link('traces', { tool: row.tool })} empty={<p className={styles.hint}>{ui.obs.no_tool_calls}</p>}
          rows={data.tools.map(tool => ({ ...tool, id: tool.tool, health: tool.ok === tool.calls ? ui.obs.clean : ui.obs.has_errors, p50: tool.latency_ms.p50, p95: tool.latency_ms.p95 }))}
          columns={[
            { key: 'tool', label: ui.obs.col_tool, mono: true }, { key: 'calls', label: ui.obs.col_calls, align: 'right' },
            { key: 'health', label: ui.obs.col_health, render: row => <Badge tone={row.health === ui.obs.clean ? 'success' : 'warning'}>{row.health}</Badge> },
            { key: 'ok', label: ui.obs.col_ok, align: 'right' }, { key: 'validation_failed', label: ui.obs.col_invalid, align: 'right' }, { key: 'blocked', label: ui.obs.col_blocked, align: 'right' }, { key: 'error', label: ui.obs.col_errors, align: 'right' },
            { key: 'success_rate', label: ui.obs.col_success, align: 'right', render: row => percent(row.success_rate) },
            { key: 'p50', label: 'p50', align: 'right', render: row => ms(row.p50) }, { key: 'p95', label: 'p95', align: 'right', render: row => ms(row.p95) },
            { key: 'top_errors', label: ui.obs.col_top_errors, sortValue: row => row.top_errors.length, render: row => row.top_errors.map(error => `${error.code} ×${error.count}`).join(', ') || '–' },
          ]} />
      </Block>
      <div className={styles.two}>
        <Card title={ui.obs.visibility_title}><BarList label={ui.obs.visibility_title} items={Object.entries(data.visibility).map(([name, count]) => ({ label: name, value: `${num(count)} ${ui.obs.turns_word}`, share: count / total }))} /></Card>
        <Card title={ui.obs.never_called}>
          <div className={styles.badges}>{data.never_called.length ? data.never_called.map(name => <Badge key={name}>{name}</Badge>) : <span className={styles.hint}>{ui.obs.none}</span>}</div>
          <h3 className={styles.sub}>{ui.obs.limit_hits}</h3>
          {Object.keys(data.limit_hits).length ? <BarList label={ui.obs.limit_hits} items={Object.entries(data.limit_hits).map(([name, count]) => ({ label: name, value: String(count), share: 1, tone: 'warning' }))} /> : <p className={styles.hint}>{ui.obs.none}</p>}
        </Card>
      </div>
      <Block title={ui.obs.sampled_args} note={samples.length ? ui.obs.sampled_note : ui.obs.no_samples}>
        {samples.length > 0 && <DataTable label={ui.obs.sampled_args} filterKeys={['tool']} rowHref={row => `/observability/traces/${row.trace_id}`} rows={samples}
          columns={[{ key: 'tool', label: ui.obs.col_tool, mono: true }, { key: 'trace_id', label: ui.obs.col_trace, mono: true }, { key: 'args', label: ui.obs.col_args, mono: true, sortValue: row => JSON.stringify(row.args), render: row => short(JSON.stringify(row.args), 160) }]} />}
      </Block>
    </div>;
  }}</Boundary>;
}
