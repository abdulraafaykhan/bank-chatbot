import ui from '../../../config/ui.json';

export const ev = ui.obs.eval;

/** Fills {name} placeholders of a ui.json string. */
export const fill = (text, values = {}) => Object.entries(values).reduce((out, [name, value]) => out.replaceAll(`{${name}}`, value ?? '\u2013'), text);

/** A rate (0..1) as a whole percent; null when there was nothing to measure. */
export const rate = value => (value == null ? '\u2013' : `${Math.round(value * 100)}%`);

/** Signed change in percentage points between two rates, as words and a sign so it never relies on colour alone. */
export function points(change) {
  if (change == null) return null;
  const value = Math.round(change * 1000) / 10;
  return { value, sign: value > 0 ? '+' : value < 0 ? '\u2212' : '', text: value === 0 ? ev.same : `${value > 0 ? '+' : '\u2212'}${Math.abs(value)} ${ev.points}`, direction: value > 0 ? 'up' : value < 0 ? 'down' : 'same' };
}

export const scopeLabel = scope => (scope === 'all' ? ev.scope_all : scope === 'smoke' ? ev.scope_smoke : scope.includes(':') ? scope : ev.scope_other);

export const usd = value => (value == null ? '\u2013' : `$${Number(value).toFixed(Number(value) >= 0.1 ? 2 : 4)}`);

/** Where an evaluation trace opens: the evaluation database, not the demo one. */
export const traceLink = traceId => (traceId ? `/observability/traces/${traceId}?source=eval` : null);

export const metricValue = item => (item && item.value != null ? item.value : null);

/** Names of the checks as a short list of badges' text. */
export const bucketKeys = ['correct_accepted', 'correct_flagged', 'wrong_caught', 'wrong_silent', 'missing'];
export const bucketColour = { correct_accepted: 'var(--color-success)', correct_flagged: 'var(--color-info)', wrong_caught: 'var(--color-warning)', wrong_silent: 'var(--color-danger)', missing: 'var(--color-text-faint)' };
