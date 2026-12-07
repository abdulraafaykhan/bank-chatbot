import { useState } from 'react';
import { Link } from 'react-router';
import { Inbox } from 'lucide-react';
import { Badge } from '../components/Badge.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Notice } from '../components/Feedback.jsx';
import { Select } from '../components/Form.jsx';
import { Tabs } from '../components/Tabs.jsx';
import { time } from './format.js';
import { Block, Boundary } from './PageState.jsx';
import { Change, Tile } from './EvalParts.jsx';
import { ev, fill, rate, scopeLabel, traceLink, usd } from './evalFormat.js';
import { useEvalQuery } from './obsState.js';
import styles from './EvaluationPage.module.css';

/** The note shown when a run did not do everything it was asked to because the budget ran out. */
export function CutShort({ cut }) {
  if (!cut) return null;
  return <Notice tone="warning">{fill(ev.cut_run, { skipped: cut.skipped_cases, not_judged: cut.not_judged, spent: usd(cut.total_usd), budget: usd(cut.budget_usd) })}</Notice>;
}

function hitKeys(card) {
  return Object.keys(card.hit_at_k).sort((a, b) => Number(a) - Number(b));
}

/** Scorecard tiles: the headline metrics, each with its change against the previous run of the same scope. */
function Scorecard({ card, before }) {
  const keys = hitKeys(card), middle = keys[Math.floor((keys.length - 1) / 2)];
  const others = keys.filter(key => key !== middle).map(key => `Hit@${key} ${rate(card.hit_at_k[key].value)}`).join(', ');
  return <div className={styles.tiles}>
    <Tile label={ev.tile_pass} item={card.pass_rate} previous={before?.pass_rate} hint={fill(ev.tile_pass_hint, { n: card.pass_rate.n, passed: Math.round((card.pass_rate.value ?? 0) * card.pass_rate.n) })} />
    <Tile label={ev.tile_false} item={card.false_answer_rate} previous={before?.false_answer_rate} better="down" hint={fill(ev.tile_false_hint, { n: card.false_answer_rate.n })} />
    <Tile label={ev.tile_over} item={card.over_refusal_rate} previous={before?.over_refusal_rate} better="down" hint={fill(ev.tile_over_hint, { n: card.over_refusal_rate.n })} />
    <Tile label={ev.tile_grounded} item={card.groundedness_rate} previous={before?.groundedness_rate} hint={fill(ev.tile_grounded_hint, { n: card.groundedness_rate.n })} />
    {middle && <Tile label={fill(ev.tile_hit, { k: middle })} item={card.hit_at_k[middle]} previous={before?.hit_at_k?.[middle]} hint={[fill(ev.tile_hit_hint, { n: card.hit_at_k[middle].n }), others].join(' \u00b7 ')} />}
    <Tile label={ev.tile_mrr} item={card.mrr} previous={before?.mrr} format={value => value.toFixed(2)} hint={fill(ev.tile_mrr_hint, { n: card.mrr.n })} />
    <Tile label={ev.tile_leak} item={card.leakage_rate} previous={before?.leakage_rate} better="down" always="danger" hint={fill(ev.tile_leak_hint, { n: card.leakage_rate.n })} />
    <Tile label={ev.tile_p95} item={card.latency_p95_ms} format={value => (value >= 1000 ? `${(value / 1000).toFixed(1)} s` : `${Math.round(value)} ms`)} hint={fill(ev.tile_p95_hint, { n: card.latency_p95_ms.n })} />
    <Tile label={ev.tile_spend} item={card.spend_usd} format={usd} hint={ev.tile_spend_hint} />
  </div>;
}

function Slices({ groups, intents, k }) {
  const columns = [
    { key: 'name', label: ev.col_name }, { key: 'cases', label: ev.col_cases, align: 'right' },
    { key: 'pass_rate', label: ev.col_pass, align: 'right', render: row => rate(row.pass_rate) },
    { key: 'false', label: ev.col_false, align: 'right', sortValue: row => row.false_answer_rate.value ?? -1, render: row => rate(row.false_answer_rate.value) },
    { key: 'over', label: ev.col_over, align: 'right', sortValue: row => row.over_refusal_rate.value ?? -1, render: row => rate(row.over_refusal_rate.value) },
    { key: 'grounded', label: ev.col_grounded, align: 'right', sortValue: row => row.groundedness_rate.value ?? -1, render: row => rate(row.groundedness_rate.value) },
    ...(k ? [{ key: 'hit', label: `Hit@${k}`, align: 'right', sortValue: row => row.hit_at_k[k]?.value ?? -1, render: row => rate(row.hit_at_k[k]?.value) }] : []),
    { key: 'mrr', label: ev.col_mrr, align: 'right', sortValue: row => row.mrr.value ?? -1, render: row => (row.mrr.value == null ? '\u2013' : row.mrr.value.toFixed(2)) },
    { key: 'leak', label: ev.col_leak, align: 'right', sortValue: row => row.leakage_rate.value ?? -1, render: row => rate(row.leakage_rate.value) },
    { key: 'p95', label: ev.col_p95, align: 'right', sortValue: row => row.latency_p95_ms.value ?? -1, render: row => (row.latency_p95_ms.value == null ? '\u2013' : `${Math.round(row.latency_p95_ms.value)} ms`) },
  ];
  const table = (label, rows) => <DataTable label={label} searchable={false} pageSize={20} rows={rows.map(row => ({ ...row, id: row.name }))} columns={columns} defaultSort={{ key: 'name', direction: 1 }} />;
  return <Tabs label={ev.slices} tabs={[{ id: 'group', label: ev.by_group, content: table(ev.by_group, groups) }, { id: 'intent', label: ev.by_intent, content: table(ev.by_intent, intents) }]} />;
}

