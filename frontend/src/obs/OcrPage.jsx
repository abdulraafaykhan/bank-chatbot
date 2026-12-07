import { useState } from 'react';
import { Link } from 'react-router';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { Tabs } from '../components/Tabs.jsx';
import { OcrView } from './OcrView.jsx';
import { ms, num, percent, time } from './format.js';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

const verdict = value => (value === true ? ui.obs.agree : value === false ? ui.obs.disagree : ui.obs.not_compared);

/** One OCR and VLM pair: image hash and size, the per-field comparison first, then both raw texts (collapsed). No image is stored, so there is no thumbnail. */
const MATCH_TONE = { match: 'success', mismatch: 'warning', ocr_only: 'neutral', vlm_only: 'neutral', unreadable: 'neutral' };

function ComparePanel({ row, textAvailable, onClose }) {
  // A difference the re-read settled is shown as such: the badge keeps the original finding, the next column says who settled it.
  const fields = (row.field_table || []).map((item, index) => ({ ...item, id: index, tone: item.match === 'mismatch' && item.resolved_by ? 'success' : MATCH_TONE[item.match] }));
  const comparison = <>
    <dl className={styles.facts}>
      <div><dt>{ui.obs.col_image}</dt><dd className={styles.mono}>{row.image_hash || '–'}</dd></div>
      <div><dt>{ui.obs.col_size}</dt><dd>{row.width && row.height ? `${row.width} × ${row.height}` : '–'}</dd></div>
      <div><dt>{ui.obs.col_crop}</dt><dd>{row.crop_type || '–'}</dd></div><div><dt>{ui.obs.col_model}</dt><dd>{row.model || '–'}</dd></div>
      <div><dt>{ui.obs.col_agreement}</dt><dd>{verdict(row.agrees_with_ocr)}</dd></div>
    </dl>
    <div className={styles.badges}><DemoBadge show={row.seeded} /></div>
    {textAvailable ? <>
      <h3 className={styles.panelTitle}>{ui.obs.field_table}</h3>
      {row.field_table?.length ? <DataTable label={ui.obs.field_table} searchable={false} rows={fields} columns={[
        // The result comes second so it stays in view when the narrow drawer scrolls the table sideways.
        { key: 'field', label: ui.obs.col_field },
        { key: 'match', label: ui.obs.col_match, render: item => <Badge tone={item.tone}>{ui.obs[`match_${item.match}`]}</Badge> },
        { key: 'ocr', label: ui.obs.col_ocr, mono: true, render: item => item.ocr || '–' }, { key: 'vlm', label: ui.obs.col_vlm, mono: true, render: item => item.vlm || '–' },
        { key: 'resolved_by', label: ui.obs.field_resolved, render: item => (item.resolved_by ? ui.obs[`resolved_${item.resolved_by}`] : '–') },
      ]} /> : <p className={styles.hint}>{ui.obs.fields_none}</p>}
      <details className={styles.raw}>
        <summary>{ui.obs.raw_texts}</summary>
        <div className={styles.compare}>
          <div><h4>{ui.obs.ocr_text} ({num(row.ocr_chars)} {ui.obs.chars})</h4><pre>{row.ocr_text || ui.obs.not_stored}</pre></div>
          <div><h4>{ui.obs.vlm_text} ({num(row.vlm_chars)} {ui.obs.chars})</h4><pre>{row.vlm_text || ui.obs.not_stored}</pre></div>
        </div>
      </details>
    </> : <p className={styles.hint}>{ui.obs.text_off}</p>}
    <p><Link to={`/observability/traces/${row.trace_id}?tab=spans&span=${row.span_id}`}>{ui.obs.open_trace}</Link></p>
  </>;
  return <Drawer open title={ui.obs.compare_title} onClose={onClose} width="1100px">
    {row.doc_id ? <Tabs label={ui.obs.compare_title} tabs={[{ id: 'compare', label: ui.obs.tab_compare, content: comparison }, { id: 'preview', label: ui.obs.tab_preview, content: <OcrView docId={row.doc_id} pageIndex={(row.page || 1) - 1} extractionId={row.extraction_id} /> }]} /> : comparison}
  </Drawer>;
}

