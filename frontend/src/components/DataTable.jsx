import { useMemo, useState } from 'react';
import { ArrowDown, ArrowUp, ChevronLeft, ChevronRight, Search } from 'lucide-react';
import ui from '../../../config/ui.json';
import { IconButton } from './Button.jsx';
import { Input } from './Form.jsx';
import { Skeleton } from './Feedback.jsx';
import styles from './DataTable.module.css';

/**
 * Sortable table with sticky header, optional search, client paging and clickable rows.
 * columns: [{key, label, render?(row), align?: 'right', mono?, sortValue?(row)}]; rows are plain objects.
 * It scrolls horizontally inside its own wrapper, so narrow screens never overflow the page.
 */
export function DataTable({ columns, rows, label, loading = false, empty, onRowClick, searchable = true, pageSize = 10 }) {
  const [query, setQuery] = useState(''), [sort, setSort] = useState(null), [page, setPage] = useState(0);
  const visible = useMemo(() => {
    const needle = query.trim().toLowerCase();
    let found = needle ? rows.filter(row => JSON.stringify(row).toLowerCase().includes(needle)) : rows;
    if (sort) {
      const column = columns.find(item => item.key === sort.key), value = row => column.sortValue ? column.sortValue(row) : row[column.key];
      found = [...found].sort((a, b) => (value(a) > value(b) ? 1 : value(a) < value(b) ? -1 : 0) * sort.direction);
    }
    return found;
  }, [rows, query, sort]);
  const pages = Math.max(1, Math.ceil(visible.length / pageSize)), current = Math.min(page, pages - 1);
  const shown = visible.slice(current * pageSize, (current + 1) * pageSize);
  const toggle = key => setSort(old => (old?.key === key ? { key, direction: -old.direction } : { key, direction: 1 }));

  if (loading) return <div className={styles.skeletons} aria-busy="true">{[0, 1, 2, 3].map(index => <Skeleton key={index} height={28} />)}</div>;
  if (!rows.length) return empty || null;
  return <div className={styles.table}>
    {searchable && <div className={styles.search}><Search size={16} aria-hidden="true" /><Input hideLabel label={ui.obs.search} placeholder={ui.obs.search} value={query} onChange={event => { setQuery(event.target.value); setPage(0); }} /></div>}
    <div className={styles.scroll}>
      <table aria-label={label}>
        <thead><tr>{columns.map(column => <th key={column.key} className={column.align === 'right' ? styles.right : undefined} aria-sort={sort?.key === column.key ? (sort.direction > 0 ? 'ascending' : 'descending') : 'none'}>
          <button className={styles.sortButton} onClick={() => toggle(column.key)}>{column.label}{sort?.key === column.key && (sort.direction > 0 ? <ArrowUp size={12} aria-hidden="true" /> : <ArrowDown size={12} aria-hidden="true" />)}</button>
        </th>)}</tr></thead>
        <tbody>{shown.map((row, index) => <tr key={row.id ?? index} className={onRowClick ? styles.clickable : undefined} onClick={onRowClick && (() => onRowClick(row))}>
          {columns.map(column => <td key={column.key} className={`${column.align === 'right' ? styles.right : ''} ${column.mono ? styles.mono : ''}`}>{column.render ? column.render(row) : row[column.key]}</td>)}
        </tr>)}</tbody>
      </table>
    </div>
    {visible.length > pageSize && <div className={styles.pager}>
      <span>{ui.obs.rows.replace('{from}', current * pageSize + 1).replace('{to}', Math.min(visible.length, (current + 1) * pageSize)).replace('{total}', visible.length)}</span>
      <IconButton icon={ChevronLeft} size="sm" label={ui.obs.prev} disabled={current === 0} onClick={() => setPage(current - 1)} />
      <IconButton icon={ChevronRight} size="sm" label={ui.obs.next} disabled={current >= pages - 1} onClick={() => setPage(current + 1)} />
    </div>}
  </div>;
}
