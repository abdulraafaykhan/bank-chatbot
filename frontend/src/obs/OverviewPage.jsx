import { useMemo } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Activity } from 'lucide-react';
import { Area, AreaChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip as ChartTip, XAxis, YAxis } from 'recharts';
import ui from '../../../config/ui.json';
import { StatusPill } from '../components/Badge.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { EmptyState, ErrorState, Notice, Skeleton } from '../components/Feedback.jsx';
import { rangeQuery } from '../components/TimeRangePicker.jsx';
import { obsGet } from './obsApi.js';
import styles from './OverviewPage.module.css';

const ms = value => (value == null ? '–' : value >= 1000 ? `${(value / 1000).toFixed(1)} s` : `${Math.round(value)} ms`);
const percent = value => `${(value * 100).toFixed(1)}%`;
const usd = value => `$${value.toFixed(4)}`;
const time = value => new Date(value).toLocaleString([], { month: 'short', day: 'numeric', hour: '2-digit', minute: '2-digit' });
const axis = { tick: { fill: 'var(--chart-axis)', fontSize: 12 }, stroke: 'var(--chart-grid)' };

function Chart({ title, children }) {
  return <Card title={title}><div className={styles.chart}><ResponsiveContainer width="100%" height="100%" minWidth={0}>{children}</ResponsiveContainer></div></Card>;
}

/** Overview page: warnings, KPI cards with sparklines, latency and token charts, model share, recent errors and slowest turns. */
export function OverviewPage({ token, range }) {
  const query = useQuery({ queryKey: ['obs', 'overview', token, range], queryFn: () => obsGet(token, '/overview', rangeQuery(range)) });
  const data = query.data;
  const series = useMemo(() => data?.series.map(point => ({ ...point, label: time(point.t) })) || [], [data]);
  if (query.isPending) return <div className={styles.grid} aria-busy="true">{Array.from({ length: 9 }, (_, i) => <Skeleton key={i} height={112} radius="var(--radius-lg)" />)}</div>;
  if (query.isError) return <ErrorState title={ui.obs.load_error} message={query.error.message} onRetry={() => query.refetch()} />;
  if (!data.kpis.turns) return <EmptyState icon={Activity} title={ui.obs.no_data}>{ui.obs.no_data_hint}</EmptyState>;
  const { kpis, sparklines: spark } = data;
  const cards = [
    [ui.obs.kpi_turns, kpis.turns.toLocaleString(), null, spark.turns], [ui.obs.kpi_sessions, kpis.sessions.toLocaleString()],
    [ui.obs.kpi_error_rate, percent(kpis.error_rate), `${Math.round(kpis.error_rate * kpis.turns)} / ${kpis.turns}`, spark.errors, kpis.error_rate ? 'danger' : 'success'],
    [ui.obs.kpi_latency, `${ms(kpis.p50_ms)} / ${ms(kpis.p95_ms)}`, null, spark.p95_ms],
    [ui.obs.kpi_tokens, `${kpis.tokens_in.toLocaleString()} / ${kpis.tokens_out.toLocaleString()}`, null, spark.tokens_in],
    [ui.obs.kpi_cost, `${usd(kpis.cost_usd_est)} / ${usd(kpis.shadow_cost_usd)}`, null, spark.shadow_cost_usd],
    [ui.obs.kpi_fallback, percent(kpis.fallback_rate), null, null, kpis.fallback_rate ? 'warning' : 'success'],
    [ui.obs.kpi_escalation, percent(kpis.escalation_rate)], [ui.obs.kpi_code_only, percent(kpis.code_only_share)],
  ];
  return <div className={styles.page}>
    {data.warnings.length > 0 && <section aria-label={ui.obs.warnings} className={styles.warnings}>{data.warnings.map(item => <Notice key={item.code} tone={item.level === 'danger' ? 'danger' : 'warning'}>{item.message}</Notice>)}</section>}
    <div className={styles.grid}>{cards.map(([label, value, hint, sparkline, tone]) => <KpiCard key={label} label={label} value={value} hint={hint} sparkline={sparkline} tone={tone} />)}</div>
    <div className={styles.charts}>
      <Chart title={ui.obs.latency_title}>
        <LineChart data={series}><CartesianGrid stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="label" {...axis} minTickGap={32} /><YAxis {...axis} tickFormatter={ms} width={56} />
          <ChartTip formatter={ms} contentStyle={{ background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)' }} /><Legend />
          <Line type="monotone" dataKey="p50_ms" name="p50" stroke="var(--data-1)" dot={false} strokeWidth={2} connectNulls /><Line type="monotone" dataKey="p95_ms" name="p95" stroke="var(--data-2)" dot={false} strokeWidth={2} connectNulls /></LineChart>
      </Chart>
      <Chart title={ui.obs.tokens_title}>
        <AreaChart data={series}><CartesianGrid stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="label" {...axis} minTickGap={32} /><YAxis {...axis} width={56} />
          <ChartTip contentStyle={{ background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)' }} /><Legend />
          <Area type="monotone" dataKey="tokens_in" name="in" stackId="t" stroke="var(--data-1)" fill="var(--data-1)" fillOpacity={0.35} /><Area type="monotone" dataKey="tokens_out" name="out" stackId="t" stroke="var(--data-3)" fill="var(--data-3)" fillOpacity={0.35} /></AreaChart>
      </Chart>
    </div>
    <Card title={ui.obs.models_title}>
      <ul className={styles.models}>{data.model_share.map(model => <li key={model.model}>
        <span className={styles.modelName}>{model.model}</span>
        <span className={styles.bar} role="img" aria-label={`${model.model} ${percent(model.share)}`}><i style={{ width: percent(model.share) }} /></span>
        <span className={styles.modelStat}>{percent(model.share)} · {model.calls.toLocaleString()}</span>
      </li>)}</ul>
    </Card>
    <div className={styles.tables}>
      <Card title={ui.obs.recent_errors}>
        <DataTable label={ui.obs.recent_errors} rows={data.recent_errors.map(row => ({ ...row, id: row.trace_id }))} empty={<p className={styles.none}>{ui.obs.no_errors}</p>} searchable={false} pageSize={5}
          columns={[{ key: 'started_at', label: ui.obs.col_time, render: row => time(row.started_at) }, { key: 'trace_id', label: ui.obs.col_trace, mono: true }, { key: 'error_summary', label: ui.obs.col_summary }]} />
      </Card>
      <Card title={ui.obs.slowest}>
        <DataTable label={ui.obs.slowest} rows={data.slowest_turns.map(row => ({ ...row, id: row.trace_id }))} searchable={false} pageSize={5}
          columns={[{ key: 'started_at', label: ui.obs.col_time, render: row => time(row.started_at) }, { key: 'duration_ms', label: ui.obs.col_duration, align: 'right', render: row => ms(row.duration_ms) },
            { key: 'status', label: ui.obs.col_status, render: row => <StatusPill status={row.status} /> }, { key: 'user_message', label: ui.obs.col_message }]} />
      </Card>
    </div>
  </div>;
}
