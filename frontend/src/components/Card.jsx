import { Link } from 'react-router';
import styles from './Card.module.css';

/** Raised panel with an optional title row (`actions` sit on the right). */
export function Card({ title, actions, children, className = '', ...props }) {
  return <section className={`${styles.card} ${className}`} {...props}>
    {(title || actions) && <header className={styles.head}><h2 className={styles.title}>{title}</h2>{actions}</header>}
    {children}
  </section>;
}

/** Tiny trend line drawn as SVG so a KPI row stays light; values are plain numbers (null gaps are skipped). */
export function Sparkline({ values, label }) {
  const points = values.map((value, index) => [index, value]).filter(([, value]) => value != null);
  if (points.length < 2) return <svg className={styles.spark} role="img" aria-label={label} />;
  const max = Math.max(...points.map(([, value]) => value)), min = Math.min(...points.map(([, value]) => value));
  const x = index => (index / (values.length - 1)) * 100, y = value => 22 - (max === min ? 0.5 : (value - min) / (max - min)) * 20;
  return <svg className={styles.spark} viewBox="0 0 100 24" preserveAspectRatio="none" role="img" aria-label={label}>
    <polyline points={points.map(([index, value]) => `${x(index)},${y(value)}`).join(' ')} fill="none" stroke="currentColor" strokeWidth="1.5" vectorEffect="non-scaling-stroke" strokeLinejoin="round" />
  </svg>;
}

/** Headline number with a label, an optional hint (for example a rate's count) and a sparkline. */
export function KpiCard({ label, value, hint, sparkline, tone = 'neutral', to }) {
  const Wrapper = to ? Link : 'div';
  return <Wrapper {...(to ? { to } : {})} className={`${styles.kpi} ${styles[tone]} ${to ? styles.linked : ''}`} data-testid="kpi">
    <span className={styles.kpiLabel}>{label}</span>
    <strong className={styles.kpiValue}>{value}</strong>
    {hint && <span className={styles.kpiHint}>{hint}</span>}
    {sparkline && <Sparkline values={sparkline} label={`${label} trend`} />}
  </Wrapper>;
}
