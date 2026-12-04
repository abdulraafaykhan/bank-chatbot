import { Link } from 'react-router';
import { Inbox } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { Button } from '../components/Button.jsx';
import { EmptyState, ErrorState, Skeleton } from '../components/Feedback.jsx';
import styles from './PageState.module.css';

export function PageSkeleton({ rows = 6 }) {
  return <div className={styles.skeleton} aria-busy="true" aria-label={ui.obs.loading}>
    <div className={styles.cards}>{[0, 1, 2, 3].map(index => <Skeleton key={index} height={88} radius="var(--radius-lg)" />)}</div>
    {Array.from({ length: rows }, (_, index) => <Skeleton key={index} height={28} />)}
  </div>;
}

/**
 * Every page goes through this: skeleton while loading, an error with Retry, an empty state, then the content.
 * `query` is a react-query result; `isEmpty(data)` decides when to show the empty state.
 */
export function Boundary({ query, isEmpty, emptyTitle = ui.obs.no_data, emptyHint = ui.obs.no_data_hint, children }) {
  if (query.isPending) return <PageSkeleton />;
  if (query.isError) return <ErrorState title={ui.obs.load_error} message={query.error.message} onRetry={() => query.refetch()} />;
  if (isEmpty?.(query.data)) return <EmptyState icon={Inbox} title={emptyTitle}>{emptyHint}</EmptyState>;
  return children(query.data);
}

/** Marks rows that came from scripts/seed_traces.py so they are never mistaken for real conversations. */
export function DemoBadge({ show }) {
  return show ? <Badge tone="warning" title={ui.obs.demo_hint}>{ui.obs.demo}</Badge> : null;
}

/** Load more for cursor-paginated lists. */
export function LoadMore({ query }) {
  return query.hasNextPage ? <Button size="sm" loading={query.isFetchingNextPage} onClick={() => query.fetchNextPage()}>{ui.obs.load_more}</Button> : null;
}

/** Small heading plus optional note used above a table or chart inside a page. */
export function Block({ title, note, to, toLabel, children }) {
  return <section className={styles.block} aria-label={title}>
    <header><h2>{title}</h2>{to && <Link to={to}>{toLabel}</Link>}</header>
    {note && <p className={styles.note}>{note}</p>}
    {children}
  </section>;
}