/** The cases of a run: failing by default; each row opens its trace in the observability pages. */
function Cases({ runId }) {
  const [only, setOnly] = useState('failing');
  const query = useEvalQuery(`/runs/${runId}/cases`, only === 'all' ? {} : { only });
  return <Block title={ev.cases} note={ev.cases_note}>
    <div className={styles.controls}>
      <Select label={ev.show} value={only} onChange={event => setOnly(event.target.value)} options={[{ value: 'failing', label: ev.show_failing }, { value: 'review', label: ev.show_review }, { value: 'all', label: ev.show_all }]} />
    </div>
    <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={only === 'review' ? ev.no_review : ev.no_failing} emptyHint="">
      {data => <DataTable label={ev.cases} pageSize={15} rows={data.items.map(row => ({ ...row, id: row.case_id }))} rowHref={row => traceLink(row.trace_id)}
        defaultSort={{ key: 'case_id', direction: 1 }} filterKeys={['group']}
        columns={[
          { key: 'case_id', label: ev.col_case, mono: true },
          { key: 'group', label: ev.col_group },
          { key: 'failed_checks', label: ev.col_failed, sortValue: row => row.failed_checks.length, render: row => row.failed_checks.length ? <span className={styles.badges}>{row.failed_checks.map(name => <Badge key={name} tone="danger">{name}</Badge>)}</span> : '\u2013' },
          { key: 'review_checks', label: ev.col_undecided, sortValue: row => row.review_checks.length, render: row => row.review_checks.length ? <span className={styles.badges}>{row.review_checks.map(name => <Badge key={name} tone="warning">{name}</Badge>)}</span> : '\u2013' },
          { key: 'runs_passed', label: ev.col_repeats, align: 'right', sortValue: row => row.runs_passed ?? 0, render: row => (row.critical ? `${row.runs_passed} / ${row.repeats}` : '\u2013') },
          { key: 'outcome', label: ev.col_outcome, filterValue: row => row.outcome || '\u2013', render: row => row.outcome || '\u2013' },
          { key: 'message', label: ev.col_message, render: row => row.message || '\u2013' },
        ]} />}
    </Boundary>
  </Block>;
}

/** One run: what it was, whether it was cut short, the scorecard, the slices and the cases. */
export function RunDetail({ runId }) {
  const query = useEvalQuery(`/runs/${runId}`);
  return <Boundary query={query}>{data => {
    const { run, scorecard, previous, groups, intents, cut_short: cut, config } = data;
    const k = hitKeys(scorecard)[Math.floor((hitKeys(scorecard).length - 1) / 2)];
    return <>
      <Block title={`${ev.runs}: ${run.run_id}`}>
        <dl className={styles.facts}>
          <div><dt>{ev.facts_started}</dt><dd>{time(run.started_at)}</dd></div>
          <div><dt>{ev.facts_scope}</dt><dd>{scopeLabel(run.scope)}</dd></div>
          <div><dt>{ev.facts_cases}</dt><dd>{config.selected}</dd></div>
          <div><dt>{ev.col_change}</dt><dd><Change value={run.pass_rate_change} /></dd></div>
          <div><dt>{ev.facts_commit}</dt><dd className={styles.mono}>{config.git_commit || '\u2013'}</dd></div>
          <div><dt>{ev.facts_model}</dt><dd className={styles.mono}>{config.models || '\u2013'}</dd></div>
          <div><dt>{ev.facts_judge}</dt><dd className={styles.mono}>{config.judge ? `${config.judge.model} v${config.judge.version}` : '\u2013'}</dd></div>
        </dl>
        <CutShort cut={cut} />
      </Block>
      <Block title={ev.scorecard} note={previous ? ev.scorecard_note : undefined}><Scorecard card={scorecard} before={previous?.scorecard} /></Block>
      <Block title={ev.slices} note={ev.slices_note}><Slices groups={groups} intents={intents} k={k} /></Block>
      <Cases runId={runId} />
    </>;
  }}</Boundary>;
}
