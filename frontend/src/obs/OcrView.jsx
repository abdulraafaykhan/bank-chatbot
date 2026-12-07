import { useState } from 'react';
import { Maximize2 } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { Button } from '../components/Button.jsx';
import { ErrorState, Skeleton } from '../components/Feedback.jsx';
import { Lightbox, PreviewImage, PreviewNotice, band } from './PreviewParts.jsx';
import { useObsDetail } from './obsState.js';
import pages from './Pages.module.css';
import styles from './Files.module.css';

const TONE = { high: 'success', mid: 'warning', low: 'danger' };
const MATCH_TONE = { match: 'success', mismatch: 'warning', ocr_only: 'neutral', vlm_only: 'neutral', unreadable: 'neutral' };
const score = value => (value == null ? '–' : value.toFixed(2));

/**
 * The OCR check for one image: the image with its OCR boxes (colour = confidence, toggle on top, click a box for its text),
 * the field table beside it (click a row to mark its box), a header with the numbers, and the reasons the file is not clean.
 * `available` is false when the stored original is gone: the numbers and the field table stay, the image is replaced by a notice.
 */
export function OcrCheck({ document, page, item, available, name }) {
  const [boxes, setBoxes] = useState(true), [selected, setSelected] = useState(null), [full, setFull] = useState(false);
  const { blocks, fields } = item;
  const average = blocks.length ? blocks.reduce((sum, block) => sum + block.conf, 0) / blocks.length : null;
  const count = kind => fields.filter(field => field.match === kind).length;
  const here = new RegExp(`^page ${page.index + 1}\\b`);
  const reasons = (document.status_reason || []).filter(reason => !reason.where || here.test(reason.where));
  const picked = selected?.kind === 'block' ? blocks[selected.index] : selected?.kind === 'field' ? fields[selected.index] : null;
  const alt = ui.obs.preview_alt.replace('{name}', name);
  const image = variant => <PreviewImage previewId={page.preview_id} variant={variant} alt={alt} blocks={blocks} fields={fields} showBlocks={boxes} selected={selected} onSelect={setSelected} />;
  return <div className={styles.check} data-testid="ocr-check">
    <div className={styles.stack}>
      <div className={styles.toolbar}>
        <label className={styles.toggle}><input type="checkbox" role="switch" checked={boxes} onChange={() => setBoxes(value => !value)} />{ui.obs.ocr_boxes}</label>
        {available && <Button size="sm" icon={Maximize2} onClick={() => setFull(true)}>{ui.obs.full_size}</Button>}
        <span className={styles.legend} aria-label={ui.obs.ocr_legend}>{['high', 'mid', 'low'].map(name => <span key={name} className={styles[name]}><i />{ui.obs[`ocr_band_${name}`]}</span>)}</span>
      </div>
      {available ? image('page') : <PreviewNotice error={{ status: 410, reason: document.preview === 'off' ? 'off' : 'expired' }} />}
      <div className={styles.picked} role="status" aria-live="polite" data-testid="ocr-picked">
        {!picked ? ui.obs.ocr_pick : selected.kind === 'block'
          ? <><strong>{picked.text}</strong> <Badge tone={TONE[band(picked.conf)]}>{ui.obs.ocr_confidence} {score(picked.conf)}</Badge></>
          : <><strong>{picked.field}</strong>: {ui.obs.col_ocr} <strong>{picked.ocr || '–'}</strong>, {ui.obs.col_vlm} <strong>{picked.vlm || '–'}</strong> <Badge tone={MATCH_TONE[picked.match]}>{ui.obs[`match_${picked.match}`]}</Badge></>}
      </div>
    </div>
    <div className={styles.stack}>
      <dl className={styles.stats} data-testid="ocr-stats">
        <div><dt>{ui.obs.ocr_avg}</dt><dd><Badge tone={average == null ? 'neutral' : TONE[band(average)]}>{score(average)}</Badge></dd></div>
        <div><dt>{ui.obs.ocr_blocks}</dt><dd>{blocks.length}</dd></div>
        <div><dt>{ui.obs.ocr_matched}</dt><dd>{count('match')}</dd></div>
        <div><dt>{ui.obs.ocr_mismatched}</dt><dd>{count('mismatch')}</dd></div>
        <div><dt>{ui.obs.match_ocr_only}</dt><dd>{count('ocr_only')}</dd></div>
        <div><dt>{ui.obs.match_vlm_only}</dt><dd>{count('vlm_only')}</dd></div>
      </dl>
      {reasons.length > 0 && <div><h4 className={styles.sectionTitle}>{ui.obs.ocr_reasons}</h4>
        <ul className={styles.reasons}>{reasons.map((reason, index) => <li key={index}><Badge tone={reason.severity === 'danger' ? 'danger' : 'warning'}>{reason.code}</Badge> {reason.message}{reason.where ? ` (${reason.where})` : ''}</li>)}</ul></div>}
      <div>
        <h4 className={styles.sectionTitle}>{ui.obs.field_table}</h4>
        {fields.length ? <div className={styles.fieldsScroll}><table className={styles.fields} aria-label={ui.obs.field_table}>
          <thead><tr><th>{ui.obs.col_field}</th><th>{ui.obs.col_ocr}</th><th>{ui.obs.col_vlm}</th><th>{ui.obs.col_match}</th><th>{ui.obs.field_resolved}</th></tr></thead>
          <tbody>{fields.map((field, index) => {
            const on = selected?.kind === 'field' && selected.index === index;
            return <tr key={index} className={on ? styles.on : undefined}>
              <td><button type="button" className={styles.fieldButton} aria-current={on} onClick={() => setSelected({ kind: 'field', index })}>{field.field}</button></td>
              <td className={pages.mono}>{field.ocr || '–'}</td><td className={pages.mono}>{field.vlm || '–'}</td>
              <td><Badge tone={field.match === 'mismatch' && field.resolved_by ? 'success' : MATCH_TONE[field.match]}>{ui.obs[`match_${field.match}`]}</Badge></td>
              <td>{field.resolved_by ? ui.obs[`resolved_${field.resolved_by}`] : '–'}</td>
            </tr>;
          })}</tbody>
        </table></div> : <p className={pages.hint}>{ui.obs.fields_none}</p>}
      </div>
      {blocks.length > 0 && <details><summary className={pages.hint}>{ui.obs.ocr_block_list} ({blocks.length})</summary>
        <ul className={styles.blockList}>{blocks.map((block, index) => <li key={index}><button type="button" onClick={() => setSelected({ kind: 'block', index })}>{block.text} <Badge tone={TONE[band(block.conf)]}>{score(block.conf)}</Badge></button></li>)}</ul></details>}
    </div>
    {full && <Lightbox title={ui.obs.full_title} onClose={() => setFull(false)}>{image('full')}</Lightbox>}
  </div>;
}

/** The OCR check of one page of a stored document, found by document id (and the extraction, when the page held several images). */
export function OcrView({ docId, pageIndex = 0, extractionId }) {
  const query = useObsDetail(`/documents/${docId}`);
  if (query.isPending) return <Skeleton height={240} />;
  if (query.isError) return query.error.status === 404 ? <p className={pages.hint}>{ui.obs.no_preview_row}</p> : <ErrorState title={ui.obs.load_error} message={query.error.message} onRetry={() => query.refetch()} />;
  const { document, available } = query.data;
  const page = query.data.pages[pageIndex] || query.data.pages[0];
  const item = page?.ocr?.find(entry => entry.extraction_id === extractionId) || page?.ocr?.[0];
  if (!item) return <p className={pages.hint}>{ui.obs.ocr_none}</p>;
  return <OcrCheck document={document} page={page} item={item} available={available} name={document.name} />;
}
