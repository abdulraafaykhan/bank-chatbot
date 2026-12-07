import { Link, useSearchParams } from 'react-router';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { ErrorState, Skeleton } from '../components/Feedback.jsx';
import { Input, Select } from '../components/Form.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { DocumentBadges } from './DocumentViewer.jsx';
import { num, score, short, time } from './format.js';
import { Block, Boundary, DemoBadge, LoadMore } from './PageState.jsx';
import { PagePreview, PreviewNotice } from './PreviewParts.jsx';
import { useObs, useObsDetail, useObsPages } from './obsState.js';
import pages from './Pages.module.css';
import styles from './Files.module.css';

/** One retrieved passage: where it sits in the document (page, slide, sheet rows, lines, JSON path), the preview of that place with the passage marked, and the answer sentence that cited it. */
function HitDetail({ hit, search, trace }) {
  const { filters } = useObs();
  const preview = hit.preview, mark = hit.highlight || {};
  const noBoxes = preview?.type === 'pdf' && preview.available && !mark.rects?.length;
  return <div className={styles.viewer} data-testid="retrieval-detail">
    <div className={styles.viewHead}>
      <h3>{hit.document}</h3><Badge tone="info" data-testid="hit-location">{hit.label}</Badge>
      <Badge tone={hit.used ? 'success' : 'neutral'}>{hit.used ? ui.obs.used : ui.obs.not_used}</Badge><Badge tone={hit.cited ? 'success' : 'neutral'}>{hit.cited ? ui.obs.cited : ui.obs.not_cited}</Badge>
      {preview?.unredacted && <Badge tone="warning" title={ui.obs.demo_copy_hint}>{ui.obs.demo_copy}</Badge>}
    </div>
    <dl className={pages.facts}>
      <div><dt>{ui.obs.col_query}</dt><dd>{search.query || ui.obs.not_stored}</dd></div>
      <div><dt>{ui.obs.col_vector}</dt><dd>{score(hit.vector_score)}</dd></div><div><dt>{ui.obs.col_keyword}</dt><dd>{score(hit.keyword_score)}</dd></div><div><dt>{ui.obs.col_rank}</dt><dd>{hit.rrf_rank}</dd></div>
    </dl>
    <div className={styles.viewBody}>
      <div>
        {!preview ? <p className={pages.hint}>{ui.obs.no_preview_row}</p> : !preview.available ? <PreviewNotice error={{ status: 410, reason: preview.state === 'off' ? 'off' : 'expired' }} />
          : <PagePreview previewId={preview.preview_id} kind={preview.kind} alt={ui.obs.preview_alt.replace('{name}', hit.document)} highlight={mark} />}
        {noBoxes && <p className={pages.hint}>{ui.obs.no_highlight}</p>}
      </div>
      <div className={styles.stack}>
        <div><h4 className={styles.sectionTitle}>{ui.obs.ret_chunk}</h4><pre className={styles.chunk} data-testid="chunk-text">{hit.text || ui.obs.not_stored}</pre></div>
        <div><h4 className={styles.sectionTitle}>{ui.obs.ret_sentences}</h4>
          {hit.sentences.length ? <ul className={styles.sentences} data-testid="cited-sentences">{hit.sentences.map((sentence, index) => <li key={index}>{sentence}</li>)}</ul> : <p className={pages.hint}>{ui.obs.ret_not_cited}</p>}</div>
        <p><Link to={`/observability/traces/${trace.trace_id}?tab=spans&span=${search.span_id}`}>{ui.obs.open_trace}</Link>{' · '}<Link to={filters.link('documents', { doc: hit.doc_id })}>{ui.obs.open_document}</Link></p>
      </div>
    </div>
  </div>;
}

function RetrievedDrawer({ traceId, chunkId, onClose }) {
  const query = useObsDetail(`/retrievals/${traceId}`);
  const found = (query.data?.searches || []).flatMap(search => search.hits.map(hit => ({ hit, search }))).find(({ hit }, index) => (chunkId ? hit.chunk_id === chunkId : index === 0));
  return <Drawer open title={ui.obs.ret_drawer_title} width="1100px" onClose={onClose}>
    {query.isPending && <Skeleton height={240} />}
    {query.isError && <ErrorState title={ui.obs.load_error} message={query.error.message} onRetry={() => query.refetch()} />}
    {query.data && (found ? <HitDetail hit={found.hit} search={found.search} trace={query.data.trace} /> : <p className={pages.hint}>{ui.obs.ret_gone}</p>)}
  </Drawer>;
}

/**
 * Retrieved documents: every chunk the search found (document, exact location, scores, whether the model got it and whether the answer cited it), with filters by
 * document, location and cited, the most retrieved documents and pages, and the documents never retrieved. A row opens the preview of that exact place.
 */
