import { Link } from 'react-router';
import ui from '../../../config/ui.json';
import { BarList } from '../components/BarList.jsx';
import { Card, KpiCard } from '../components/Card.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { num, seconds } from './format.js';
import { Block, Boundary } from './PageState.jsx';
import { useObs, useObsQuery } from './obsState.js';
import styles from './Pages.module.css';

const step = (label, count, base, extra) => ({ label, value: String(count), share: base ? count / base : 0, ...extra });

/** Funnels: sign-in (started, code sent, verified or failed, held questions replayed) and each flow (opened to submitted), time to complete, escalations. */
export function FunnelsPage() {
  const { filters } = useObs();
  const query = useObsQuery('/funnels');
  return <Boundary query={query} isEmpty={data => !data.auth.started && !Object.keys(data.flows).length && !data.escalations.count} emptyTitle={ui.obs.no_funnels}>{data => {
    const { auth, flows, escalations } = data;
    return <div className={styles.page}>
      <div className={styles.kpis}>
        <KpiCard label={ui.obs.auth_started} value={num(auth.started)} /><KpiCard label={ui.obs.auth_verified} value={num(auth.verified)} tone="success" />
        <KpiCard label={ui.obs.auth_failed} value={num(auth.failed)} tone={auth.failed ? 'warning' : 'success'} /><KpiCard label={ui.obs.escalations} value={num(escalations.count)} />
      </div>
      <div className={styles.two}>
        <Card title={ui.obs.auth_funnel} actions={<Link to={filters.link('traces', { tool: 'start_authentication' })}>{ui.obs.view_traces}</Link>}>
          <BarList mono={false} label={ui.obs.auth_funnel} items={[step(ui.obs.auth_started, auth.started, auth.started), step(ui.obs.auth_sent, auth.otp_sent, auth.started), step(ui.obs.auth_verified, auth.verified, auth.started),
            step(ui.obs.auth_failed, auth.failed, auth.started, { tone: 'danger' }), step(ui.obs.auth_replay, auth.replay_ok, auth.started)]} />
        </Card>
        <Card title={ui.obs.escalations} actions={<Link to={filters.link('traces', { tool: 'escalate_to_human' })}>{ui.obs.view_traces}</Link>}>
          <DataTable label={ui.obs.escalations} searchable={false} empty={<p className={styles.hint}>{escalations.count ? ui.obs.reasons_off : ui.obs.no_escalations}</p>} rows={escalations.reasons.map(row => ({ ...row, id: row.reason }))}
            columns={[{ key: 'reason', label: ui.obs.col_reason }, { key: 'count', label: ui.obs.col_count, align: 'right' }]} />
        </Card>
      </div>
      {Object.entries(flows).map(([name, flow]) => <Card key={name} title={`${ui.obs.flow}: ${name}`} actions={<Link to={filters.link('traces', { tool: `${name}_set_slots` })}>{ui.obs.view_traces}</Link>}>
        <div className={styles.two}>
          <BarList mono={false} label={name} items={[step(ui.obs.flow_opened, flow.opened, flow.opened), step(ui.obs.flow_slots, flow.slots, flow.opened), step(ui.obs.flow_summaries, flow.summaries, flow.opened), step(ui.obs.flow_confirmed, flow.confirmed, flow.opened),
            step(ui.obs.flow_changed, flow.changed, flow.opened, { tone: 'warning' }), step(ui.obs.flow_cancelled, flow.cancelled, flow.opened, { tone: 'warning' }), step(ui.obs.flow_rejected, flow.rejected, flow.opened, { tone: 'danger' })]} />
          <dl className={styles.facts}>
            <div><dt>{ui.obs.outcome_submitted}</dt><dd>{flow.outcomes.submitted}</dd></div><div><dt>{ui.obs.outcome_cancelled}</dt><dd>{flow.outcomes.cancelled}</dd></div><div><dt>{ui.obs.outcome_abandoned}</dt><dd>{flow.outcomes.expired}</dd></div>
            <div><dt>{ui.obs.time_to_complete} p50</dt><dd>{seconds(flow.time_to_complete_s.p50)}</dd></div><div><dt>{ui.obs.time_to_complete} p95</dt><dd>{seconds(flow.time_to_complete_s.p95)}</dd></div>
          </dl>
        </div>
      </Card>)}
      <Block title={ui.obs.funnels_note_title} note={ui.obs.funnels_note} />
    </div>;
  }}</Boundary>;
}
