import { DataTable } from '../components/DataTable.jsx';
import { KpiCard } from '../components/Card.jsx';
import { Block, Boundary } from './PageState.jsx';
import { ev, fill, rate, usd } from './evalFormat.js';
import { useEvalQuery } from './obsState.js';
import styles from './EvaluationPage.module.css';

/** Where Jev and plain code were both asked, how often they agreed; what was doubtful or not judged; what the judge cost. */
export function JudgePanel({ runId }) {
  const query = useEvalQuery(`/runs/${runId}/judge`);
  return <Boundary query={query}>{data => {
    const { agreement, pairs, review, not_judged: skipped, calls, spend, kappa } = data;
    const reasons = Object.entries(skipped.by_reason).map(([reason, count]) => `${reason}: ${count}`).join(', ');
    return <Block title={ev.judge} note={ev.judge_note}>
      <div className={styles.tiles}>
        <KpiCard label={ev.judge_agreement} value={rate(agreement.value)} hint={fill(ev.judge_agreement_hint, { n: agreement.n })} />
        <KpiCard label={ev.judge_review} value={review.judgments} tone={review.judgments ? 'warning' : 'neutral'} hint={fill(ev.judge_review_hint, { cases: review.cases.length, threshold: review.threshold ?? '\u2013' })} />
        <KpiCard label={ev.judge_not_judged} value={skipped.total} tone={skipped.total ? 'warning' : 'neutral'} hint={reasons || ev.judge_not_judged_hint} />
        <KpiCard label={ev.judge_spend} value={usd(spend.jev_usd)} hint={spend.budget_usd ? fill(ev.judge_spend_hint, { share: rate(spend.budget_share), budget: usd(spend.budget_usd) }) : undefined} />
        <KpiCard label={ev.judge_calls} value={calls.total} hint={fill(ev.judge_calls_hint, { cached: calls.cached })} />
        <KpiCard label={ev.judge_kappa} value={kappa ? kappa.kappa.toFixed(2) : ev.judge_kappa_none} hint={kappa ? fill(ev.judge_kappa_hint, { n: kappa.n }) : ev.judge_kappa_help} />
      </div>
      <h3 className={styles.modeTitle}>{ev.pairs}</h3>
      <DataTable label={ev.pairs} searchable={false} pageSize={10} rows={Object.entries(pairs).map(([name, item]) => ({ id: name, name, ...item }))} empty={<p className={styles.hint}>{ev.no_data}</p>}
        columns={[{ key: 'name', label: ev.col_pair, render: row => ev[`pair_${row.name}`] || row.name }, { key: 'value', label: ev.col_agree, align: 'right', render: row => rate(row.value) }, { key: 'n', label: ev.col_n, align: 'right' }]} />
    </Block>;
  }}</Boundary>;
}
