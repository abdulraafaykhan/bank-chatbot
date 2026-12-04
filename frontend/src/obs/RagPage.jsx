import { useMemo, useState } from 'react';
import { Link } from 'react-router';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip as ChartTip, XAxis, YAxis } from 'recharts';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { BarList } from '../components/BarList.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { ErrorState, Skeleton } from '../components/Feedback.jsx';
import { passage } from '../text.js';
import { ms, num, percent, score, short, time } from './format.js';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { useObs, useObsDetail, useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

const axis = { tick: { fill: 'var(--chart-axis)', fontSize: 12 }, stroke: 'var(--chart-grid)' };

/** The passages behind one search: every hit with its vector and keyword score, rank and whether it was sent to the model. */
function SearchPanel({ search, titles, onClose }) {
  const query = useObsDetail(`/traces/${search.trace_id}`);
  const { span, text } = useMemo(() => {
    const spans = query.data?.spans || [];
    const items = spans.flatMap(item => item.output?.data?.items || []);
    return { span: spans.find(item => item.span_id === search.span_id), text: Object.fromEntries(items.map(item => [item.chunk_id, passage(item.text)])) };
  }, [query.data, search.span_id]);
  const hits = span?.attrs?.hits || [];
  return <Drawer open title={ui.obs.search_passages} onClose={onClose} width="760px">
    {query.isPending && <Skeleton height={80} />}
    {query.isError && <ErrorState title={ui.obs.load_error} message={query.error.message} onRetry={() => query.refetch()} />}
    {span && <>
      <dl className={styles.facts}>
        <div><dt>{ui.obs.col_query}</dt><dd>{span.attrs.query_used || ui.obs.not_stored}</dd></div>
        <div><dt>{ui.obs.best_score}</dt><dd>{score(span.attrs.best_score)} ({ui.obs.min_score} {span.attrs.min_score})</dd></div>
        <div><dt>{ui.obs.col_duration}</dt><dd>{ms(span.duration_ms)}</dd></div>
      </dl>
      <p><Link to={`/observability/traces/${search.trace_id}?tab=spans&span=${search.span_id}`}>{ui.obs.open_trace}</Link></p>
      <DataTable label={ui.obs.search_passages} searchable={false} pageSize={20} filterKeys={['used']} rows={hits.map(hit => ({ ...hit, id: hit.chunk, used: hit.used ? ui.obs.used : ui.obs.not_used }))}
        columns={[
          { key: 'rrf_rank', label: ui.obs.col_rank, align: 'right' }, { key: 'used', label: ui.obs.col_used, render: row => <Badge tone={row.used === ui.obs.used ? 'success' : 'neutral'}>{row.used}</Badge> },
          { key: 'doc', label: ui.obs.col_doc, render: row => titles[row.doc] || row.doc }, { key: 'vector_score', label: ui.obs.col_vector, align: 'right', render: row => score(row.vector_score) },
          { key: 'keyword_score', label: ui.obs.col_keyword, align: 'right', render: row => score(row.keyword_score) },
          { key: 'chunk', label: ui.obs.col_passage, render: row => (text[row.chunk] ? short(text[row.chunk], 220) : <span className={styles.mono}>{row.chunk}</span>) },
        ]} />
    </>}
  </Drawer>;
}

/**
 * RAG: retrieval latency split, weak and empty rates, score distribution, most and never retrieved documents, searches with no
 * good match, citation stats and rate lookups. A search row opens its passages with scores.
 */
export function RagPage() {
  const { filters } = useObs(), [open, setOpen] = useState(null);
  const query = useObsQuery('/rag');
  return <Boundary query={query} isEmpty={data => !data.retrieval.searches && !data.lookup_rate.exact && !data.never_retrieved.length} emptyTitle={ui.obs.no_searches}>{data => {
    const titles = Object.fromEntries(data.top_docs.map(doc => [doc.doc_id, doc.title || doc.doc_id]));
    const lookups = data.lookup_rate, lookupTotal = Math.max(1, lookups.exact + lookups.asked_dimension + lookups.no_match + lookups.invalid);
    const latency = Object.entries(data.retrieval.latency_ms).map(([step, stats]) => ({ id: step, step, ...stats }));
    const searches = data.recent_searches.map(row => ({ ...row, id: row.span_id, result: row.no_good_match ? ui.obs.weak : row.hits ? ui.obs.good : ui.obs.empty }));
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.searches} value={num(data.retrieval.searches)} />
        <KpiCard label={ui.obs.weak_rate} value={percent(data.retrieval.weak_rate)} tone={data.retrieval.weak_rate ? 'warning' : 'success'} />
        <KpiCard label={ui.obs.empty_rate} value={percent(data.retrieval.empty_rate)} />
        <KpiCard label={ui.obs.citations_used} value={num(data.citations.used)} hint={`${data.citations.invalid} ${ui.obs.invalid}`} tone={data.citations.invalid ? 'danger' : 'neutral'} />
      </div>
      <div className={styles.two}>
        <Card title={ui.obs.score_title}>
          <div className={styles.chart}><ResponsiveContainer width="100%" height="100%" minWidth={0}>
            <BarChart data={data.score_distribution.map(bin => ({ ...bin, label: `${bin.lo.toFixed(1)}–${bin.hi.toFixed(1)}` }))}>
              <CartesianGrid stroke="var(--chart-grid)" vertical={false} /><XAxis dataKey="label" {...axis} /><YAxis {...axis} allowDecimals={false} width={40} />
              <ChartTip contentStyle={{ background: 'var(--color-surface-raised)', border: '1px solid var(--color-border)' }} /><Bar dataKey="count" name={ui.obs.searches} fill="var(--data-3)" />
            </BarChart></ResponsiveContainer></div>
        </Card>
        <Card title={ui.obs.latency_split}>
          <DataTable label={ui.obs.latency_split} searchable={false} rows={latency} columns={[{ key: 'step', label: ui.obs.col_step }, { key: 'p50', label: 'p50', align: 'right', render: row => ms(row.p50) }, { key: 'p95', label: 'p95', align: 'right', render: row => ms(row.p95) }, { key: 'p99', label: 'p99', align: 'right', render: row => ms(row.p99) }]} />
        </Card>
      </div>
      <Block title={ui.obs.searches_table} note={ui.obs.searches_note}>
        <DataTable label={ui.obs.searches_table} filterKeys={['result']} empty={<p className={styles.hint}>{ui.obs.no_searches}</p>} rows={searches} defaultSort={{ key: 'at', direction: -1 }}
          rowHref={row => `/observability/traces/${row.trace_id}?tab=spans&span=${row.span_id}`}
          columns={[
            { key: 'at', label: ui.obs.col_time, render: row => <>{time(row.at)} <DemoBadge show={row.seeded} /></> },
            { key: 'query', label: ui.obs.col_query, render: row => row.query || ui.obs.not_stored },
            { key: 'result', label: ui.obs.col_result, render: row => <Badge tone={row.no_good_match ? 'warning' : 'success'}>{row.result}</Badge> },
            { key: 'best_score', label: ui.obs.best_score, align: 'right', render: row => score(row.best_score) }, { key: 'hits', label: ui.obs.col_hits, align: 'right' },
            { key: 'duration_ms', label: ui.obs.col_duration, align: 'right', render: row => ms(row.duration_ms) },
            { key: 'passages', label: ui.obs.col_passages, render: row => <button type="button" className={styles.linkButton} onClick={event => { event.stopPropagation(); setOpen(row); }}>{ui.obs.show_passages}</button> },
          ]} />
      </Block>
      <div className={styles.two}>
        <Block title={ui.obs.top_docs}>
          <DataTable label={ui.obs.top_docs} empty={<p className={styles.hint}>{ui.obs.none}</p>} rows={data.top_docs.map(doc => ({ ...doc, id: doc.doc_id }))}
            columns={[{ key: 'title', label: ui.obs.col_doc, render: row => row.title || row.doc_id }, { key: 'retrieved', label: ui.obs.col_retrieved, align: 'right' }, { key: 'used', label: ui.obs.col_used, align: 'right' }]} />
        </Block>
        <Block title={ui.obs.never_retrieved} note={ui.obs.never_note}>
          <DataTable label={ui.obs.never_retrieved} empty={<p className={styles.hint}>{ui.obs.none}</p>} rows={data.never_retrieved.map(doc => ({ ...doc, id: doc.doc_id }))}
            columns={[{ key: 'title', label: ui.obs.col_doc, render: row => row.title || row.doc_id }, { key: 'doc_id', label: ui.obs.col_id, mono: true }]} />
        </Block>
      </div>
      <div className={styles.two}>
        <Card title={ui.obs.lookup_title}><BarList mono={false} label={ui.obs.lookup_title} items={[
          { label: ui.obs.lookup_exact, value: String(lookups.exact), share: lookups.exact / lookupTotal }, { label: ui.obs.lookup_asked, value: String(lookups.asked_dimension), share: lookups.asked_dimension / lookupTotal },
          { label: ui.obs.lookup_none, value: String(lookups.no_match), share: lookups.no_match / lookupTotal, tone: 'warning' }, { label: ui.obs.lookup_invalid, value: String(lookups.invalid), share: lookups.invalid / lookupTotal, tone: 'danger' }]} /></Card>
        <Card title={ui.obs.citations_title}>
          <dl className={styles.facts}>
            <div><dt>{ui.obs.citations_used}</dt><dd>{num(data.citations.used)}</dd></div><div><dt>{ui.obs.valid}</dt><dd>{num(data.citations.valid)}</dd></div>
            <div><dt>{ui.obs.invalid}</dt><dd>{num(data.citations.invalid)}</dd></div><div><dt>{ui.obs.traces_invalid}</dt><dd>{num(data.citations.traces_with_invalid)}</dd></div>
          </dl>
          {data.citations.traces_with_invalid > 0 && <Link to={filters.link('errors')}>{ui.obs.investigate}</Link>}
        </Card>
      </div>
      {open && <SearchPanel search={open} titles={titles} onClose={() => setOpen(null)} />}
    </div>;
  }}</Boundary>;
}
