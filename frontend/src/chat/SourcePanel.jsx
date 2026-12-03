import ui from '../../../config/ui.json';
import { Badge } from '../components/Badge.jsx';
import { Drawer } from '../components/Overlay.jsx';
import { passage } from './Message.jsx';
import styles from './SourcePanel.module.css';

/** Side panel showing the cited passage, its document name and where it came from. `source` is {n, source} from a citation chip. */
export function SourcePanel({ source, onClose }) {
  const item = source?.item;
  const text = passage(item?.text);
  return <Drawer open={!!source} title={ui.source_title.replace('{n}', source?.n ?? '')} onClose={onClose}>
    {item && <div className={styles.body}>
      <h3>{item.doc_title || item.title}</h3>
      <div className={styles.badges}>
        {item.label && <Badge tone="accent">{item.label}</Badge>}
        {item.page != null && <Badge>{ui.page} {item.page}</Badge>}
        {item.version && <Badge>{ui.version} {item.version}</Badge>}
        {item.effective_date && <Badge>{item.effective_date}</Badge>}
      </div>
      {text ? <blockquote className={styles.passage}>{text}</blockquote> : <p className={styles.empty}>{ui.source_empty}</p>}
    </div>}
    {!item && <p className={styles.empty}>{ui.source_empty}</p>}
  </Drawer>;
}
