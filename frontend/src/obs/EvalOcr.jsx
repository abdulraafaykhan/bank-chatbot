import { Inbox } from 'lucide-react';
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip as ChartTip, XAxis, YAxis } from 'recharts';
import { Badge } from '../components/Badge.jsx';
import { KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Notice } from '../components/Feedback.jsx';
import { time } from './format.js';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { bucketColour, bucketKeys, ev, fill, rate } from './evalFormat.js';
import { useEvalQuery, useObs } from './obsState.js';
import styles from './EvaluationPage.module.css';

const axis = { tick: { fill: 'var(--chart-axis)', fontSize: 12 }, stroke: 'var(--chart-grid)' };
const tip = { background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)', color: 'var(--color-text)' };
const modeLabel = name => (name === 'Cascade' ? ev.mode_cascade : ev.mode_ocr_only);
const two = value => (value == null ? '\u2013' : Number(value).toFixed(2));

/** Fields per bucket for each kind of degraded image, stacked, with a table of the same counts below it so nothing relies on colour. */
function BucketChart({ mode, found }) {
  // One bar per kind of degraded image; the overall counts are in the table below (an overall bar would dwarf the others).
  const rows = Object.entries(found.by_degradation).map(([name, row]) => ({ name, ...row.buckets }));
  return <div>
    <h3 className={styles.modeTitle}>{modeLabel(mode)}</h3>
    <div className={styles.chart} role="img" aria-label={fill(ev.chart_label, { mode: modeLabel(mode) })}>
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <BarChart data={rows} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid stroke="var(--chart-grid)" vertical={false} />
          <XAxis dataKey="name" {...axis} /><YAxis {...axis} width={40} allowDecimals={false} />
          <ChartTip contentStyle={tip} />
          {bucketKeys.map(key => <Bar key={key} dataKey={key} name={ev[`bucket_${key}`]} stackId="fields" fill={bucketColour[key]} />)}
        </BarChart>
      </ResponsiveContainer>
    </div>
    <ul className={styles.legend}>{bucketKeys.map(key => <li key={key}><span className={styles.swatch} style={{ background: bucketColour[key] }} aria-hidden="true" />{ev[`bucket_${key}`]}</li>)}</ul>
  </div>;
}

function ModeTiles({ mode, found }) {
  const overall = found.overall;
  return <div>
    <h3 className={styles.modeTitle}>{modeLabel(mode)}</h3>
    <div className={styles.tiles}>
      <KpiCard label={ev.ocr_tile_accuracy} value={rate(overall.accuracy)} hint={fill(ev.ocr_tile_accuracy_hint, { fields: overall.fields, images: found.images })} />
      <KpiCard label={ev.ocr_tile_precision} value={rate(overall.flag_precision)} hint={ev.ocr_tile_precision_hint} />
      <KpiCard label={ev.ocr_tile_recall} value={rate(overall.flag_recall)} hint={ev.ocr_tile_recall_hint} />
      <KpiCard label={ev.ocr_tile_silent} value={overall.silent_wrong} tone={overall.silent_wrong ? 'danger' : 'success'} hint={ev.ocr_tile_silent_hint} />
      <KpiCard label={ev.ocr_tile_cer} value={two(overall.name_cer)} hint={ev.ocr_tile_cer_hint} />
      <KpiCard label={ev.ocr_tile_amount} value={rate(overall.amount_exact)} hint={ev.ocr_tile_amount_hint} />
    </div>
  </div>;
}

/** OCR-only and cascade next to each other for every kind of degradation. */
function SideBySide({ modes }) {
  const names = Object.keys(modes);
  const degradations = [...new Set(names.flatMap(name => Object.keys(modes[name].by_degradation)))];
  const rows = [...degradations, ev.all].map(name => ({ id: name, name, ...Object.fromEntries(names.map(mode => {
    const row = name === ev.all ? { ...modes[mode].overall, images: modes[mode].images } : modes[mode].by_degradation[name];
    return [mode, row];
  })) }));
  const columns = [{ key: 'name', label: ev.degradation }, ...names.flatMap(mode => [
    ['accuracy', ev.col_accuracy, row => rate(row.accuracy)], ['caught', ev.col_caught, row => row.buckets.wrong_caught], ['silent', ev.col_silent, row => row.buckets.wrong_silent],
    ['missing', ev.bucket_missing, row => row.buckets.missing], ['cer', ev.col_cer, row => two(row.name_cer)], ['amount', ev.col_amount, row => rate(row.amount_exact)],
    ['precision', ev.col_precision, row => rate(row.flag_precision)], ['recall', ev.col_recall, row => rate(row.flag_recall)],
  ].map(([key, label, get]) => ({ key: `${mode}-${key}`, label: `${modeLabel(mode)}: ${label}`, align: 'right', render: row => (row[mode] ? get(row[mode]) : '\u2013'), sortValue: row => (row[mode] ? Number(get(row[mode]).toString().replace('%', '')) || 0 : -1) })))];
  return <DataTable label={ev.side_by_side} searchable={false} pageSize={10} rows={rows} columns={columns} />;
}

