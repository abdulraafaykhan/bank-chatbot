import { Link } from 'react-router';
import { CheckCircle2, CircleSlash, Info, XCircle } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { Notice } from '../components/Feedback.jsx';
import { num } from './format.js';
import { Boundary } from './PageState.jsx';
import { useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

function Check({ check }) {
  const { available, count, ok, must_be_zero: mustBeZero, checked } = check;
  const state = !available ? ['neutral', CircleSlash, ui.obs.unavailable] : !mustBeZero ? ['info', Info, ui.obs.informational] : ok ? ['success', CheckCircle2, ui.obs.pass] : ['danger', XCircle, ui.obs.fail];
  const [tone, Icon, label] = state;
  const scope = [checked.turns != null && `${num(checked.turns)} ${ui.obs.turns_word}`, checked.tool_calls != null && `${num(checked.tool_calls)} ${ui.obs.tool_calls_word}`].filter(Boolean).join(' · ');
  return <article className={styles.check} aria-label={check.label}>
    <h3>{check.label}</h3>
    <p className={styles.count}>{available ? num(count) : ui.obs.unavailable}</p>
    <div className={styles.badges}><Badge tone={tone} icon={Icon}>{label}</Badge>{mustBeZero && <Badge>{ui.obs.must_be_zero}</Badge>}</div>
    <p className={styles.hint}>{ui.obs.checked}: {scope || '–'}</p>
    {!available && <p className={styles.hint}>{ui.obs.needs_content}</p>}
    {check.trace_ids.length > 0 && <ul className={styles.badges} aria-label={ui.obs.matching_traces}>{check.trace_ids.slice(0, 5).map(id => <li key={id} style={{ listStyle: 'none' }}><Link to={`/observability/traces/${id}`} className={styles.mono}>{id}</Link></li>)}</ul>}
  </article>;
}

/** Security and audit: each check with its count, how many turns and tool calls it looked at, and "unavailable" when content storage is off. */
export function SecurityPage() {
  const query = useObsQuery('/security');
  return <Boundary query={query} isEmpty={data => !data.checked.turns && !data.checked.tool_calls} emptyTitle={ui.obs.no_data}>{data => <div className={styles.page}>
    {!data.content_available && <Notice tone="warning">{ui.obs.content_off}</Notice>}
    <p className={styles.hint}>{ui.obs.security_scope.replace('{turns}', num(data.checked.turns)).replace('{calls}', num(data.checked.tool_calls))}</p>
    <div className={styles.checks}>{data.checks.map(check => <Check key={check.id} check={check} />)}</div>
  </div>}</Boundary>;
}
