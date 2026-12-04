import { cloneElement, useEffect, useId, useRef, useState } from 'react';
import { X } from 'lucide-react';
import ui from '../../../config/ui.json';
import { IconButton } from './Button.jsx';
import styles from './Overlay.module.css';

/**
 * Modal side panel. Escape or the backdrop closes it, focus moves in on open and returns to the opener on close.
 * `side` is 'right' (default) or 'left'; below 640px it fills the screen.
 */
export function Drawer({ open, title, onClose, children, side = 'right', width }) {
  const panel = useRef(), opener = useRef();
  useEffect(() => {
    if (!open) return;
    opener.current = document.activeElement;
    panel.current?.focus();
    const onKey = event => { if (event.key === 'Escape') onClose(); };
    document.addEventListener('keydown', onKey);
    return () => { document.removeEventListener('keydown', onKey); opener.current?.focus?.(); };
  }, [open]);
  if (!open) return null;
  return <div className={styles.backdrop} onMouseDown={event => { if (event.target === event.currentTarget) onClose(); }}>
    <aside ref={panel} tabIndex={-1} role="dialog" aria-modal="true" aria-label={title} className={`${styles.drawer} ${styles[side]}`} style={width ? { width: `min(${width}, 100%)` } : undefined}>
      <header className={styles.drawerHead}><h2>{title}</h2><IconButton icon={X} label={ui.close_panel} onClick={onClose} /></header>
      <div className={styles.drawerBody}>{children}</div>
    </aside>
  </div>;
}

/** Hover and focus hint. Wrap any inline content; `label` is the hint text. */
export function Tooltip({ label, children }) {
  const id = useId();
  return <span className={styles.tip} tabIndex={0} aria-describedby={id}>{children}<span id={id} role="tooltip" className={styles.tipText}>{label}</span></span>;
}

/** Dropdown menu. `items` is [{label, icon, onSelect, href}]; closes on outside click, Escape or selection. */
export function Menu({ trigger, items, label }) {
  const [open, setOpen] = useState(false);
  const root = useRef();
  useEffect(() => {
    if (!open) return;
    const away = event => { if (!root.current?.contains(event.target)) setOpen(false); };
    const key = event => { if (event.key === 'Escape') setOpen(false); };
    document.addEventListener('mousedown', away); document.addEventListener('keydown', key);
    return () => { document.removeEventListener('mousedown', away); document.removeEventListener('keydown', key); };
  }, [open]);
  return <div className={styles.menu} ref={root}>
    {cloneElement(trigger, { 'aria-haspopup': 'menu', 'aria-expanded': open, onClick: event => { trigger.props.onClick?.(event); setOpen(value => !value); } })}
    {open && <ul className={styles.menuList} role="menu" aria-label={label}>
      {items.map(({ label: text, icon: Icon, onSelect }) => <li key={text} role="none"><button role="menuitem" className={styles.menuItem} onClick={() => { setOpen(false); onSelect(); }}>{Icon && <Icon size={16} aria-hidden="true" />}{text}</button></li>)}
    </ul>}
  </div>;
}
