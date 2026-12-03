import { useEffect, useRef } from 'react';
import { X } from 'lucide-react';
import ui from '../../../config/ui.json';
import { fileURL } from '../api.js';
import { IconButton } from '../components/Button.jsx';
import styles from './Lightbox.module.css';

/** Full-size image viewer for a pending or sent image card. Escape or the backdrop closes it. */
export function Lightbox({ card, onClose }) {
  const close = useRef();
  useEffect(() => {
    if (!card) return;
    const opener = document.activeElement;
    close.current?.focus();
    const onKey = event => { if (event.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); opener?.focus?.(); };
  }, [card]);
  if (!card) return null;
  return <div className={styles.backdrop} onMouseDown={event => { if (event.target === event.currentTarget) onClose(); }}>
    <div role="dialog" aria-modal="true" aria-label={ui.image_preview} className={styles.box}>
      <IconButton ref={close} icon={X} label={ui.lightbox_close} variant="secondary" className={styles.close} onClick={onClose} />
      <img src={card.url || fileURL(card)} alt={card.name} />
      <p>{card.name}</p>
    </div>
  </div>;
}
