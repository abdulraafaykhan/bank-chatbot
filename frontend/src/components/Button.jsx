import { Loader2 } from 'lucide-react';
import styles from './Button.module.css';

/** Text button. variant: primary | secondary | ghost | danger. `icon` is a lucide component. */
export function Button({ variant = 'secondary', size = 'md', icon: Icon, loading = false, className = '', children, type = 'button', ...props }) {
  return <button type={type} className={`${styles.button} ${styles[variant]} ${styles[size]} ${className}`} disabled={props.disabled || loading} {...props}>
    {loading ? <Loader2 className={styles.spin} size={16} aria-hidden="true" /> : Icon && <Icon size={16} aria-hidden="true" />}
    {children}
  </button>;
}

/** Icon-only button; `label` becomes the accessible name and the native tooltip. */
export function IconButton({ icon: Icon, label, variant = 'ghost', size = 'md', className = '', type = 'button', ...props }) {
  return <button type={type} aria-label={label} title={label} className={`${styles.icon} ${styles[variant]} ${styles[size]} ${className}`} {...props}>
    <Icon size={size === 'sm' ? 16 : 18} aria-hidden="true" />
  </button>;
}
