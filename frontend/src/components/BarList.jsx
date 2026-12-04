import { Link } from 'react-router';
import styles from './BarList.module.css';

/**
 * Labelled horizontal bars for shares and funnels. items: [{label, value (text), share (0-1), hint?, to?, tone?: 'warning' | 'danger'}].
 * The bar is decorative; the text value carries the number, so colour and length are never the only signal.
 */
export function BarList({ items, label, mono = true }) {
  return <ul className={styles.list} aria-label={label}>{items.map(item => {
    const name = item.to ? <Link to={item.to}>{item.label}</Link> : item.label;
    return <li key={item.label}>
      <span className={`${styles.name} ${mono ? '' : styles.plain}`}>{name}{item.hint && <small>{item.hint}</small>}</span>
      <span className={styles.track} aria-hidden="true"><i className={item.tone ? styles[item.tone] : undefined} style={{ width: `${Math.min(100, Math.max(0, item.share * 100))}%` }} /></span>
      <span className={styles.value}>{item.value}</span>
    </li>;
  })}</ul>;
}
