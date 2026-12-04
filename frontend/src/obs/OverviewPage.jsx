import { useMemo } from 'react';
import { Link, useNavigate } from 'react-router';
import { Area, AreaChart, CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip as ChartTip, XAxis, YAxis } from 'recharts';
import ui from '../../../config/ui.json';
import { StatusPill } from '../components/Badge.jsx';
import { BarList } from '../components/BarList.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Notice } from '../components/Feedback.jsx';
import { ms, num, percent, short, time, usd } from './format.js';
import { Boundary, DemoBadge } from './PageState.jsx';
import { useObs, useObsQuery } from './obsState.js';
import styles from './OverviewPage.module.css';

const axis = { tick: { fill: 'var(--chart-axis)', fontSize: 12 }, stroke: 'var(--chart-grid)' };
const tip = { background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)', color: 'var(--color-text)' };
// Where a warning sends you: the page that explains it.
const WARNING_PAGE = { error_rate: 'errors', fallback_rate: 'llm', model_error_rate: 'llm', avg_input_tokens: 'llm', slow_turns: 'traces', dropped_writes: 'system' };

function Chart({ title, to, children, hint }) {
  return <Card title={title} actions={<Link to={to} className={styles.open}>{ui.obs.view_traces}</Link>}>
    <div className={styles.chart}><ResponsiveContainer width="100%" height="100%" minWidth={0}>{children}</ResponsiveContainer></div>
    <p className={styles.hint}>{hint}</p>
  </Card>;
}

