import { createContext, useCallback, useContext, useMemo, useRef, useState } from 'react';
import { AlertTriangle, CheckCircle2, Info, Loader2, X } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Button, IconButton } from './Button.jsx';
import styles from './Feedback.module.css';

export function Spinner({ label, size = 18 }) {
  return <span className={styles.spinner} role="status"><Loader2 size={size} aria-hidden="true" />{label && <span>{label}</span>}</span>;
}

/** Grey placeholder block shown while data loads. Size it with width/height props or the parent layout. */
export function Skeleton({ width = '100%', height = 16, radius }) {
  return <span className={styles.skeleton} style={{ width, height, borderRadius: radius }} aria-hidden="true" />;
}

export function EmptyState({ icon: Icon, title, children, action }) {
  return <div className={styles.empty}>
    {Icon && <span className={styles.emptyIcon}><Icon size={22} aria-hidden="true" /></span>}
    <h2>{title}</h2>
    {children && <p>{children}</p>}
    {action}
  </div>;
}

export function ErrorState({ title = ui.unavailable, message, onRetry, retryLabel = ui.retry }) {
  return <div className={styles.error} role="alert">
    <AlertTriangle size={20} aria-hidden="true" />
    <div><strong>{title}</strong>{message && <p>{message}</p>}</div>
    {onRetry && <Button size="sm" onClick={onRetry}>{retryLabel}</Button>}
  </div>;
}

/** Inline banner for a state the user should know about (idle timeout, second tab, fallback in use). tone: info | warning | danger | success */
export function Notice({ tone = 'info', children, action, onDismiss }) {
  const Icon = { info: Info, warning: AlertTriangle, danger: AlertTriangle, success: CheckCircle2 }[tone];
  return <div className={`${styles.notice} ${styles[tone]}`} role={tone === 'danger' ? 'alert' : 'status'}>
    <Icon size={18} aria-hidden="true" /><div className={styles.noticeText}>{children}</div>{action}
    {onDismiss && <IconButton icon={X} label={ui.dismiss} size="sm" onClick={onDismiss} />}
  </div>;
}

const ToastContext = createContext(() => {});

/** Wrap the app once; call useToast()(message, tone) from any component. Toasts clear themselves. */
export function ToastProvider({ children }) {
  const [toasts, setToasts] = useState([]);
  const next = useRef(0);
  const push = useCallback((message, tone = 'danger') => {
    const id = ++next.current;
    setToasts(old => [...old.slice(-2), { id, message, tone }]);
    setTimeout(() => setToasts(old => old.filter(toast => toast.id !== id)), 6000);
  }, []);
  const value = useMemo(() => push, [push]);
  return <ToastContext value={value}>
    {children}
    <div className={styles.toasts} aria-live="polite">
      {toasts.map(toast => <Notice key={toast.id} tone={toast.tone} onDismiss={() => setToasts(old => old.filter(item => item.id !== toast.id))}>{toast.message}</Notice>)}
    </div>
  </ToastContext>;
}

export const useToast = () => useContext(ToastContext);
