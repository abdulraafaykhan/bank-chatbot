import { ArrowRight } from 'lucide-react';
import { useSearchParams } from 'react-router';
import { Badge } from '../components/Badge.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Tabs } from '../components/Tabs.jsx';
import { time } from './format.js';
import { Compare } from './EvalCompare.jsx';
import { JudgePanel } from './EvalJudge.jsx';
import { OcrTab } from './EvalOcr.jsx';
import { Change } from './EvalParts.jsx';
import { RunDetail } from './EvalRun.jsx';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { ev, rate, scopeLabel, usd } from './evalFormat.js';
import { useEvalQuery, useObs } from './obsState.js';
import styles from './EvaluationPage.module.css';

/** Every run, newest first, with its pass rate and the change against the previous run of the same scope. A row selects the run. */
function RunList({ runs, selected }) {
  const { filters } = useObs();
  return <Block title={ev.runs} note={ev.runs_note}>
    <DataTable label={ev.runs} searchable={false} pageSize={8} rows={runs.map(run => ({ ...run, id: run.run_id }))} rowHref={run => filters.link('evaluation', { run: run.run_id, tab: '' })} defaultSort={{ key: 'started_at', direction: -1 }}
      columns={[
        { key: 'run_id', label: ev.col_run, mono: true, render: run => <span className={run.run_id === selected ? styles.selected : undefined}>{run.run_id}</span> },
        { key: 'started_at', label: ev.col_started, render: run => <>{time(run.started_at)} <DemoBadge show={run.seeded} /></> },
        { key: 'scope', label: ev.col_scope, filterValue: run => scopeLabel(run.scope), render: run => scopeLabel(run.scope) },
        { key: 'pass_rate', label: ev.col_pass, align: 'right', render: run => (run.cases ? `${rate(run.pass_rate)} (${run.passed}/${run.cases})` : '\u2013') },
        { key: 'pass_rate_change', label: ev.col_change, align: 'right', sortValue: run => run.pass_rate_change ?? -9, render: run => <Change value={run.pass_rate_change} /> },
        { key: 'needs_review', label: ev.col_review, align: 'right' },
        { key: 'spend', label: ev.col_spend, align: 'right', sortValue: run => run.spend.total_usd, render: run => usd(run.spend.total_usd) },
        { key: 'cut_short', label: ev.col_notes, render: run => (run.cut_short ? <Badge tone="warning">{ev.cut_badge}</Badge> : '\u2013') },
      ]} />
  </Block>;
}

function RunsTab({ selected }) {
  const query = useEvalQuery('/runs', { limit: 100 });
  return <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={ev.empty_title} emptyHint={ev.empty_hint}>{data => {
    const chosen = data.items.find(run => run.run_id === selected) || data.items[0];
    return <div className={styles.page}>
      <RunList runs={data.items} selected={chosen.run_id} />
      <RunDetail key={chosen.run_id} runId={chosen.run_id} />
      <JudgePanel key={`judge-${chosen.run_id}`} runId={chosen.run_id} />
      <Compare key={`compare-${chosen.run_id}`} runs={data.items} selected={chosen.run_id} />
    </div>;
  }}</Boundary>;
}

/** The Evaluation page: how the assistant scored on the fixed case set (runs) and on the OCR gold set (OCR). Read-only; runs start from the command line. */
export function EvaluationPage() {
  const [params, setParams] = useSearchParams();
  const tab = params.get('tab') === 'ocr' ? 'ocr' : 'runs';
  const select = id => setParams(old => { const next = new URLSearchParams(old); (id === 'ocr' ? next.set('tab', 'ocr') : next.delete('tab')); return next; }, { replace: true });
  return <Tabs label={ev.tabs} active={tab} onChange={select} tabs={[
    { id: 'runs', label: ev.tab_runs, content: <RunsTab selected={params.get('run') || ''} /> },
    { id: 'ocr', label: ev.tab_ocr, content: <OcrTab selected={params.get('ocr') || ''} /> },
  ]} />;
}
