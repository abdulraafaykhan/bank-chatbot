import { useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router';
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Search } from 'lucide-react';
import ui from '../../../config/ui.json';
import { IconButton } from './Button.jsx';
import { Input, Select } from './Form.jsx';
import { Skeleton } from './Feedback.jsx';
import styles from './DataTable.module.css';

/**
 * Sortable, searchable, filterable table with a sticky header, client paging and clickable rows.
 * columns: [{key, label, render?(row), align?: 'right', mono?, sortValue?(row), filterValue?(row)}].
 * `filterKeys` lists column keys that get a dropdown of their distinct values. `rowHref(row)` makes the first
 * cell a real link and the whole row clickable. `footer` renders below (for example a Load more button).
 * It scrolls horizontally inside its own wrapper, so narrow screens never overflow the page.
 */
export function DataTable({ columns, rows, label, loading = false, empty, rowHref, searchable = true, pageSize = 10, filterKeys = [], footer, defaultSort }) {
  const navigate = useNavigate();
  const [query, setQuery] = useState(''), [sort, setSort] = useState(defaultSort || null), [page, setPage] = useState(0), [picked, setPicked] = useState({});
  const cell = (column, row) => (column.filterValue ? column.filterValue(row) : row[column.key]);
  const options = useMemo(() => Object.fromEntries(filterKeys.map(key => {
    const column = columns.find(item => item.key === key);
    return [key, [...new Set(rows.map(row => cell(column, row)).filter(value => value != null && value !== ''))].map(String).sort()];
  })), [rows]);
  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    let found = rows.filter(row => Object.entries(picked).every(([key, value]) => !value || String(cell(columns.find(item => item.key === key), row)) === value));
    if (needle) found = found.filter(row => JSON.stringify(row).toLowerCase().includes(needle));
    if (sort) {
      const column = columns.find(item => item.key === sort.key), value = row => (column.sortValue ? column.sortValue(row) : row[column.key]);
      found = [...found].sort((a, b) => ((value(a) ?? '') > (value(b) ?? '') ? 1 : (value(a) ?? '') < (value(b) ?? '') ? -1 : 0) * sort.direction);
    }
    return found;
  }, [rows, query, sort, picked]);
  const pages = Math.max(1, Math.ceil(visible.length / pageSize)), current = Math.min(page, pages - 1);
  const shown = visible.slice(current * pageSize, (current + 1) * pageSize);
  const toggle = key => setSort(old => (old?.key === key ? { key, direction: -old.direction } : { key, direction: 1 }));

  if (loading) return <div className={styles.skeletons} aria-busy="true">{[0, 1, 2, 3].map(index => <Skeleton key={index} height={28} />)}</div>;
  if (!rows.length) return empty || null;
  return <div className={styles.table}>
    {(searchable || filterKeys.length > 0) && <div className={styles.tools}>
      {searchable && <div className={styles.search}><Search size={16} aria-hidden="true" /><Input hideLabel label={`${ui.obs.search} (${label})`} placeholder={ui.obs.search} value={query} onChange={event => { setQuery(event.target.value); setPage(0); }} /></div>}
      {filterKeys.map(key => <Select key={key} hideLabel label={`${ui.obs.filter_by} ${columns.find(item => item.key === key).label}`} value={picked[key] || ''}
        options={[{ value: '', label: `${columns.find(item => item.key === key).label}: ${ui.obs.all}` }, ...options[key].map(value => ({ value, label: value }))]}
        onChange={event => { setPicked(old => ({ ...old, [key]: event.target.value })); setPage(0); }} />)}
    </div>}
    <div className={styles.scroll}>
      <table aria-label={label}>
        <thead><tr>{columns.map(column => <th key={column.key} className={column.align === 'right' ? styles.right : undefined} aria-sort={sort?.key === column.key ? (sort.direction > 0 ? 'ascending' : 'descending') : 'none'}>
          <button className={styles.sortButton} onClick={() => toggle(column.key)}>{column.label}{sort?.key === column.key && (sort.direction > 0 ? <ArrowUp size={12} aria-hidden="true" /> : <ArrowDown size={12} aria-hidden="true" />)}</button>
        </th>)}</tr></thead>
        <tbody>{shown.map((row, index) => <tr key={row.id ?? index} className={rowHref ? styles.clickable : undefined} onClick={rowHref ? event => { if (!event.target.closest('a, button')) navigate(rowHref(row)); } : undefined}>
          {columns.map((column, position) => {
            const content = column.render ? column.render(row) : row[column.key];
            return <td key={column.key} className={`${column.align === 'right' ? styles.right : ''} ${column.mono ? styles.mono : ''}`}>
              {rowHref && position === 0 ? <Link className={styles.link} to={rowHref(row)}>{content}</Link> : content}
            </td>;
          })}
        </tr>)}</tbody>
      </table>
      {!visible.length && <p className={styles.noMatch}>{ui.obs.no_match}</p>}
    </div>
    <div className={styles.pager}>
      <span>{visible.length > pageSize ? ui.obs.rows.replace('{from}', current * pageSize + 1).replace('{to}', Math.min(visible.length, (current + 1) * pageSize)).replace('{total}', visible.length) : (visible.length === 1 ? ui.obs.row_one : ui.obs.row_count.replace('{n}', visible.length))}</span>
      {visible.length > pageSize && <>
        <IconButton icon={ChevronLeft} size="sm" label={ui.obs.prev} disabled={current === 0} onClick={() => setPage(current - 1)} />
        <IconButton icon={ChevronRight} size="sm" label={ui.obs.next} disabled={current >= pages - 1} onClick={() => setPage(current + 1)} />
      </>}
      {footer}
    </div>
  </div>;
}
