import { useSearchParams } from 'react-router';
import ui from '../../../config/ui.json';
import { Badge, StatusPill } from '../components/Badge.jsx';
import { DataTable } from '../components/DataTable.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { DocumentById } from './DocumentViewer.jsx';
import { short, time } from './format.js';
import { Block, Boundary, DemoBadge, LoadMore } from './PageState.jsx';
import { useObs, useObsPages } from './obsState.js';

/**
 * Documents: the customer uploads of the time range and every bank document, with how well each was read (status and reasons, pages that need a look,
 * chunks) and when a customer's stored copy expires. A row opens the file: a page strip, the page beside its extracted text, or the OCR check for an image.
 */
export function DocumentsPage() {
  const { filters } = useObs(), [params, setParams] = useSearchParams();
  const open = params.get('doc') || '';
  const query = useObsPages('/documents');
  return <Boundary query={query} isEmpty={data => !data.items.length} emptyTitle={ui.obs.no_documents}>{data => <Block title={ui.obs.pages[12]} note={ui.obs.documents_note}>
    <DataTable label={ui.obs.pages[12]} pageSize={15} filterKeys={['owner', 'type', 'status']} footer={<LoadMore query={query} />} defaultSort={{ key: 'created_at', direction: -1 }}
      rows={data.items.map(row => ({ ...row, id: row.doc_id, reason_count: row.status_reason.length }))} rowHref={row => filters.link('documents', { doc: row.doc_id })}
      columns={[
        { key: 'name', label: ui.obs.file_name, render: row => <>{row.name} <DemoBadge show={row.seeded} /></> },
        { key: 'type', label: ui.obs.file_type },
        { key: 'owner', label: ui.obs.file_owner, render: row => <Badge tone={row.owner === 'bank' ? 'info' : 'accent'}>{ui.obs[`owner_${row.owner}`]}</Badge> },
        { key: 'status', label: ui.obs.file_status, render: row => <StatusPill status={row.status} /> },
        { key: 'reason_count', label: ui.obs.file_reasons, render: row => (row.status_reason.length ? <span title={row.status_reason.map(reason => reason.message).join('\n')}>{short(row.status_reason[0].message, 60)}{row.status_reason.length > 1 ? ` +${row.status_reason.length - 1}` : ''}</span> : '–') },
        { key: 'pages', label: ui.obs.file_pages, align: 'right', render: row => <>{row.pages}{row.flagged_pages ? <> <Badge tone="warning">{row.flagged_pages} {ui.obs.flagged_short}</Badge></> : null}</> },
        { key: 'chunks', label: ui.obs.file_chunks, align: 'right' },
        { key: 'preview', label: ui.obs.file_preview, render: row => <Badge tone={row.preview === 'expired' ? 'neutral' : 'success'}>{ui.obs[`preview_state_${row.preview}`]}</Badge> },
        { key: 'created_at', label: ui.obs.col_time, render: row => time(row.created_at) },
        { key: 'expires_at', label: ui.obs.file_expires, render: row => (row.expires_at ? time(row.expires_at) : '–') },
      ]} />
    <Drawer open={!!open} title={ui.obs.document_title} width="1100px" onClose={() => setParams(old => { const next = new URLSearchParams(old); next.delete('doc'); return next; }, { replace: true })}>
      {open && <DocumentById key={open} docId={open} />}
    </Drawer>
  </Block>}</Boundary>;
}
