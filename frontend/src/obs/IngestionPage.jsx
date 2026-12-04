import { useState } from 'react';
import { Link } from 'react-router';
import ui from '../../../config/ui.json';
import { Badge, StatusPill } from '../components/Badge.jsx';
import { BarList } from '../components/BarList.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { ms, num, time } from './format.js';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { useObs, useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

/** The stage timeline of one job: validate, parse, image, chunk, embed, store, with each stage's time and outcome. */
function JobPanel({ job, onClose }) {
  const longest = Math.max(1, ...job.stages.map(stage => stage.duration_ms));
  return <Drawer open title={job.filename || job.doc_id || job.trace_id} onClose={onClose} width="560px">
    <div className={styles.badges}><StatusPill status={job.status} /><DemoBadge show={job.seeded} /></div>
    <dl className={styles.facts}>
      <div><dt>{ui.obs.col_started}</dt><dd>{time(job.started_at)}</dd></div><div><dt>{ui.obs.col_duration}</dt><dd>{ms(job.duration_ms)}</dd></div>
      {Object.entries(job.counts).map(([key, value]) => <div key={key}><dt>{key}</dt><dd>{num(value)}</dd></div>)}
      <div><dt>{ui.obs.col_embed_tokens}</dt><dd>{num(job.embed_tokens)}</dd></div>
    </dl>
    {job.error_summary && <p role="alert" className={styles.hint}>{job.error_summary}</p>}
    <h3 className={styles.sub}>{ui.obs.stage_timeline}</h3>
    <BarList mono={false} label={ui.obs.stage_timeline} items={job.stages.map((stage, index) => ({ label: `${index + 1}. ${stage.stage || stage.name}`, value: ms(stage.duration_ms), share: stage.duration_ms / longest, tone: stage.status === 'error' ? 'danger' : undefined }))} />
    <p><Link to={`/observability/traces/${job.trace_id}`}>{ui.obs.open_trace}</Link></p>
  </Drawer>;
}

/**
 * Ingestion and uploads: jobs (status, stage timeline, counts, embed tokens), stage timings, failures, stuck jobs, and upload events.
 * Delete events are not captured, so only accepted and rejected uploads are counted.
 */
