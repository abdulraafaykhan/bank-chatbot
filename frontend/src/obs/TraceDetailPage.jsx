import { useMemo } from 'react';
import { Link, useParams, useSearchParams } from 'react-router';
import ui from '../../../config/ui.json';
import { Badge, StatusPill } from '../components/Badge.jsx';
import { Button } from '../components/Button.jsx';
import { Card } from '../components/Card.jsx';
import { Select } from '../components/Form.jsx';
import { JsonViewer } from '../components/JsonViewer.jsx';
import { LogViewer } from '../components/LogViewer.jsx';
import { Tabs } from '../components/Tabs.jsx';
import { Waterfall } from '../components/Waterfall.jsx';
import { ms, num, time, usd } from './format.js';
import { DocumentById } from './DocumentViewer.jsx';
import { Boundary, DemoBadge } from './PageState.jsx';
import { useObs, useObsDetail } from './obsState.js';
import styles from './TraceDetailPage.module.css';

function Meter({ label, used, limit }) {
  const over = used >= limit;
  return <div className={styles.meter}>
    <span>{label}</span><strong>{ui.obs.limit_of.replace('{used}', used).replace('{limit}', limit)}</strong>
    <span className={styles.track} aria-hidden="true"><i className={over ? styles.over : undefined} style={{ width: `${Math.min(100, (used / limit) * 100)}%` }} /></span>
    {over && <Badge tone="warning">{ui.obs.limit_reached}</Badge>}
  </div>;
}

const TONE = { danger: 'danger', warning: 'warning', info: 'info' };
const label = (text, values) => Object.entries(values).reduce((out, [key, value]) => out.replace(`{${key}}`, value), text);

/** The reasons for this trace's outcome in plain English; each one opens the span that caused it. */
function WhyPanel({ why, onOpen }) {
  const items = why.items || [];
  return <Card title={ui.obs.why_title} aria-label={ui.obs.why_title} data-testid="why">
    <div className={styles.badges}>
      {why.outcome && <Badge tone={['declined', 'unsupported', 'error'].includes(why.outcome) ? 'warning' : 'success'}>{ui.obs.why_outcome}: {why.outcome}</Badge>}
      {why.intent && <Badge>{ui.obs.why_intent}: {why.intent}</Badge>}
    </div>
    {why.outcome_sentence && <p className={styles.hint}>{why.outcome_sentence}</p>}
    {items.length === 0 ? <p className={styles.hint}>{ui.obs.why_none}</p> : <ul className={styles.why}>{items.map((item, index) => <li key={`${item.code}-${index}`}>
      <Badge tone={TONE[item.severity] || 'neutral'}>{item.code}</Badge>
      <span className={styles.whySentence}>{item.sentence}{item.where ? ` (${item.where})` : ''}{item.detail && Object.keys(item.detail).length ? ` · ${Object.values(item.detail).flat().join(', ')}` : ''}</span>
      {item.span_id ? <Button size="sm" onClick={() => onOpen(item.span_id)}>{ui.obs.why_open_span}{item.span_name ? `: ${item.span_name}` : ''}</Button> : <span className={styles.hint}>{ui.obs.why_no_span}</span>}
    </li>)}</ul>}
  </Card>;
}

function SpanPanel({ span, traceId }) {
  if (!span) return <aside className={styles.panel} aria-label={ui.obs.span_panel}><p className={styles.hint}>{ui.obs.span_select}</p></aside>;
  const { input, output, attrs, error } = span;
  return <aside className={styles.panel} aria-label={ui.obs.span_panel}>
    <h3>{span.name}</h3>
    <div className={styles.badges}><Badge>{span.type}</Badge><StatusPill status={span.status} /><Badge>{ms(span.duration_ms)}</Badge><Badge>+{ms(span.offset_ms)}</Badge><DemoBadge show={span.seeded} />{span.truncated && <Badge tone="warning">{ui.obs.span_truncated}</Badge>}</div>
    {error && <div className={styles.error} role="alert"><strong>{error.type}</strong><p>{error.message}</p></div>}
    {span.type === 'retrieval' && attrs?.hits?.length > 0 && <p><Link to={`/observability/retrieved?trace=${traceId}&chunk=${attrs.hits[0].chunk}`}>{ui.obs.open_retrieved}</Link></p>}
    {span.type === 'vlm_compare' && attrs?.doc_id && <p><Link to={`/observability/traces/${traceId}?tab=preview`}>{ui.obs.open_preview}</Link></p>}
    <JsonViewer label={ui.obs.span_attrs} value={attrs || {}} expand={1} />
    {input != null ? <JsonViewer label={ui.obs.span_input} value={input} expand={1} /> : <p className={styles.hint}>{ui.obs.span_no_input}</p>}
    {output != null && <JsonViewer label={ui.obs.span_output} value={output} expand={1} />}
  </aside>;
}

