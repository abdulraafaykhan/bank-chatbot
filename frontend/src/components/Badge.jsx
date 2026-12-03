import { AlertCircle, CheckCircle2, Clock, Loader2, MinusCircle, ShieldCheck, User } from 'lucide-react';
import ui from '../../../config/ui.json';
import styles from './Badge.module.css';

/** Small label. tone: neutral | success | warning | danger | info | accent. Colour is always paired with text (and usually an icon). */
export function Badge({ tone = 'neutral', icon: Icon, children, ...props }) {
  return <span className={`${styles.badge} ${styles[tone]}`} {...props}>{Icon && <Icon size={13} aria-hidden="true" />}{children}</span>;
}

const STATUS = {
  [ui.ready]: ['success', CheckCircle2], [ui.partial]: ['warning', AlertCircle], [ui.failed]: ['danger', AlertCircle], [ui.uploading]: ['info', Loader2],
  [ui.working]: ['info', Loader2], [ui.expired]: ['neutral', Clock], [ui.deleted]: ['neutral', MinusCircle],
  ok: ['success', CheckCircle2], error: ['danger', AlertCircle], partial: ['warning', AlertCircle],
};

/** Status pill for attachment and trace statuses; spinning icon while work is in progress. */
export function StatusPill({ status }) {
  const [tone, Icon] = STATUS[status] || ['neutral', Clock];
  const spinning = status === ui.uploading || status === ui.working;
  return <Badge tone={tone}><Icon size={13} aria-hidden="true" className={spinning ? styles.spin : undefined} />{status}</Badge>;
}

/** Login chip: Guest, or Verified with the masked account. */
export function LoginChip({ verified, account, name }) {
  return verified
    ? <Badge tone="success" icon={ShieldCheck} title={name ? ui.verified.replace('{name}', name) : undefined}>{ui.verified_account.replace('{account}', account || name)}</Badge>
    : <Badge icon={User}>{ui.guest}</Badge>;
}
