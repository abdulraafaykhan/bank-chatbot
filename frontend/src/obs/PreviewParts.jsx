import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import ui from '../../../config/ui.json';
import { IconButton } from '../components/Button.jsx';
import { Notice, Skeleton } from '../components/Feedback.jsx';
import { usePreview } from './obsState.js';
import pages from './Pages.module.css';
import styles from './Files.module.css';

/** The colour band of an OCR confidence; the limits come from ui.json. */
export const band = confidence => (confidence >= ui.obs.ocr_bands.high ? 'high' : confidence >= ui.obs.ocr_bands.mid ? 'mid' : 'low');
const place = ([x0, y0, x1, y1]) => ({ left: `${x0 * 100}%`, top: `${y0 * 100}%`, width: `${(x1 - x0) * 100}%`, height: `${(y1 - y0) * 100}%` });
const fill = (text, values) => Object.entries(values).reduce((out, [key, value]) => out.replace(`{${key}}`, value), text);

/** Why there is no preview: the stored copy is gone (expired), was never kept (off), or the id is unknown. `error` is {status, reason}. */
export function PreviewNotice({ error }) {
  const gone = error.status === 410;
  const text = gone ? (error.reason === 'off' ? ui.obs.preview_off : ui.obs.preview_expired) : error.status === 404 ? ui.obs.preview_missing : ui.obs.preview_error;
  return <div data-testid={gone ? 'preview-expired' : 'preview-error'}><Notice tone={gone ? 'info' : 'warning'}>{text}</Notice></div>;
}

/**
 * A page, slide or image drawn from the server. The file is fetched with the token header and shown from an object URL.
 * `blocks` are OCR boxes (0..1) shown when `showBlocks` is on, coloured by confidence; clicking one calls onSelect({kind: 'block', index}).
 * The selected field's box is always drawn; `rects` mark a retrieved chunk on a PDF page.
 */
export function PreviewImage({ previewId, variant = 'page', alt, blocks = [], showBlocks = false, selected = null, onSelect, fields = [], rects = [] }) {
  const preview = usePreview(previewId, variant);
  if (preview.isError) return <PreviewNotice error={preview.error} />;
  if (!preview.url) return <Skeleton height={variant === 'thumb' ? 96 : 260} />;
  const field = selected?.kind === 'field' ? fields[selected.index] : null;
  return <div className={styles.frame} data-testid="preview-frame">
    <img className={styles.image} src={preview.url} alt={alt} />
    {showBlocks && blocks.map((block, index) => <button key={index} type="button" tabIndex={-1} data-band={band(block.conf)} data-testid="ocr-box" aria-label={`${block.text} (${block.conf.toFixed(2)})`}
      className={`${styles.box} ${styles[band(block.conf)]} ${selected?.kind === 'block' && selected.index === index ? styles.selected : ''}`} style={place(block.box)} onClick={() => onSelect?.({ kind: 'block', index })} />)}
    {field?.box && <span className={styles.fieldBox} style={place(field.box)} data-testid="field-box" />}
    {rects.map((rect, index) => <span key={index} className={styles.rect} style={place(rect)} data-testid="highlight" />)}
  </div>;
}

/** A sheet as a table, with the row numbers the chunk locations use (1 is the first row under the header). `rows` is the [first, last] to mark. */
function TablePreview({ data, rows }) {
  return <>
    {data.title && <h4 className={styles.sectionTitle}>{data.title}</h4>}
    <div className={styles.scrollBox} data-testid="table-preview">
      <table className={styles.sheet}>
        <thead><tr><th className={styles.rowNo}>{ui.obs.col_row}</th>{data.columns.map((column, index) => <th key={index}>{column}</th>)}</tr></thead>
        <tbody>{data.rows.map((row, index) => {
          const hit = rows && index + 1 >= rows[0] && index + 1 <= rows[1];
          return <tr key={index} className={hit ? styles.hit : undefined} data-hit={hit ? '' : undefined}><td className={styles.rowNo}>{index + 1}</td>{row.map((cell, position) => <td key={position}>{cell}</td>)}</tr>;
        })}</tbody>
      </table>
    </div>
  </>;
}

/** Plain text with line numbers. Nothing here is rendered as markup: every line is a text node. `lines` is the [first, last] to mark. */
function TextPreview({ data, lines }) {
  return <div className={styles.scrollBox} data-testid="text-preview"><pre className={styles.lines}>{data.lines.map((line, index) => {
    const hit = lines && index + 1 >= lines[0] && index + 1 <= lines[1];
    return <div key={index} className={`${styles.line} ${hit ? styles.hit : ''}`} data-hit={hit ? '' : undefined}><span className={styles.no}>{index + 1}</span><span>{line}</span></div>;
  })}</pre></div>;
}

/** The preview of one page for any file type (image, table or text), with the part to mark: {rects, lines, rows}. */
export function PagePreview({ previewId, kind, alt, highlight = {}, imageProps = {} }) {
  if (kind === 'image') return <PreviewImage previewId={previewId} alt={alt} rects={highlight.rects} {...imageProps} />;
  return <DataPreview previewId={previewId} highlight={highlight} />;
}

function DataPreview({ previewId, highlight }) {
  const preview = usePreview(previewId), holder = useRef();
  // Bring the marked rows or lines into view inside the box only; the page itself does not scroll.
  useEffect(() => {
    const box = holder.current?.querySelector('[class*=scrollBox]'), mark = holder.current?.querySelector('[data-hit]');
    if (box && mark) box.scrollTop = Math.max(0, mark.offsetTop - box.clientHeight / 3);
  }, [preview.data, highlight.rows, highlight.lines]);
  if (preview.isError) return <PreviewNotice error={preview.error} />;
  if (!preview.data) return <Skeleton height={200} />;
  const { data } = preview;
  const cut = data.truncated ? fill(ui.obs.preview_truncated, { n: data.rows?.length ?? data.lines.length, total: data.total_rows ?? data.total_lines }) : null;
  return <div ref={holder} className={styles.stack}>
    {data.note === 'text_only' && <Notice tone="info">{ui.obs.preview_text_only}</Notice>}
    {data.kind === 'table' ? <TablePreview data={data} rows={highlight.rows} /> : <TextPreview data={data} lines={highlight.lines} />}
    {cut && <p className={pages.hint}>{cut}</p>}
  </div>;
}

/** Full-size view in a centred dialog. Escape or the backdrop closes it, and it closes before any panel behind it. */
export function Lightbox({ title, onClose, children }) {
  const panel = useRef();
  useEffect(() => {
    const opener = document.activeElement;
    panel.current?.focus();
    const onKey = event => { if (event.key === 'Escape') { event.stopPropagation(); onClose(); } };
    document.addEventListener('keydown', onKey, true);
    return () => { document.removeEventListener('keydown', onKey, true); opener?.focus?.(); };
  }, []);
  return <div className={styles.lightbox} onMouseDown={event => { if (event.target === event.currentTarget) onClose(); }}>
    <div ref={panel} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className={styles.lightboxPanel} data-testid="lightbox">
      <header><h2>{title}</h2><IconButton icon={X} label={ui.obs.close_full} onClick={onClose} /></header>
      <div className={styles.lightboxBody}>{children}</div>
    </div>
  </div>;
}