/**
 * One trace: summary header, then tabs. Spans shows the waterfall beside a side panel (input, output, attributes, error);
 * Log is the stored terminal log; Tools shows what the model could see. The URL keeps ?tab= and ?span= so views can be linked.
 */
export function TraceDetailPage() {
  const { id } = useParams(), { filters } = useObs();
  const [params, setParams] = useSearchParams();
  // A trace written by an evaluation run is kept in the evaluation database; ?source=eval says where to read it.
  const query = useObsDetail(`/traces/${id}${params.get('source') === 'eval' ? '?source=eval' : ''}`);
  const type = params.get('type') || '', tab = params.get('tab') || 'spans', selected = params.get('span') || '', all = params.get('all') === '1';
  const update = updates => setParams(old => { const next = new URLSearchParams(old); for (const [key, value] of Object.entries(updates)) (value ? next.set(key, value) : next.delete(key)); return next; }, { replace: true });
  const spans = query.data?.spans || [];
  const types = useMemo(() => [...new Set(spans.map(span => span.type))].sort(), [spans]);
  return <Boundary query={query}>{data => {
    const { trace, limits } = data;
    // Key events hide the database and quota bookkeeping spans; "show all spans" brings them back.
    const quiet = span => span.type === 'db' || /quota/i.test(span.name);
    const shown = data.spans.filter(span => (!type || span.type === type) && (all || !quiet(span)));
    const hidden = data.spans.length - data.spans.filter(span => !quiet(span)).length;
    const marks = {};
    for (const marker of data.markers || []) (marks[marker.span_id] ||= []).push({ ...marker, label: ui.obs['marker_' + marker.kind] || marker.kind, detail: marker.kind === 'number_check' && marker.detail ? `${ui.obs.marker_numbers} ${marker.detail}` : marker.detail });
    const chosen = data.spans.find(span => span.span_id === selected);
    const summary = [
      [ui.obs.col_time, time(trace.started_at)], [ui.obs.col_duration, ms(trace.duration_ms)], [ui.obs.col_kind, trace.kind], [ui.obs.col_path, trace.path || '–'], [ui.obs.col_auth, trace.auth_state || '–'],
      [ui.obs.col_models, trace.models_used.join(', ') || '–'], [ui.obs.col_tokens, `${num(trace.tokens_in)} / ${num(trace.tokens_out)}${trace.tokens_estimated ? ` (${ui.obs.estimated})` : ''}`],
      [ui.obs.col_cost, `${usd(trace.cost_usd_est)} / ${usd(trace.shadow_cost_usd)}`], [ui.obs.http_status, trace.http_status ?? '–'],
      [ui.obs.citations, trace.citations ? `${trace.citations.used} (${trace.citations.invalid} ${ui.obs.invalid})` : '–'], [ui.obs.number_check, trace.number_check ? (trace.number_check.passed ? ui.obs.passed : ui.obs.failed) + (trace.number_check.repaired ? ` (${ui.obs.repaired})` : '') : '–'],
      [ui.obs.flow, trace.flow ? `${trace.flow.name}: ${trace.flow.state_before || '–'} → ${trace.flow.state_after || ui.obs.flow_done}` : '–'], [ui.obs.config_snapshot, trace.config_snapshot_id],
    ];
    const tabs = [
      { id: 'conversation', label: ui.obs.tab_conversation, content: data.conversation.length ? <div className={styles.chat}>{data.conversation.map(message => <div key={message.role} className={`${styles.message} ${styles[message.role]}`}><span>{message.role === 'user' ? ui.you : ui.assistant_name}</span><p>{message.text}</p></div>)}</div> : <p className={styles.hint}>{ui.obs.conversation_empty}</p> },
      { id: 'spans', label: ui.obs.tab_spans, count: data.spans.length, content: <>
        <div className={styles.toggles}>
          <label className={styles.toggle}><input type="checkbox" role="switch" checked={!all} onChange={() => update({ all: all ? '' : '1' })} />{ui.obs.key_events}</label>
          <label className={styles.toggle}><input type="checkbox" role="switch" checked={all} onChange={() => update({ all: all ? '' : '1' })} />{ui.obs.show_all_spans}</label>
          {!all && hidden > 0 && <span className={styles.hint}>{label(ui.obs.spans_hidden, { n: hidden })}</span>}
        </div>
        <div className={styles.filter}><Select label={ui.obs.span_type} value={type} onChange={event => update({ type: event.target.value })} options={[{ value: '', label: ui.obs.all_types }, ...types.map(value => ({ value, label: value }))]} /></div>
        <div className={styles.split}>
          <Waterfall spans={shown} total={trace.duration_ms} selected={selected} markers={marks} onSelect={span => update({ span: span.span_id })} />
          <SpanPanel span={chosen} traceId={trace.trace_id} />
        </div></> },
      ...(trace.docs?.length ? [{ id: 'preview', label: ui.obs.tab_preview, content: <div className={styles.tools}>{trace.docs.map(doc => <DocumentById key={doc} docId={doc} />)}</div> }] : []),
      { id: 'log', label: ui.obs.tab_log, count: data.events.length, content: <LogViewer events={data.events} /> },
      { id: 'tools', label: ui.obs.tab_tools, content: <div className={styles.tools}>
        <p>{ui.obs.tools_reason}: <code>{data.tools_shown.reason || '–'}</code></p>
        <h3>{ui.obs.tools_visible}</h3><div className={styles.badges}>{data.tools_shown.names.length ? data.tools_shown.names.map(name => <Badge key={name} tone="success">{name}</Badge>) : <span className={styles.hint}>{ui.obs.none}</span>}</div>
        <h3>{ui.obs.tools_hidden}</h3><div className={styles.badges}>{data.tools_shown.hidden.map(name => <Badge key={name}>{name}</Badge>)}</div></div> },
      { id: 'raw', label: ui.obs.tab_raw, content: <JsonViewer label={ui.obs.tab_raw} value={data} expand={1} /> },
    ];
    return <div className={styles.page}>
      <header className={styles.head}>
        <Link to={filters.link('traces')}>{ui.obs.back_traces}</Link>
        <h2>{ui.obs.trace} <code>{trace.trace_id}</code> <StatusPill status={trace.status} /> <DemoBadge show={trace.seeded} /></h2>
        {trace.session_id && <Link to={`/observability/sessions/${trace.session_id}`}>{ui.obs.session}: <code>{trace.session_id.slice(0, 12)}</code>{trace.turn_index ? ` · ${ui.obs.turn} ${trace.turn_index}` : ''}</Link>}
        {trace.error_summary && <p className={styles.errorLine}>{trace.error_summary}</p>}
        {trace.outcome && <Badge tone={['declined', 'unsupported', 'error'].includes(trace.outcome) ? 'warning' : 'success'}>{trace.outcome}</Badge>}{trace.intent && <Badge>{trace.intent}</Badge>}
        {trace.fallback_used && <Badge tone="warning">{ui.obs.fallback_used}</Badge>}
        {trace.limits_hit.map(limit => <Badge key={limit} tone="warning">{limit}</Badge>)}
      </header>
      <WhyPanel why={data.why} onOpen={span => update({ tab: 'spans', span, all: '' })} />
      <Card>
        <dl className={styles.summary}>{summary.map(([label, value]) => <div key={label}><dt>{label}</dt><dd>{value}</dd></div>)}</dl>
        <div className={styles.meters}><Meter label={ui.obs.steps} used={limits.reasoning_steps.used} limit={limits.reasoning_steps.limit} /><Meter label={ui.obs.tool_calls} used={limits.tool_calls.used} limit={limits.tool_calls.limit} /></div>
      </Card>
      <Card><Tabs label={ui.obs.trace} tabs={tabs} active={tab} onChange={value => update({ tab: value })} /></Card>
    </div>;
  }}</Boundary>;
}
