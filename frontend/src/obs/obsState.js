import { createContext, useContext, useEffect, useState } from 'react';
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'react-router';
import ui from '../../../config/ui.json';
import { rangeQuery } from '../components/TimeRangePicker.jsx';
import { evalGet, obsGet, obsPreview } from './obsApi.js';

export const ObsContext = createContext(null);
export const useObs = () => useContext(ObsContext);

// include_eval=1 shows the traces written by evaluation runs, which the dashboards hide by default.
const FILTER_KEYS = ['session_id', 'model', 'tool', 'status', 'outcome', 'intent', 'reason', 'include_eval'];

/**
 * The shared filters live in the URL (?range=24h&model=...&live=1) so every view can be linked, reloaded and
 * reached from a chart or row click. api() gives the query for /api/obs/*; link() builds a URL that keeps them.
 */
export function useFilters() {
  const [params, setParams] = useSearchParams();
  const range = params.get('range') || ui.obs.default_range, from = params.get('from') || '', to = params.get('to') || '';
  const values = Object.fromEntries(FILTER_KEYS.map(key => [key, params.get(key) || '']));
  const key = JSON.stringify([range, from, to, values]);
  const api = () => ({ ...(from && to ? { from, to } : rangeQuery(range)), ...Object.fromEntries(FILTER_KEYS.filter(name => values[name]).map(name => [name, values[name]])) });
  const set = updates => setParams(old => {
    const next = new URLSearchParams(old);
    for (const [name, value] of Object.entries(updates)) (value ? next.set(name, value) : next.delete(name));
    return next;
  }, { replace: true });
  const link = (path, extra = {}) => {
    const next = new URLSearchParams();
    for (const name of ['range', 'from', 'to', ...FILTER_KEYS]) if (params.get(name)) next.set(name, params.get(name));
    for (const [name, value] of Object.entries(extra)) (value ? next.set(name, value) : next.delete(name));
    if (extra.from || extra.to) next.delete('range');
    const query = next.toString();
    return `/observability/${path}${query ? `?${query}` : ''}`;
  };
  return { range, from, to, hasRange: params.has('range') || !!(from && to), live: params.get('live') === '1', ...values, key, api, set, link };
}

const refetch = filters => (filters.live ? ui.obs.live_ms : false);

/** One GET against /api/obs/<path> with the shared filters; `extra` adds or overrides query parameters. */
export function useObsQuery(path, extra = {}) {
  const { token, filters } = useObs();
  return useQuery({ queryKey: ['obs', path, token, filters.key, extra], queryFn: () => obsGet(token, path, { ...filters.api(), ...extra }), refetchInterval: refetch(filters) });
}

/** One GET against /api/eval/<path>. Evaluation results do not depend on the time range, so only the token and the query go in the key. */
export function useEvalQuery(path, params = {}, options = {}) {
  const { token } = useObs();
  return useQuery({ queryKey: ['obs', 'eval', path, token, params], queryFn: () => evalGet(token, path, params), ...options });
}

/** Cursor-paginated list: `items` accumulates, fetchNextPage loads more (the server cursor is opaque). */
export function useObsPages(path, extra = {}) {
  const { token, filters } = useObs();
  return useInfiniteQuery({
    queryKey: ['obs', 'pages', path, token, filters.key, extra], initialPageParam: undefined, refetchInterval: refetch(filters),
    queryFn: ({ pageParam }) => obsGet(token, path, { ...filters.api(), limit: ui.obs.page_size, cursor: pageParam, ...extra }),
    getNextPageParam: last => last.next_cursor || undefined,
    select: data => ({ items: data.pages.flatMap(page => page.items), meta: data.pages[0].meta, catalog: data.pages[0].catalog, cards: data.pages[0].cards, total: data.pages[0].total }),
  });
}

/** One record by id (a trace or a session); not affected by the time range or filters. */
export function useObsDetail(path) {
  const { token } = useObs();
  // A missing record (404) is an answer, not a failure to retry.
  return useQuery({ queryKey: ['obs', 'detail', path, token], queryFn: () => obsGet(token, path), retry: (count, error) => error.status !== 404 && count < 2 });
}

/**
 * One preview by id: an image becomes an object URL (revoked when it is replaced or the component goes away), a table or text preview is `data`.
 * `expired` is true when the stored copy was deleted or never kept; `reason` says which.
 */
export function usePreview(previewId, variant = 'page') {
  const { token } = useObs();
  const query = useQuery({ queryKey: ['obs', 'preview', previewId, variant, token], enabled: !!previewId, retry: false, staleTime: 300000, queryFn: () => obsPreview(token, previewId, variant) });
  const blob = query.data?.blob;
  const [url, setUrl] = useState(null);
  useEffect(() => {
    if (!blob) { setUrl(null); return undefined; }
    const made = URL.createObjectURL(blob);
    setUrl(made);
    return () => URL.revokeObjectURL(made);
  }, [blob]);
  return { ...query, url, kind: query.data?.kind === 'image' ? 'image' : query.data?.data?.kind, data: query.data?.data, expired: query.error?.status === 410, reason: query.error?.reason };
}