/** OCR and VLM: engine latency and size of what was read, empty-extraction rate, VLM share, and OCR-against-VLM comparisons. */
export function OcrPage() {
  const [open, setOpen] = useState(null);
  const query = useObsQuery('/ocr');
  return <Boundary query={query} isEmpty={data => !data.ocr.calls && !data.vlm.calls && !data.comparisons.length} emptyTitle={ui.obs.no_ocr}>{data => {
    const { ocr, vlm } = data;
    const rows = data.comparisons.map(row => ({ ...row, id: row.span_id, verdict: verdict(row.agrees_with_ocr), size: row.width && row.height ? `${row.width}×${row.height}` : '–' }));
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.ocr_calls} value={num(ocr.calls)} hint={ocr.engine || undefined} /><KpiCard label={ui.obs.avg_conf} value={ocr.avg_confidence} />
        <KpiCard label={ui.obs.empty_extraction} value={percent(ocr.empty_rate)} tone={ocr.empty_rate ? 'warning' : 'success'} />
        <KpiCard label={ui.obs.vlm_calls} value={num(vlm.calls)} hint={`${percent(vlm.usage_share)} ${ui.obs.of_images}`} /><KpiCard label={ui.obs.agreement_rate} value={percent(data.agreement_rate)} />
      </div>
      <div className={styles.two}>
        <Card title={ui.obs.ocr_engine}>
          <DataTable label={ui.obs.ocr_engine} searchable={false} rows={[{ id: 'ocr', what: ui.obs.ocr_engine, ...ocr.latency_ms, extra: `${ocr.avg_chars} ${ui.obs.avg_chars}` }, { id: 'vlm', what: ui.obs.vlm_model, ...vlm.latency_ms, extra: `${num(vlm.tokens_in)} / ${num(vlm.tokens_out)} ${ui.obs.tokens_short}` }]}
            columns={[{ key: 'what', label: ui.obs.col_step }, { key: 'count', label: ui.obs.col_calls, align: 'right' }, { key: 'p50', label: 'p50', align: 'right', render: row => ms(row.p50) }, { key: 'p95', label: 'p95', align: 'right', render: row => ms(row.p95) }, { key: 'extra', label: ui.obs.col_detail }]} />
        </Card>
        <Card title={ui.obs.vlm_errors}><p className={styles.count}>{num(vlm.errors)}</p><p className={styles.hint}>{ui.obs.vlm_errors_note}</p></Card>
      </div>
      <Block title={ui.obs.compare_table} note={ui.obs.compare_note}>
        <DataTable label={ui.obs.compare_table} filterKeys={['verdict', 'crop_type']} rows={rows} empty={<p className={styles.hint}>{ui.obs.no_comparisons}</p>} defaultSort={{ key: 'at', direction: -1 }}
          columns={[
            { key: 'at', label: ui.obs.col_time, render: row => <>{time(row.at)} <DemoBadge show={row.seeded} /></> }, { key: 'crop_type', label: ui.obs.col_crop }, { key: 'model', label: ui.obs.col_model },
            { key: 'verdict', label: ui.obs.col_agreement, render: row => <Badge tone={row.agrees_with_ocr === true ? 'success' : row.agrees_with_ocr === false ? 'warning' : 'neutral'}>{row.verdict}</Badge> },
            { key: 'image_hash', label: ui.obs.col_image, mono: true }, { key: 'size', label: ui.obs.col_size }, { key: 'ocr_chars', label: ui.obs.col_chars, align: 'right', render: row => `${num(row.ocr_chars)} / ${num(row.vlm_chars)}` },
            { key: 'compare', label: ui.obs.col_compare, render: row => <button type="button" className={styles.linkButton} onClick={() => setOpen(row)}>{ui.obs.show_texts}</button> },
          ]} />
      </Block>
      {open && <ComparePanel row={open} textAvailable={data.text_available} onClose={() => setOpen(null)} />}
    </div>;
  }}</Boundary>;
}
