import { useMemo, useState } from 'react';
import { Check, Copy } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Button } from './Button.jsx';
import { Input, Select } from './Form.jsx';
import styles from './LogViewer.module.css';

const clock = value => { const date = new Date(value); return `${date.toLocaleTimeString([], { hour12: false })}.${String(date.getMilliseconds()).padStart(3, '0')}`; };
const detail = attrs => (attrs && typeof attrs === 'object' ? Object.entries(attrs).map(([key, value]) => `${key}=${typeof value === 'object' ? JSON.stringify(value) : value}`).join(' ') : attrs || '');
const line = event => `${clock(event.at)}  ${event.level.padEnd(5)}  ${event.area.padEnd(8)} ${event.message}${detail(event.attrs) ? ` | ${detail(event.attrs)}` : ''}`;

/**
 * Terminal-style list of the stored log events of one trace: monospace, level colours, area chips,
 * a text filter, an area filter and Copy all. Level and area are always printed as text, never colour alone.
 */
export function LogViewer({ events }) {
  const [text, setText] = useState(''), [area, setArea] = useState(''), [copied, setCopied] = useState(false);
  const areas = useMemo(() => [...new Set(events.map(event => event.area))].sort(), [events]);
  const shown = events.filter(event => (!area || event.area === area) && (!text || line(event).toLowerCase().includes(text.toLowerCase())));
  const copy = async () => { await navigator.clipboard?.writeText(shown.map(line).join('\n')); setCopied(true); setTimeout(() => setCopied(false), 1500); };
  return <div className={styles.log}>
    <div className={styles.tools}>
      <Input hideLabel label={ui.obs.log_filter} placeholder={ui.obs.log_filter} value={text} onChange={event => setText(event.target.value)} />
      <Select hideLabel label={ui.obs.log_area} value={area} onChange={event => setArea(event.target.value)} options={[{ value: '', label: ui.obs.all_areas }, ...areas.map(item => ({ value: item, label: item }))]} />
      <Button size="sm" icon={copied ? Check : Copy} onClick={copy}>{copied ? ui.copied : ui.obs.copy_all}</Button>
    </div>
    <div className={styles.lines} role="region" aria-label={ui.obs.tab_log} tabIndex={0}>
      {shown.length ? shown.map((event, index) => <div key={index} className={`${styles.row} ${styles[event.level.toLowerCase()] || ''}`}>
        <span className={styles.time}>{clock(event.at)}</span><span className={styles.level}>{event.level}</span><span className={styles.area}>{event.area}</span>
        <span className={styles.message}>{event.message}{detail(event.attrs) && <span className={styles.attrs}> | {detail(event.attrs)}</span>}</span>
      </div>) : <p className={styles.none}>{ui.obs.log_empty}</p>}
    </div>
  </div>;
}
