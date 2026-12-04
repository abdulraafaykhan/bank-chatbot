import { useState } from 'react';
import ui from '../../../config/ui.json';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Select } from '../components/Form.jsx';
import { ms, num, time } from './format.js';
import { Block, Boundary, DemoBadge } from './PageState.jsx';
import { useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

const show = value => (value == null ? '–' : typeof value === 'object' ? JSON.stringify(value) : String(value));

/** System: config snapshots with the diff against the previous one, database latency per collection, the write queue, and app facts. */
export function SystemPage() {
  const [picked, setPicked] = useState('');
  const query = useObsQuery('/system');
  return <Boundary query={query} isEmpty={data => !data.snapshots.length && !data.db_latency.by_collection.length} emptyTitle={ui.obs.no_data}>{data => {
    const snapshot = data.snapshots.find(item => item.snapshot_id === picked) || data.snapshots[0];
    const { queue, app, db_latency: db } = data;
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.queue_depth} value={num(queue.depth)} /><KpiCard label={ui.obs.queue_dropped} value={num(queue.dropped)} tone={queue.dropped ? 'danger' : 'success'} />
        <KpiCard label={ui.obs.queue_failed} value={num(queue.failed)} tone={queue.failed ? 'danger' : 'success'} /><KpiCard label={ui.obs.app_version} value={app.version || '–'} />
        <KpiCard label={ui.obs.retention} value={`${app.retention_days} ${ui.obs.days}`} /><KpiCard label={ui.obs.content_storage} value={app.store_content ? ui.obs.on : ui.obs.off} />
      </div>
      <p className={styles.hint}>{ui.obs.queue_note}</p>
      <Block title={ui.obs.snapshots} note={ui.obs.snapshots_note}>
        {snapshot ? <>
          <div style={{ maxWidth: 420, marginBottom: 'var(--space-3)' }}><Select label={ui.obs.snapshot_pick} value={snapshot.snapshot_id} onChange={event => setPicked(event.target.value)}
            options={data.snapshots.map(item => ({ value: item.snapshot_id, label: `${item.snapshot_id} · ${time(item.created_at)}` }))} /></div>
          <dl className={styles.facts}>
            <div><dt>{ui.obs.col_started}</dt><dd>{time(snapshot.created_at)} <DemoBadge show={snapshot.seeded} /></dd></div><div><dt>{ui.obs.git_commit}</dt><dd className={styles.mono}>{snapshot.git_commit || '–'}</dd></div><div><dt>{ui.obs.app_version}</dt><dd>{snapshot.app_version || '–'}</dd></div>
          </dl>
          <DataTable label={ui.obs.snapshot_changes} empty={<p className={styles.hint}>{ui.obs.no_changes}</p>} rows={snapshot.changes.map(change => ({ ...change, id: change.path }))}
            columns={[{ key: 'path', label: ui.obs.col_path_key, mono: true }, { key: 'before', label: ui.obs.col_before, mono: true, render: row => show(row.before) }, { key: 'after', label: ui.obs.col_after, mono: true, render: row => show(row.after) }]} />
        </> : <p className={styles.hint}>{ui.obs.none}</p>}
      </Block>
      <Card title={ui.obs.db_latency}>
        <p className={styles.hint}>{ui.obs.db_overall}: p50 {ms(db.overall.p50)} · p95 {ms(db.overall.p95)} · p99 {ms(db.overall.p99)} ({num(db.overall.count)} {ui.obs.calls})</p>
        <DataTable label={ui.obs.db_latency} empty={<p className={styles.hint}>{ui.obs.none}</p>} rows={db.by_collection.map(row => ({ ...row, id: row.collection, count: row.latency_ms.count, p50: row.latency_ms.p50, p95: row.latency_ms.p95, p99: row.latency_ms.p99 }))}
          columns={[{ key: 'collection', label: ui.obs.col_collection, mono: true }, { key: 'count', label: ui.obs.col_calls, align: 'right' }, { key: 'p50', label: 'p50', align: 'right', render: row => ms(row.p50) }, { key: 'p95', label: 'p95', align: 'right', render: row => ms(row.p95) }, { key: 'p99', label: 'p99', align: 'right', render: row => ms(row.p99) }]} />
      </Card>
    </div>;
  }}</Boundary>;
}
