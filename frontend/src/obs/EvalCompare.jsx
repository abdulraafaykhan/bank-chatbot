import { useState } from 'react';
import { Badge } from '../components/Badge.jsx';
import { KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { EmptyState, Notice } from '../components/Feedback.jsx';
import { Select } from '../components/Form.jsx';
import { Inbox } from 'lucide-react';
import { time } from './format.js';
import { Block, Boundary } from './PageState.jsx';
import { ev, scopeLabel, traceLink } from './evalFormat.js';
import { useEvalQuery } from './obsState.js';
import styles from './EvaluationPage.module.css';

const show = value => (value == null ? '\u2013' : Number.isInteger(value) ? String(value) : Number(value).toFixed(3));

function CaseTable({ label, rows, failed }) {
  return <DataTable label={label} searchable={false} pageSize={10} rows={rows.map(row => ({ ...row, id: row.case }))} rowHref={row => traceLink(row.trace_id)} empty={<p className={styles.hint}>{ev.none}</p>}
    columns={[
      { key: 'case', label: ev.col_case, mono: true }, { key: 'group', label: ev.col_group, render: row => row.group || '\u2013' },
      ...(failed ? [{ key: 'failed', label: ev.col_failed, render: row => (row.failed?.length ? <span className={styles.badges}>{row.failed.map(name => <Badge key={name} tone="danger">{name}</Badge>)}</span> : '\u2013') }] : []),
    ]} />;
}

function Result({ a, b }) {
  const query = useEvalQuery('/diff', { a, b });
  return <Boundary query={query}>{data => <>
    {!data.same_scope && <Notice tone="info">{ev.different_scope}</Notice>}
    <div className={styles.tiles}>
      <KpiCard label={ev.newly_failing} value={data.newly_failing.length} tone={data.newly_failing.length ? 'danger' : 'neutral'} />
      <KpiCard label={ev.newly_passing} value={data.newly_passing.length} tone={data.newly_passing.length ? 'success' : 'neutral'} />
      <KpiCard label={ev.only_a} value={data.only_in_a.length} hint={data.only_in_a.join(', ') || undefined} />
      <KpiCard label={ev.only_b} value={data.only_in_b.length} hint={data.only_in_b.join(', ') || undefined} />
    </div>
    <div className={styles.two}>
      <div><h3 className={styles.modeTitle}>{ev.newly_failing}</h3><CaseTable label={ev.newly_failing} rows={data.newly_failing} failed /></div>
      <div><h3 className={styles.modeTitle}>{ev.newly_passing}</h3><CaseTable label={ev.newly_passing} rows={data.newly_passing} /></div>
    </div>
    <h3 className={styles.modeTitle}>{ev.metric_changes}</h3>
    {data.metrics.length ? <DataTable label={ev.metric_changes} searchable={false} pageSize={12} rows={data.metrics.map(row => ({ ...row, id: row.metric }))}
      columns={[{ key: 'metric', label: ev.col_metric, mono: true }, { key: 'a', label: ev.col_a, align: 'right', render: row => show(row.a) }, { key: 'b', label: ev.col_b, align: 'right', render: row => show(row.b) },
        { key: 'delta', label: ev.col_delta, align: 'right', sortValue: row => Math.abs(row.delta ?? 0), render: row => (row.delta == null ? '\u2013' : `${row.delta > 0 ? '+' : row.delta < 0 ? '\u2212' : ''}${Math.abs(row.delta)}`) }]} />
      : <p className={styles.hint}>{ev.no_metric_change}</p>}
  </>}</Boundary>;
}

/** Pick two runs; the default is the selected run against the previous run of its scope. */
export function Compare({ runs, selected }) {
  const current = runs.find(run => run.run_id === selected), earlier = current?.previous_run_id || runs.find(run => run.run_id !== selected)?.run_id || '';
  const [pair, setPair] = useState({ a: '', b: '' });
  const a = pair.a || earlier, b = pair.b || selected;
  const options = runs.map(run => ({ value: run.run_id, label: `${run.run_id} (${scopeLabel(run.scope)}, ${time(run.started_at)})` }));
  return <Block title={ev.compare} note={ev.compare_note}>
    <div className={styles.controls}>
      <Select label={ev.run_a} value={a} onChange={event => setPair({ a: event.target.value, b })} options={options} />
      <Select label={ev.run_b} value={b} onChange={event => setPair({ a, b: event.target.value })} options={options} />
    </div>
    {a && b && a !== b ? <Result a={a} b={b} /> : <EmptyState icon={Inbox} title={ev.compare_pick} />}
  </Block>;
}
