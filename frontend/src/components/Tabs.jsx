import { useId, useRef, useState } from 'react';
import styles from './Tabs.module.css';

/**
 * Accessible tab strip. tabs: [{id, label, count?, content}]. Arrow keys, Home and End move between tabs;
 * only the active panel is rendered. `onChange` reports the selected id (used to keep a tab in the URL).
 */
export function Tabs({ tabs, active: controlled, onChange, label }) {
  const base = useId(), [own, setOwn] = useState(tabs[0].id), refs = useRef({});
  const active = controlled ?? own;
  const select = id => { setOwn(id); onChange?.(id); refs.current[id]?.focus(); };
  const onKey = (event, index) => {
    const next = { ArrowRight: index + 1, ArrowLeft: index - 1, Home: 0, End: tabs.length - 1 }[event.key];
    if (next === undefined) return;
    event.preventDefault(); select(tabs[(next + tabs.length) % tabs.length].id);
  };
  const current = tabs.find(tab => tab.id === active) || tabs[0];
  return <div className={styles.tabs}>
    <div role="tablist" aria-label={label} className={styles.list}>
      {tabs.map((tab, index) => <button key={tab.id} ref={node => { refs.current[tab.id] = node; }} role="tab" id={`${base}-${tab.id}`} aria-selected={tab.id === current.id} aria-controls={`${base}-panel`}
        tabIndex={tab.id === current.id ? 0 : -1} className={`${styles.tab} ${tab.id === current.id ? styles.active : ''}`} onClick={() => select(tab.id)} onKeyDown={event => onKey(event, index)}>
        {tab.label}{tab.count != null && <span className={styles.count}>{tab.count}</span>}
      </button>)}
    </div>
    <div role="tabpanel" id={`${base}-panel`} aria-labelledby={`${base}-${current.id}`} tabIndex={0} className={styles.panel}>{current.content}</div>
  </div>;
}