function OcrDetail({ runId }) {
  const query = useEvalQuery(`/ocr/${runId}`);
  return <Boundary query={query}>{data => {
    const { modes, cut_short: cut } = data;
    return <>
      {cut && <Notice tone="warning">{fill(ev.ocr_cut, { n: cut.skipped_images, before: cut.vlm_before, after: cut.vlm_after })}</Notice>}
      <Block title={`${ev.tab_ocr}: ${data.run.run_id}`}>
        <div className={styles.two}>{Object.entries(modes).map(([mode, found]) => <ModeTiles key={mode} mode={mode} found={found} />)}</div>
      </Block>
      <Block title={ev.buckets} note={ev.buckets_note}>
        <div className={styles.two}>{Object.entries(modes).map(([mode, found]) => <BucketChart key={mode} mode={mode} found={found} />)}</div>
      </Block>
      <Block title={ev.side_by_side}><SideBySide modes={modes} /></Block>
      <Block title={ev.silent_examples} note={fill(ev.silent_more, { shown: data.silent_examples.length, total: data.silent_total })}>
        <DataTable label={ev.silent_examples} pageSize={10} rows={data.silent_examples.map((row, index) => ({ ...row, id: index }))} filterKeys={['mode', 'degradation', 'field']} empty={<p className={styles.hint}>{ev.none}</p>}
          columns={[{ key: 'mode', label: ev.col_mode, render: row => modeLabel(row.mode === 'cascade' ? 'Cascade' : 'OCR-only') }, { key: 'image', label: ev.col_image, mono: true }, { key: 'degradation', label: ev.degradation },
            { key: 'field', label: ev.col_field }, { key: 'truth', label: ev.col_truth, mono: true }, { key: 'value', label: ev.col_read, mono: true, render: row => row.value ?? '\u2013' }]} />
      </Block>
    </>;
  }}</Boundary>;
}

/** The OCR gold-set runs and the selected one. */
export function OcrTab({ selected, onSelect }) {
  const { filters } = useObs();
  const query = useEvalQuery('/ocr');
  return <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={ev.ocr_empty_title} emptyHint={ev.ocr_empty_hint}>{data => {
    const chosen = data.items.find(run => run.run_id === selected) || data.items[0];
    return <div className={styles.page}>
      <Block title={ev.ocr_runs} note={ev.ocr_note}>
        <DataTable label={ev.ocr_runs} searchable={false} pageSize={8} rows={data.items.map(run => ({ ...run, id: run.run_id }))} rowHref={run => filters.link('evaluation', { tab: 'ocr', ocr: run.run_id })} defaultSort={{ key: 'started_at', direction: -1 }}
          columns={[
            { key: 'run_id', label: ev.col_run, mono: true, render: run => <span className={run.run_id === chosen.run_id ? styles.selected : undefined}>{run.run_id}</span> },
            { key: 'started_at', label: ev.col_started, render: run => <>{time(run.started_at)} <DemoBadge show={run.seeded} /></> },
            { key: 'mode', label: ev.col_mode, render: run => (run.mode === 'cascade' ? ev.mode_cascade : ev.mode_ocr_only) },
            ...['OCR-only', 'Cascade'].flatMap(mode => [
              { key: `${mode}-images`, label: `${modeLabel(mode)}: ${ev.col_images}`, align: 'right', render: run => run.modes[mode]?.images ?? '\u2013', sortValue: run => run.modes[mode]?.images ?? -1 },
              { key: `${mode}-accuracy`, label: `${modeLabel(mode)}: ${ev.col_accuracy}`, align: 'right', render: run => rate(run.modes[mode]?.accuracy), sortValue: run => run.modes[mode]?.accuracy ?? -1 },
              { key: `${mode}-silent`, label: `${modeLabel(mode)}: ${ev.col_silent}`, align: 'right', render: run => run.modes[mode]?.silent_wrong ?? '\u2013', sortValue: run => run.modes[mode]?.silent_wrong ?? -1 },
            ]),
            { key: 'cut_short', label: ev.col_notes, render: run => (run.cut_short ? <Badge tone="warning">{ev.cut_badge}</Badge> : '\u2013') },
          ]} />
      </Block>
      <OcrDetail key={chosen.run_id} runId={chosen.run_id} />
    </div>;
  }}</Boundary>;
}
