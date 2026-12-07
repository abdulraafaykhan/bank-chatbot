import { ArrowDown, ArrowUp, Minus } from 'lucide-react';
import { KpiCard } from '../components/Card.jsx';
import { ev, fill, points } from './evalFormat.js';
import styles from './EvaluationPage.module.css';

/** A change in a rate against the previous run, with an arrow and words, so direction is never colour alone. */
export function Change({ value }) {
  const change = points(value);
  if (!change) return <span className={styles.hint}>{ev.no_previous}</span>;
  const Icon = change.direction === 'up' ? ArrowUp : change.direction === 'down' ? ArrowDown : Minus;
  return <span className={`${styles.change} ${styles[change.direction]}`}><Icon size={14} aria-hidden="true" />{change.text}</span>;
}

/**
 * One headline tile. `better` says which way is good ('up' for a pass rate, 'down' for a leakage rate); with a previous value the hint adds the change.
 * item and previous are {value, n}; the value is a fraction unless `format` is given. always='danger' paints any value above zero.
 */
export function Tile({ label, item, previous, better = 'up', format, hint, always }) {
  const value = item?.value ?? null, before = previous?.value ?? null;
  const shown = value == null ? '\u2013' : format ? format(value) : `${Math.round(value * 100)}%`;
  const change = value != null && before != null && !format ? points(value - before) : null;
  const improved = change && change.direction !== 'same' && change.direction === better;
  const worse = change && change.direction !== 'same' && change.direction !== better;
  const tone = always === 'danger' && value > 0 ? 'danger' : improved ? 'success' : worse ? 'danger' : 'neutral';
  const delta = change ? fill(ev.vs_previous, { delta: change.text }) : null;
  return <KpiCard label={label} value={shown} tone={tone} hint={[delta, hint].filter(Boolean).join(' \u00b7 ') || undefined} />;
}
