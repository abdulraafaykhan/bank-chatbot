import ui from '../../../config/ui.json';
import styles from './Waterfall.module.css';

// Colour by span family; the type name is always printed too, so colour is never the only signal.
const FAMILY = { llm: 1, llm_attempt: 1, vlm: 1, repair: 1, tool: 2, retrieval: 3, lookup_rate: 3, embed: 3, embed_batch: 3, ocr: 4, vlm_compare: 4, ingest_stage: 5, parse: 5, chunk: 5, db: 6 };
const fmt = value => (value >= 1000 ? `${(value / 1000).toFixed(2)} s` : `${value < 10 ? value.toFixed(1) : Math.round(value)} ms`);

/**
 * Span waterfall: one row per span, indented by depth, with a bar placed by start offset and sized by duration.
 * spans need {span_id, name, type, status, offset_ms, duration_ms, depth}. Rows are buttons; the selected one is aria-pressed.
 * markers: {span_id: [{kind, label, detail?}]} are small labelled flags (retry, fallback, 429, cooldown, limits, number check, decline) shown after the name.
 */
export function Waterfall({ spans, total, selected, onSelect, markers = {} }) {
  const span = Math.max(total, ...spans.map(item => item.offset_ms + item.duration_ms), 1);
  return <div className={styles.waterfall}>
    <div className={styles.axis} aria-hidden="true">{[0, 0.25, 0.5, 0.75, 1].map(part => <span key={part} style={{ left: `${part * 100}%` }}>{fmt(span * part)}</span>)}</div>
    <ul className={styles.rows} aria-label={ui.obs.tab_spans}>
      {spans.map(item => {
        const error = item.status === 'error';
        return <li key={item.span_id}>
          <button type="button" className={`${styles.row} ${selected === item.span_id ? styles.selected : ''}`} aria-pressed={selected === item.span_id} onClick={() => onSelect(item)}
            >
            <span className={styles.label} style={{ paddingLeft: `${item.depth * 12}px` }}>
              <span className={styles.type}>{item.type}</span><span className={styles.name}>{item.name}</span>{error && <span className="visually-hidden">{ui.obs.span_failed}</span>}{(markers[item.span_id] || []).map(marker => <span key={marker.kind} className={`${styles.marker} ${styles['marker_' + marker.kind]}`} data-marker={marker.kind}>{marker.label}{marker.detail ? `: ${marker.detail}` : ''}</span>)}<span className={styles.duration}>{fmt(item.duration_ms)}</span>
            </span>
            <span className={styles.track} aria-hidden="true">
              <i className={`${styles.bar} ${error ? styles.error : styles['family' + (FAMILY[item.type] || 0)]}`} style={{ left: `${(item.offset_ms / span) * 100}%`, width: `max(2px, ${(item.duration_ms / span) * 100}%)` }} />

            </span>
          </button>
        </li>;
      })}
    </ul>
  </div>;
}
