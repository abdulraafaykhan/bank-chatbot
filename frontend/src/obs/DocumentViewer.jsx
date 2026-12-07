import { useState } from 'react';
import { AlertTriangle } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Badge, StatusPill } from '../components/Badge.jsx';
import { Skeleton } from '../components/Feedback.jsx';
import { time } from './format.js';
import { OcrCheck } from './OcrView.jsx';
import { PagePreview, PreviewImage, PreviewNotice } from './PreviewParts.jsx';
import { DemoBadge } from './PageState.jsx';
import { useObsDetail } from './obsState.js';
import pages from './Pages.module.css';
import styles from './Files.module.css';

const pageName = page => (page.label === 'sheet' ? page.name : page.label === 'section' ? ui.obs.document_one : ui.obs[`${page.label}_n`].replace('{n}', page.index + 1));

/** The badges that say what a document is: owner, type, status, and the "unredacted demo copy" label on a customer's original. */
export function DocumentBadges({ document, unredacted }) {
  return <>
    <Badge tone={document.owner === 'bank' ? 'info' : 'accent'}>{ui.obs[`owner_${document.owner}`]}</Badge><Badge>{document.type}</Badge><StatusPill status={document.status} />
    {unredacted && <Badge tone="warning" title={ui.obs.demo_copy_hint} data-testid="unredacted-label">{ui.obs.demo_copy}</Badge>}
    <DemoBadge show={document.seeded} />
  </>;
}

/**
 * One stored document: a strip of pages (thumbnails for PDFs, labelled buttons for slides without images and sheets; a page that needs a look is marked),
 * and for the chosen page its preview beside the extracted text (masked). An image page shows the OCR check. `highlight` marks a retrieved chunk.
 */
export function DocumentViewer({ detail, initial = 0, highlight }) {
  const { document, pages: list, available, unredacted } = detail;
  const [index, setIndex] = useState(Math.min(initial, Math.max(0, list.length - 1)));
  const page = list[index];
  const images = list[0]?.kind === 'image';
  const missing = { status: 410, reason: document.preview === 'off' ? 'off' : 'expired' };
  const item = page?.ocr?.[0];
  return <div className={styles.viewer} data-testid="document-viewer">
    <div className={styles.viewHead}>
      <h3>{document.name}</h3><DocumentBadges document={document} unredacted={unredacted} />
      <span className={pages.hint}>{ui.obs.file_pages}: {document.pages} · {ui.obs.file_chunks}: {document.chunks}{document.expires_at ? ` · ${ui.obs.file_expires}: ${time(document.expires_at)}` : ''}</span>
    </div>
    {document.status_reason.length > 0 && <ul className={styles.reasons}>{document.status_reason.map((reason, number) => <li key={number}><Badge tone={reason.severity === 'danger' ? 'danger' : 'warning'}>{reason.code}</Badge> {reason.message}{reason.where ? ` (${reason.where})` : ''}</li>)}</ul>}
    {list.length > 1 && <nav className={styles.strip} aria-label={ui.obs.page_strip}>{list.map(entry => <button key={entry.index} type="button" className={styles.thumb} aria-current={entry.index === index} onClick={() => setIndex(entry.index)}>
      {images && available ? <PreviewImage previewId={entry.preview_id} variant="thumb" alt="" /> : null}
      <span className={styles.thumbText}>{pageName(entry)}</span>
      {entry.flags.length > 0 && <span className={styles.flagMark} title={ui.obs.flagged}><AlertTriangle size={14} aria-hidden="true" /><span className="visually-hidden">{ui.obs.flagged}</span></span>}
    </button>)}</nav>}
    {page && (item && page.kind === 'image'
      ? <>
        <OcrCheck document={document} page={page} item={item} available={available} name={document.name} />
        <details><summary className={pages.hint}>{ui.obs.extracted_text}</summary><pre className={styles.extracted} data-testid="extracted-text">{page.text || ui.obs.no_text}</pre></details>
      </>
      : <div className={styles.viewBody}>
        <div>{available ? <PagePreview previewId={page.preview_id} kind={page.kind} alt={ui.obs.preview_alt.replace('{name}', document.name)} highlight={highlight} /> : <PreviewNotice error={missing} />}</div>
        <div><h4 className={styles.sectionTitle}>{ui.obs.extracted_text}</h4>
          {page.flags.length > 0 && <p><Badge tone="warning">{page.flags.join(', ')}</Badge></p>}
          {page.text ? <pre className={styles.extracted} data-testid="extracted-text">{page.text}</pre> : <p className={pages.hint}>{ui.obs.no_text}</p>}</div>
      </div>)}
  </div>;
}

/** A stored document by id, as a viewer; used by the documents drawer and the trace Preview tab. */
export function DocumentById({ docId, initial }) {
  const query = useObsDetail(`/documents/${docId}`);
  if (query.isPending) return <Skeleton height={240} />;
  if (query.isError) return <p className={pages.hint}>{query.error.status === 404 ? ui.obs.no_preview_row : query.error.message}</p>;
  return <DocumentViewer detail={query.data} initial={initial} />;
}
