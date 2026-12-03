import { useId } from 'react';
import styles from './Form.module.css';

/** Labelled text field; `multiline` renders a textarea (the chat composer). Extra props go to the control. */
export function Input({ label, hint, multiline = false, hideLabel = false, className = '', ref, ...props }) {
  const id = useId();
  const Control = multiline ? 'textarea' : 'input';
  return <div className={`${styles.field} ${className}`}>
    {label && <label htmlFor={id} className={hideLabel ? 'visually-hidden' : styles.label}>{label}</label>}
    <Control id={id} ref={ref} className={styles.control} aria-describedby={hint ? `${id}-hint` : undefined} {...props} />
    {hint && <small id={`${id}-hint`} className={styles.hint}>{hint}</small>}
  </div>;
}

/** Native select styled with tokens; `options` is [{value, label}]. */
export function Select({ label, options, hideLabel = false, className = '', ...props }) {
  const id = useId();
  return <div className={`${styles.field} ${className}`}>
    {label && <label htmlFor={id} className={hideLabel ? 'visually-hidden' : styles.label}>{label}</label>}
    <select id={id} className={`${styles.control} ${styles.select}`} {...props}>{options.map(option => <option key={option.value} value={option.value}>{option.label}</option>)}</select>
  </div>;
}