export function IngestionPage() {
  const { filters } = useObs(), [open, setOpen] = useState(null);
  const query = useObsQuery('/ingestion');
  return <Boundary query={query} isEmpty={data => !data.jobs.length && !data.stuck.length} emptyTitle={ui.obs.no_jobs}>{data => {
    const jobs = data.jobs.map(job => ({ ...job, id: job.trace_id, name: job.filename || job.doc_id || job.trace_id, stage_count: job.stages.length }));
    const uploads = data.uploads, total = Math.max(1, uploads.accepted + uploads.rejected);
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.jobs} value={num(data.jobs.length)} /><KpiCard label={ui.obs.failures} value={num(data.failures.length)} tone={data.failures.length ? 'danger' : 'success'} />
        <KpiCard label={ui.obs.stuck} value={num(data.stuck.length)} tone={data.stuck.length ? 'warning' : 'success'} /><KpiCard label={ui.obs.embed_tokens} value={num(jobs.reduce((sum, job) => sum + job.embed_tokens, 0))} />
      </div>
      <Block title={ui.obs.jobs_table} note={ui.obs.jobs_note}>
        <DataTable label={ui.obs.jobs_table} filterKeys={['status', 'kind']} defaultSort={{ key: 'started_at', direction: -1 }} rows={jobs} empty={<p className={styles.hint}>{ui.obs.no_jobs}</p>} rowHref={row => `/observability/traces/${row.trace_id}`}
          columns={[
            { key: 'started_at', label: ui.obs.col_time, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> }, { key: 'name', label: ui.obs.col_file },
            { key: 'kind', label: ui.obs.col_kind }, { key: 'status', label: ui.obs.col_status, render: row => <StatusPill status={row.status} /> },
            { key: 'duration_ms', label: ui.obs.col_duration, align: 'right', render: row => ms(row.duration_ms) },
            { key: 'counts', label: ui.obs.col_counts, sortValue: row => row.counts.chunks || 0, render: row => Object.entries(row.counts).map(([key, value]) => `${key} ${value}`).join(', ') || '–' },
            { key: 'embed_tokens', label: ui.obs.col_embed_tokens, align: 'right', render: row => num(row.embed_tokens) },
            { key: 'stage_count', label: ui.obs.col_stages, render: row => <button type="button" className={styles.linkButton} onClick={event => { event.stopPropagation(); setOpen(row); }}>{ui.obs.show_stages.replace('{n}', row.stage_count)}</button> },
          ]} />
      </Block>
      <div className={styles.two}>
        <Block title={ui.obs.stage_timings}>
          <DataTable label={ui.obs.stage_timings} searchable={false} empty={<p className={styles.hint}>{ui.obs.none}</p>} rows={data.stage_timings.map(row => ({ ...row, id: row.stage, p50: row.duration_ms.p50, p95: row.duration_ms.p95, runs: row.duration_ms.count }))}
            columns={[{ key: 'stage', label: ui.obs.col_step }, { key: 'runs', label: ui.obs.col_calls, align: 'right' }, { key: 'p50', label: 'p50', align: 'right', render: row => ms(row.p50) }, { key: 'p95', label: 'p95', align: 'right', render: row => ms(row.p95) }, { key: 'errors', label: ui.obs.col_errors, align: 'right' }]} />
        </Block>
        <Block title={ui.obs.uploads} note={ui.obs.uploads_note}>
          <BarList mono={false} label={ui.obs.uploads} items={[{ label: ui.obs.accepted, value: String(uploads.accepted), share: uploads.accepted / total }, { label: ui.obs.rejected, value: String(uploads.rejected), share: uploads.rejected / total, tone: 'danger' }]} />
        </Block>
      </div>
      <Block title={ui.obs.partial_files_title} note={ui.obs.partial_files_note}>
        <DataTable label={ui.obs.partial_files_title} filterKeys={['code', 'retry']} empty={<p className={styles.hint}>{ui.obs.no_partial_files}</p>} rowHref={row => `/observability/traces/${row.trace_id}`} defaultSort={{ key: 'started_at', direction: -1 }}
          rows={jobs.flatMap(job => (job.status_reason || []).map((entry, index) => ({ ...entry, id: `${job.trace_id}-${index}`, trace_id: job.trace_id, started_at: job.started_at, seeded: job.seeded, name: job.name, retried: job.retried, retry: entry.retryable ? ui.obs.retryable : ui.obs.not_retryable })))}
          columns={[
            { key: 'name', label: ui.obs.col_file, render: row => <>{row.name} <DemoBadge show={row.seeded} /></> },
            { key: 'code', label: ui.obs.col_reasons, render: row => <Badge tone={row.severity === 'danger' ? 'danger' : row.severity === 'warning' ? 'warning' : 'neutral'}>{row.code}</Badge> },
            { key: 'where', label: ui.obs.col_where }, { key: 'message', label: ui.obs.col_message_text },
            { key: 'retry', label: ui.obs.retryable, render: row => <><Badge tone={row.retryable ? 'info' : 'neutral'}>{row.retry}</Badge>{row.retried ? <Badge tone="success">{ui.obs.retried.replace('{n}', row.retried)}</Badge> : null}</> },
            { key: 'started_at', label: ui.obs.col_time, render: row => time(row.started_at) },
          ]} />
      </Block>
      <Block title={ui.obs.failures} note={data.failures.length ? null : ui.obs.no_failures}>
        {data.failures.length > 0 && <DataTable label={ui.obs.failures} filterKeys={['kind']} rowHref={row => `/observability/traces/${row.trace_id}`} rows={data.failures.map(job => ({ ...job, id: job.trace_id, name: job.filename || job.doc_id || job.trace_id }))}
          columns={[{ key: 'started_at', label: ui.obs.col_time, render: row => <>{time(row.started_at)} <DemoBadge show={row.seeded} /></> }, { key: 'name', label: ui.obs.col_file }, { key: 'kind', label: ui.obs.col_kind }, { key: 'error_summary', label: ui.obs.col_summary }]} />}
      </Block>
      <Block title={ui.obs.stuck_title} note={data.stuck.length ? ui.obs.stuck_note : ui.obs.no_stuck}>
        {data.stuck.length > 0 && <DataTable label={ui.obs.stuck_title} filterKeys={['state']} rows={data.stuck.map(doc => ({ ...doc, id: doc.doc_id }))}
          columns={[{ key: 'filename', label: ui.obs.col_file, render: row => row.filename || row.doc_id }, { key: 'state', label: ui.obs.col_status }, { key: 'stage', label: ui.obs.col_step }, { key: 'updated_at', label: ui.obs.col_updated, render: row => time(row.updated_at) }]} />}
      </Block>
      <p className={styles.hint}><Link to={filters.link('traces', { status: 'error' })}>{ui.obs.see_errors}</Link></p>
      {open && <JobPanel job={open} onClose={() => setOpen(null)} />}
    </div>;
  }}</Boundary>;
}
