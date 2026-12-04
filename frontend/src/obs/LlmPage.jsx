import { Link, useNavigate } from 'react-router';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip as ChartTip, XAxis, YAxis } from 'recharts';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { BarList } from '../components/BarList.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { ms, num, percent, time, usd } from './format.js';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { useObs, useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

const counts = map => Object.entries(map).map(([key, value]) => `${key} ${value}`).join(', ') || '–';
const PARTS = ['system', 'tool_schemas', 'history', 'tool_results', 'user_message'];
const axis = { tick: { fill: 'var(--chart-axis)', fontSize: 12 }, stroke: 'var(--chart-grid)' };

/**
 * LLM and models: per-model calls, tokens, latency, errors by type and finish reasons; the fallback matrix and each fallback chain;
 * context used against the window; free-tier headroom; tokens estimated against reported. Rows open the matching traces.
 * (No first-token latency: calls are not streamed.)
 */
export function LlmPage() {
  const { filters } = useObs(), navigate = useNavigate();
  const query = useObsQuery('/llm');
  return <Boundary query={query} isEmpty={data => !data.models.length} emptyTitle={ui.obs.no_model_calls}>{data => {
    const calls = data.models.reduce((sum, model) => sum + model.calls, 0), errors = data.models.reduce((sum, model) => sum + model.errors, 0);
    const chart = data.models.map(model => ({ model: model.model, p50: model.latency_ms.p50, p95: model.latency_ms.p95 }));
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.llm_calls} value={num(calls)} />
        <KpiCard label={ui.obs.col_errors} value={`${num(errors)} (${percent(calls ? errors / calls : 0)})`} tone={errors ? 'danger' : 'success'} />
        <KpiCard label={ui.obs.tokens_reported} value={num(data.tokens.reported.tokens)} hint={`${num(data.tokens.reported.calls)} ${ui.obs.calls}`} />
        <KpiCard label={ui.obs.tokens_estimated} value={num(data.tokens.estimated.tokens)} hint={`${num(data.tokens.estimated.calls)} ${ui.obs.calls}`} />
      </div>
      <Block title={ui.obs.models_table} note={ui.obs.llm_note}>
        <DataTable label={ui.obs.models_table} searchable filterKeys={['health']} pageSize={10} rowHref={row => filters.link('traces', { model: row.model })}
          rows={data.models.map(model => ({ ...model, id: model.model, health: model.errors ? ui.obs.has_errors : ui.obs.clean, p50: model.latency_ms.p50, p95: model.latency_ms.p95, p99: model.latency_ms.p99 }))}
          columns={[
            { key: 'model', label: ui.obs.col_model, mono: true }, { key: 'calls', label: ui.obs.col_calls, align: 'right' },
            { key: 'health', label: ui.obs.col_health, render: row => <Badge tone={row.errors ? 'danger' : 'success'}>{row.health}</Badge> },
            { key: 'errors', label: ui.obs.col_errors, align: 'right', render: row => `${row.errors} (${percent(row.error_rate)})` },
            { key: 'tokens_in', label: ui.obs.col_tokens, align: 'right', render: row => `${num(row.tokens_in)} / ${num(row.tokens_out)}` },
            { key: 'p50', label: 'p50', align: 'right', render: row => ms(row.p50) }, { key: 'p95', label: 'p95', align: 'right', render: row => ms(row.p95) }, { key: 'p99', label: 'p99', align: 'right', render: row => ms(row.p99) },
            { key: 'finish_reasons', label: ui.obs.col_finish, sortValue: row => JSON.stringify(row.finish_reasons), render: row => counts(row.finish_reasons) },
            { key: 'errors_by_type', label: ui.obs.col_error_types, sortValue: row => JSON.stringify(row.errors_by_type), render: row => counts(row.errors_by_type) },
            { key: 'estimated_calls', label: ui.obs.col_est_rep, align: 'right', render: row => `${row.estimated_calls} / ${row.reported_calls}` },
            { key: 'shadow_cost_usd', label: ui.obs.col_cost, align: 'right', render: row => `${usd(row.cost_usd_est)} / ${usd(row.shadow_cost_usd)}` },
          ]} />
      </Block>
      <div className={styles.two}>
        <Card title={ui.obs.latency_by_model}>
          <div className={styles.chart}><ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={chart} onClick={state => { const row = chart[Number(state?.activeTooltipIndex ?? state?.activeIndex)]; if (row) navigate(filters.link('traces', { model: row.model })); }}>
              <CartesianGrid stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="model" {...axis} tickFormatter={name => name.split('/').pop()} /><YAxis {...axis} tickFormatter={ms} width={56} />
              <ChartTip formatter={ms} contentStyle={{ background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)' }} /><Legend />
              <Bar dataKey="p50" name="p50" fill="var(--data-1)" /><Bar dataKey="p95" name="p95" fill="var(--data-2)" />
            </BarChart></ResponsiveContainer></div>
          <p className={styles.hint}>{ui.obs.bar_hint}</p>
        </Card>
        <Card title={ui.obs.quota_title}>
          <BarList mono={false} label={ui.obs.quota_title} items={data.quota_headroom.map(row => ({ label: row.kind, hint: row.lowest_remaining_seen != null ? `${ui.obs.lowest_seen} ${num(row.lowest_remaining_seen)}` : undefined,
            value: `${num(row.used)} / ${num(row.budget)} (${row.pct}%)`, share: row.pct / 100, tone: row.pct >= row.warn_pct ? 'warning' : undefined }))} />
          <h3 className={styles.sub}>{ui.obs.context_title}</h3>
          {data.context.length ? <BarList label={ui.obs.context_title} items={data.context.map(row => ({ label: row.model, value: `${num(row.avg_used)} / ${num(row.window)} (${row.avg_pct}%)`, share: row.avg_pct / 100 }))} /> : <p className={styles.hint}>{ui.obs.none}</p>}
        </Card>
      </div>
      <Block title={ui.obs.error_causes_title}>
        {data.models.some(model => model.errors) ? <div className={styles.two}>{data.models.filter(model => model.errors).map(model => <Card key={model.model} title={model.model}>
          <p className={styles.hint}>{num(model.errors)} / {num(model.calls)} ({percent(model.error_rate)})</p>
          <BarList mono={false} label={model.model} items={Object.entries(model.causes).map(([cause, count]) => ({ label: cause, value: num(count), share: count / model.errors, tone: 'danger' }))} />
        </Card>)}</div> : <p className={styles.hint}>{ui.obs.error_causes_none}</p>}
      </Block>
      <Block title={ui.obs.cooldown_title}>
        {data.cooldowns.length ? <BarList mono={false} label={ui.obs.cooldown_title} items={data.cooldowns.slice(0, 12).map((row, index) => ({ label: `${time(row.at)} · ${row.model}`, hint: row.why, value: ui.obs.cooldown_seconds.replace('{seconds}', row.seconds), share: row.seconds / Math.max(...data.cooldowns.map(item => item.seconds || 1)), tone: 'warning', to: `/observability/traces/${row.trace_id}?tab=spans&span=${row.span_id}` })).map((item, index) => ({ ...item, label: `${item.label} #${index + 1}` }))} /> : <p className={styles.hint}>{ui.obs.cooldown_none}</p>}
      </Block>
      <div className={styles.two}>
        <Card title={ui.obs.components_title}>
          {data.token_components.length ? <div className={styles.chart}><ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={data.token_components} layout="vertical"><CartesianGrid stroke="var(--chart-grid)" horizontal={false} /><XAxis type="number" {...axis} /><YAxis type="category" dataKey="model" {...axis} width={110} tickFormatter={name => name.split('/').pop()} />
              <ChartTip contentStyle={{ background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)' }} /><Legend />
              {PARTS.map((part, index) => <Bar key={part} dataKey={part} name={ui.obs['component_' + part]} stackId="tokens" fill={`var(--data-${index + 1})`} />)}
            </BarChart></ResponsiveContainer></div> : <p className={styles.hint}>{ui.obs.components_none}</p>}
          <p className={styles.hint}>{ui.obs.bar_hint}</p>
        </Card>
        <Card title={ui.obs.path_tokens_title}>
          {data.tokens_by_path.some(row => row.turns) ? <BarList mono={false} label={ui.obs.path_tokens_title} items={data.tokens_by_path.map(row => ({ label: ui.obs['path_' + row.path] || row.path, value: `${num(row.avg_tokens_in)} · ${num(row.turns)} ${ui.obs.col_turns}`, share: row.avg_tokens_in / Math.max(1, ...data.tokens_by_path.map(item => item.avg_tokens_in)) }))} /> : <p className={styles.hint}>{ui.obs.path_tokens_none}</p>}
        </Card>
      </div>
      <Block title={ui.obs.fallback_matrix} note={ui.obs.fallback_note}>
        <DataTable label={ui.obs.fallback_matrix} filterKeys={['from', 'to']} empty={<p className={styles.hint}>{ui.obs.no_fallbacks}</p>} rows={data.fallback_matrix.map(row => ({ ...row, id: `${row.from}>${row.to}` }))}
          columns={[{ key: 'from', label: ui.obs.col_from, mono: true }, { key: 'to', label: ui.obs.col_to, mono: true }, { key: 'count', label: ui.obs.col_count, align: 'right' }]} />
      </Block>
      <Block title={ui.obs.fallback_chains} note={ui.obs.chains_note}>
        <DataTable label={ui.obs.fallback_chains} filterKeys={['answered_by']} empty={<p className={styles.hint}>{ui.obs.no_fallbacks}</p>} rowHref={row => `/observability/traces/${row.trace_id}`}
          rows={data.fallback_chains.map(row => ({ ...row, id: row.trace_id }))}
          columns={[
            { key: 'trace_id', label: ui.obs.col_trace, mono: true, render: row => <>{row.trace_id} <DemoBadge show={row.seeded} /></> },
            { key: 'tried', label: ui.obs.col_tried, sortValue: row => row.tried.length, render: row => row.tried.map((step, index) => <span key={index}>{index > 0 && ' → '}{step.model.split('/').pop()} <Badge tone={step.status === 'ok' ? 'success' : 'danger'}>{step.error || step.status}</Badge></span>) },
            { key: 'answered_by', label: ui.obs.col_answered, render: row => row.answered_by || ui.obs.none },
          ]} />
      </Block>
      <p className={styles.hint}><Link to={filters.link('traces', { status: 'partial' })}>{ui.obs.see_partial}</Link></p>
    </div>;
  }}</Boundary>;
}
