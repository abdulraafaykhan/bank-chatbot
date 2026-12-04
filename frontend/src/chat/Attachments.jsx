import { FileText, X } from 'lucide-react';
import ui from '../../../config/ui.json';
import { fileURL } from '../api.js';
import { Button, IconButton } from '../components/Button.jsx';
import { StatusPill } from '../components/Badge.jsx';
import styles from './Attachments.module.css';

/**
 * File cards for the composer (removable, x deletes the early upload) and for sent messages (openable).
 * Images show a thumbnail; the status chip pairs colour with an icon and text.
 */
export function AttachmentCards({ cards, removable = false, onOpen, onRemove, onRetry }) {
  if (!cards.length) return null;
  return <ul className={styles.cards} aria-label={ui.attachments_label}>{cards.map(card => {
    const unavailable = [ui.expired, ui.deleted].includes(card.status);
    const thumb = card.kind === 'image' && !unavailable ? (card.local ? card.url : fileURL(card)) : null;
    const reasons = card.status_reason || [];
    // Retry shows only when a settled file has a reason that trying again can fix; it re-reads just the images that failed.
    const retryable = onRetry && [ui.partial, ui.failed].includes(card.status) && reasons.some(reason => reason.retryable);
    return <li className={styles.card} key={card.id} data-testid="attachment">
      <button type="button" className={styles.file} onClick={() => onOpen(card)} disabled={unavailable} aria-label={ui.open_file.replace('{name}', card.name)}>
        <span className={styles.thumb}>{thumb ? <img src={thumb} alt="" /> : <FileText size={20} aria-hidden="true" />}</span>
        <span className={styles.info}>
          <strong className={styles.name}>{card.name}</strong>
          <span className={styles.sub}>{Math.ceil(card.size / 1024)} {ui.bytes_unit}<StatusPill status={card.status} /></span>
          {card.warnings?.map((warning, index) => <small className={styles.warning} key={index}>{warning}</small>)}
        </span>
      </button>
      {removable && <IconButton icon={X} size="sm" label={ui.remove_file.replace('{name}', card.name)} onClick={() => onRemove(card)} />}
      {!!reasons.length && <details className={styles.reasons}>
        <summary>{ui.why}</summary>
        <p className={styles.reasonTitle}>{ui.why_title.replace('{status}', card.status.toLowerCase())}</p>
        <ul>{reasons.map((reason, index) => <li key={`${reason.code}-${index}`}>{reason.message}{reason.where && <small> ({ui.reason_where}: {reason.where})</small>}{reason.retryable && <small> · {ui.reason_retryable}</small>}</li>)}</ul>
      </details>}
      {retryable && <Button size="sm" onClick={() => onRetry(card)}>{ui.retry_file}</Button>}
    </li>;
  })}</ul>;
}