export function RetrievedPage() {
  const { filters } = useObs(), [params, setParams] = useSearchParams();
  const document = params.get('document') || '', location = params.get('location') || '', cited = params.get('cited') || '';
  const trace = params.get('trace') || '', chunk = params.get('chunk') || '';
  const query = useObsPages('/retrievals', { document, location, cited });
  const update = updates => setParams(old => { const next = new URLSearchParams(old); for (const [key, value] of Object.entries(updates)) (value ? next.set(key, value) : next.delete(key)); return next; }, { replace: true });
  const keep = row => { const next = new URLSearchParams(params); next.set('trace', row.trace_id); next.set('chunk', row.chunk_id); return `/observability/retrieved?${next}`; };
  return <div className={pages.page}>
    <div className={pages.filterRow} role="group" aria-label={ui.obs.filters}>
      <Input label={ui.obs.filter_document} value={document} onChange={event => update({ document: event.target.value })} />
      <Input label={ui.obs.filter_location} value={location} onChange={event => update({ location: event.target.value })} />
      <Select label={ui.obs.filter_cited} value={cited} onChange={event => update({ cited: event.target.value })} options={[{ value: '', label: ui.obs.cited_any }, { value: 'true', label: ui.obs.cited }, { value: 'false', label: ui.obs.not_cited }]} />
    </div>
    <Boundary query={query} isEmpty={data => !data.items.length && !document && !location && !cited && !data.cards.never_retrieved.length} emptyTitle={ui.obs.no_retrievals}>{data => {
      const { cards } = data;
      return <>
        <div className={pages.kpis}>
          <KpiCard label={ui.obs.ret_total} value={num(data.total)} /><KpiCard label={ui.obs.ret_cited} value={num(cards.top_documents.reduce((sum, entry) => sum + entry.cited, 0))} />
          <KpiCard label={ui.obs.never_retrieved} value={num(cards.never_retrieved.length)} tone={cards.never_retrieved.length ? 'warning' : 'success'} />
        </div>
        <div className={styles.cards}>
          <Card title={ui.obs.top_docs}><ul className={styles.pageList}>{cards.top_documents.length ? cards.top_documents.map(entry => <li key={entry.doc_id}><button type="button" className={pages.linkButton} onClick={() => update({ document: entry.document })}>{entry.document}</button><span>{entry.retrieved} / {entry.cited} {ui.obs.cited}</span></li>) : <li className={pages.hint}>{ui.obs.none}</li>}</ul></Card>
          <Card title={ui.obs.top_pages}><ul className={styles.pageList}>{cards.top_pages.length ? cards.top_pages.map(entry => <li key={`${entry.doc_id}-${entry.label}`}><span>{entry.document} · {entry.label}</span><span>{entry.retrieved}</span></li>) : <li className={pages.hint}>{ui.obs.none}</li>}</ul></Card>
          <Card title={ui.obs.never_retrieved}><ul className={styles.pageList} data-testid="never-retrieved">{cards.never_retrieved.length ? cards.never_retrieved.map(entry => <li key={entry.doc_id}><Link to={filters.link('documents', { doc: entry.doc_id })}>{entry.name}</Link></li>) : <li className={pages.hint}>{ui.obs.none}</li>}</ul></Card>
        </div>
        <Block title={ui.obs.ret_table} note={ui.obs.ret_note}>
          <DataTable label={ui.obs.ret_table} pageSize={15} searchable={false} footer={<LoadMore query={query} />} empty={<p className={pages.hint}>{ui.obs.no_retrievals}</p>} rowHref={keep}
            rows={data.items.map(row => ({ ...row, id: `${row.span_id}-${row.chunk_id}`, scores: `${score(row.vector_score)} / ${score(row.keyword_score)}`, used_label: row.used ? ui.obs.used : ui.obs.not_used }))}
            columns={[
              { key: 'at', label: ui.obs.col_time, render: row => <>{time(row.at)} <DemoBadge show={row.seeded} /></> },
              { key: 'query', label: ui.obs.col_query, render: row => short(row.query, 60) },
              { key: 'document', label: ui.obs.col_doc }, { key: 'label', label: ui.obs.col_location },
              { key: 'scores', label: ui.obs.col_scores, align: 'right' },
              { key: 'used_label', label: ui.obs.col_used, render: row => <Badge tone={row.used ? 'success' : 'neutral'}>{row.used_label}</Badge> },
              { key: 'cited', label: ui.obs.col_cited, sortValue: row => Number(row.cited), render: row => <Badge tone={row.cited ? 'success' : 'neutral'}>{row.cited ? ui.obs.cited : ui.obs.not_cited}</Badge> },
              { key: 'trace_id', label: ui.obs.col_trace, mono: true, render: row => <Link to={`/observability/traces/${row.trace_id}?tab=spans&span=${row.span_id}`}>{row.trace_id.slice(0, 12)}</Link> },
            ]} />
        </Block>
        {trace && <RetrievedDrawer key={`${trace}-${chunk}`} traceId={trace} chunkId={chunk} onClose={() => update({ trace: '', chunk: '' })} />}
      </>;
    }}</Boundary>
  </div>;
}