/** Overview: warnings, KPI cards with sparklines, latency and token charts, model share, recent errors and slowest turns. Cards, chart points and rows open the matching traces. */
export function OverviewPage() {
  const { filters } = useObs(), navigate = useNavigate();
  const query = useObsQuery('/overview');
  const series = useMemo(() => query.data?.series.map(point => ({ ...point, label: time(point.t) })) || [], [query.data]);
  // Clicking a chart point opens the traces of that bucket.
  const drill = state => {
    const index = Number(state?.activeTooltipIndex ?? state?.activeIndex);
    const point = series[index];
    if (!point) return;
    navigate(filters.link('traces', { from: point.t, to: series[index + 1]?.t || filters.api().to }));
  };
  return <Boundary query={query} isEmpty={data => !data.kpis.turns}>{data => {
    const { kpis, sparklines: spark } = data;
    const traces = (extra) => filters.link('traces', extra);
    const cards = [
      [ui.obs.kpi_turns, num(kpis.turns), null, spark.turns, undefined, traces()],
      [ui.obs.kpi_sessions, num(kpis.sessions), null, spark.sessions, undefined, filters.link('sessions')],
      [ui.obs.kpi_error_rate, percent(kpis.error_rate), `${Math.round(kpis.error_rate * kpis.turns)} / ${kpis.turns}`, spark.error_rate, kpis.error_rate ? 'danger' : 'success', traces({ status: 'error' })],
      [ui.obs.kpi_latency, `${ms(kpis.p50_ms)} / ${ms(kpis.p95_ms)}`, null, spark.p95_ms, undefined, traces()],
      [ui.obs.kpi_tokens, `${num(kpis.tokens_in)} / ${num(kpis.tokens_out)}`, null, spark.tokens_in, undefined, filters.link('llm')],
      [ui.obs.kpi_cost, `${usd(kpis.cost_usd_est)} / ${usd(kpis.shadow_cost_usd)}`, null, spark.shadow_cost_usd, undefined, filters.link('llm')],
      [ui.obs.kpi_fallback, percent(kpis.fallback_rate), null, spark.fallback_rate, kpis.fallback_rate ? 'warning' : 'success', filters.link('llm')],
      [ui.obs.kpi_escalation, percent(kpis.escalation_rate), null, spark.escalation_rate, undefined, filters.link('funnels')],
      [ui.obs.kpi_code_only, percent(kpis.code_only_share), null, spark.code_only_share, undefined, traces()],
    ];
    return <div className={styles.page}>
      {data.warnings.length > 0 && <section aria-label={ui.obs.warnings} className={styles.warnings}>{data.warnings.map(item => <Notice key={item.code} tone={item.level === 'danger' ? 'danger' : 'warning'}
        action={WARNING_PAGE[item.code] && <Link to={filters.link(WARNING_PAGE[item.code])}>{ui.obs.investigate}</Link>}>{item.message}</Notice>)}</section>}
      <div className={styles.grid}>{cards.map(([label, value, hint, sparkline, tone, to]) => <KpiCard key={label} label={label} value={value} hint={hint} sparkline={sparkline} tone={tone} to={to} />)}</div>
      <div className={styles.charts}>
        <Chart title={ui.obs.latency_title} to={traces()} hint={ui.obs.chart_hint}>
          <LineChart data={series} onClick={drill}><CartesianGrid stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="label" {...axis} minTickGap={32} /><YAxis {...axis} tickFormatter={ms} width={56} />
            <ChartTip formatter={ms} contentStyle={tip} /><Legend />
            <Line type="monotone" dataKey="p50_ms" name="p50" stroke="var(--data-1)" dot={false} strokeWidth={2} connectNulls /><Line type="monotone" dataKey="p95_ms" name="p95" stroke="var(--data-2)" dot={false} strokeWidth={2} connectNulls /></LineChart>
        </Chart>
        <Chart title={ui.obs.tokens_title} to={filters.link('llm')} hint={ui.obs.chart_hint}>
          <AreaChart data={series} onClick={drill}><CartesianGrid stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="label" {...axis} minTickGap={32} /><YAxis {...axis} width={56} />
            <ChartTip contentStyle={tip} /><Legend />
            <Area type="monotone" dataKey="tokens_in" name="in" stackId="t" stroke="var(--data-1)" fill="var(--data-1)" fillOpacity={0.35} /><Area type="monotone" dataKey="tokens_out" name="out" stackId="t" stroke="var(--data-3)" fill="var(--data-3)" fillOpacity={0.35} /></AreaChart>
        </Chart>
      </div>
      <Card title={ui.obs.models_title}>
        <BarList label={ui.obs.models_title} items={data.model_share.map(model => ({ label: model.model, value: `${percent(model.share)} · ${num(model.calls)}`, share: model.share, to: filters.link('traces', { model: model.model }) }))} />
      </Card>
      <div className={styles.tables}>
        <Card title={ui.obs.decline_reasons_title}>
          {data.decline_reasons.length ? <BarList mono={false} label={ui.obs.decline_reasons_title} items={data.decline_reasons.map(row => ({ label: row.code, hint: row.sentence, value: num(row.count), share: row.count / data.decline_reasons[0].count, tone: row.severity === 'danger' ? 'danger' : 'warning', to: filters.link('traces', { reason: row.code }) }))} /> : <p className={styles.none}>{ui.obs.decline_reasons_none}</p>}
        </Card>
        <Card title={ui.obs.partial_reasons_title}>
          {data.partial_upload_reasons.length ? <BarList mono={false} label={ui.obs.partial_reasons_title} items={data.partial_upload_reasons.map(row => ({ label: row.code, hint: `${row.message} ${row.retryable ? ui.obs.retryable : ui.obs.not_retryable}`, value: num(row.count), share: row.count / data.partial_upload_reasons[0].count, tone: row.severity === 'danger' ? 'danger' : 'warning', to: filters.link('ingestion') }))} /> : <p className={styles.none}>{ui.obs.partial_reasons_none}</p>}
        </Card>
      </div>
      <Card title={ui.obs.feature_health}>
        <p className={styles.hint}>{ui.obs.feature_health_note}</p>
        <DataTable label={ui.obs.feature_health} searchable={false} pageSize={20} defaultSort={{ key: 'turns', direction: -1 }} rows={data.feature_health.map(row => ({ ...row, id: row.intent }))} rowHref={row => filters.link('traces', { intent: row.intent })}
          columns={[
            { key: 'intent', label: ui.obs.col_feature }, { key: 'turns', label: ui.obs.col_turns, align: 'right', render: row => num(row.turns) },
            { key: 'answered', label: ui.obs.col_answered, align: 'right', render: row => percent(row.answered) }, { key: 'declined', label: ui.obs.col_declined, align: 'right', render: row => percent(row.declined) },
            { key: 'error', label: ui.obs.col_error_pct, align: 'right', render: row => percent(row.error) }, { key: 'p50_ms', label: 'p50', align: 'right', render: row => ms(row.p50_ms) },
            { key: 'avg_tokens_in', label: ui.obs.col_avg_in, align: 'right', render: row => num(row.avg_tokens_in) },
          ]} />
      </Card>
      <div className={styles.tables}>
        <Card title={ui.obs.recent_errors}>
          <DataTable label={ui.obs.recent_errors} rows={data.recent_errors.map(row => ({ ...row, id: row.trace_id }))} empty={<p className={styles.none}>{ui.obs.no_errors}</p>} searchable={false} pageSize={5} rowHref={row => `/observability/traces/${row.trace_id}`}
            columns={[{ key: 'started_at', label: ui.obs.col_time, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> }, { key: 'trace_id', label: ui.obs.col_trace, mono: true }, { key: 'error_summary', label: ui.obs.col_summary }]} />
        </Card>
        <Card title={ui.obs.slowest}>
          <DataTable label={ui.obs.slowest} rows={data.slowest_turns.map(row => ({ ...row, id: row.trace_id }))} searchable={false} pageSize={5} rowHref={row => `/observability/traces/${row.trace_id}`}
            columns={[{ key: 'started_at', label: ui.obs.col_time, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> }, { key: 'duration_ms', label: ui.obs.col_duration, align: 'right', render: row => ms(row.duration_ms) },
              { key: 'status', label: ui.obs.col_status, render: row => <StatusPill status={row.status} /> }, { key: 'user_message', label: ui.obs.col_message, render: row => short(row.user_message, 70) }]} />
        </Card>
      </div>
    </div>;
  }}</Boundary>;
}
