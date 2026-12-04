import { useState } from 'react';
import { Check, Copy } from 'lucide-react';
import ui from '../../../config/ui.json';
import { IconButton } from './Button.jsx';
import styles from './JsonViewer.module.css';

function Node({ name, value, depth, expand }) {
  const label = name === undefined ? null : <span className={styles.key}>{name}: </span>;
  if (value && typeof value === 'object') {
    const entries = Array.isArray(value) ? value.map((child, index) => [index, child]) : Object.entries(value);
    return <details open={depth < expand} className={styles.node}>
      <summary>{label}<span className={styles.muted}>{Array.isArray(value) ? `[${entries.length}]` : `{${entries.length}}`}</span></summary>
      <div className={styles.children}>{entries.map(([key, child]) => <Node key={key} name={key} value={child} depth={depth + 1} expand={expand} />)}</div>
    </details>;
  }
  const kind = value === null ? 'null' : typeof value;
  return <div className={styles.leaf}>{label}<span className={styles[kind]}>{typeof value === 'string' ? JSON.stringify(value) : String(value)}</span></div>;
}

/** Collapsible JSON tree with a copy button. `expand` is how many levels start open. */
export function JsonViewer({ value, label, expand = 1 }) {
  const [copied, setCopied] = useState(false);
  const copy = async () => { await navigator.clipboard?.writeText(JSON.stringify(value, null, 2)); setCopied(true); setTimeout(() => setCopied(false), 1500); };
  return <div className={styles.viewer}>
    <div className={styles.bar}><span className={styles.title}>{label}</span><IconButton icon={copied ? Check : Copy} size="sm" label={copied ? ui.copied : `${ui.copy} ${label || 'JSON'}`} onClick={copy} /></div>
    <div className={styles.tree} role="group" aria-label={label}><Node value={value} depth={0} expand={expand} /></div>
  </div>;
}
