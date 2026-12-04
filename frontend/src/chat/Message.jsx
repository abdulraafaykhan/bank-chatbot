import Markdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Landmark } from 'lucide-react';
import ui from '../../../config/ui.json';
import { Button } from '../components/Button.jsx';
import { Notice } from '../components/Feedback.jsx';
import { Tooltip } from '../components/Overlay.jsx';
import { AttachmentCards } from './Attachments.jsx';
import styles from './Message.module.css';

const stamp = value => (value ? new Date(value).toLocaleString() : '');

/** Right-aligned customer bubble. The sent message and its file cards stay visible even when the request fails. */
export function UserMessage({ turn, onOpen, onRetry, onFileRetry }) {
  return <article className={styles.user} data-testid="user-message">
    <Tooltip label={ui.message_actions.replace('{time}', stamp(turn.created_at))}>
      <div className={styles.bubble}>
        {turn.message && <p>{turn.message}</p>}
        {turn.queued && <small className={styles.queued}>{ui.queued}</small>}
        <AttachmentCards cards={turn.attachments || []} onOpen={onOpen} onRetry={onFileRetry} />
      </div>
    </Tooltip>
    {/* An ended chat is explained once by the page-level notice, so only retryable failures show here. */}
    {turn.failed && !turn.noRetry && <div className={styles.failed} role="alert"><span>{turn.failed}</span><Button size="sm" onClick={onRetry}>{ui.retry}</Button></div>}
  </article>;
}

/** Assistant reply: Markdown with [n] citation chips, a Sources list, flow option buttons and notices. */
export function AssistantMessage({ turn, latest, chosen, onEvent, onOption, onAction, onSource }) {
  const response = turn.response;
  const citations = response.citations || [];
  const sourceFor = n => citations.find((item, index) => String(item.n || index + 1) === String(n));
  const markdown = response.reply_markdown.replace(/\[(\d+)\]/g, (_, n) => `[${n}](#source-${turn.id}-${n})`);
  const link = ({ href, children }) => {
    if (!href?.startsWith('#source-')) return <a href={href} target="_blank" rel="noopener noreferrer" onClick={() => onEvent('link_open', { href })}>{children}</a>;
    const n = href.split('-').pop();
    return <button type="button" className={styles.chip} aria-label={ui.source_open.replace('{n}', n)} onClick={() => { onEvent('citation_open', { href }); onSource(sourceFor(n), n); }}>{children}</button>;
  };
  return <article className={styles.assistant} data-testid="assistant-message">
    <span className={styles.avatar} aria-hidden="true"><Landmark size={16} /></span>
    <div className={styles.content}>
      <span className="visually-hidden">{ui.assistant_name}</span>
      <Tooltip label={ui.message_actions.replace('{time}', stamp(turn.answered_at || turn.created_at))}>
        <div className={`${styles.bubble} ${styles.prose}`}>
          <Markdown remarkPlugins={[remarkGfm]} components={{ table: props => <div className={styles.tableScroll}><table {...props} /></div>, a: link }}>{markdown}</Markdown>
        </div>
      </Tooltip>
      {!!citations.length && <details className={styles.sources} onToggle={event => onEvent('sources_toggle', { open: event.currentTarget.open })}>
        <summary>{ui.sources} ({citations.length})</summary>
        <ol>{citations.map((source, index) => <li key={`${source.chunk_id}-${index}`}>
          <button type="button" className={styles.sourceButton} onClick={() => { onEvent('citation_open', { source: source.n || index + 1 }); onSource(source, source.n || index + 1); }}>
            <strong>{source.doc_title || source.title}</strong> · {ui.page} {source.page} · {ui.version} {source.version} · {source.effective_date}
          </button>
        </li>)}</ol>
      </details>}
      {!!(response.options?.length || response.actions?.length) && <div className={styles.options} role="group" aria-label={ui.options_label}>
        {response.options?.map(option => <button key={option} type="button" className={`${styles.option} ${chosen === option ? styles.chosen : ''}`} disabled={!latest}
          aria-pressed={chosen === option} onClick={() => { onEvent('option_click', { option }); onOption(option); }}>{option}</button>)}
        {/* Actions are handled by the server in code (not sent as chat text), so they carry an id. */}
        {response.actions?.map(action => <button key={action.id} type="button" className={`${styles.option} ${chosen === action.label ? styles.chosen : ''}`} disabled={!latest}
          aria-pressed={chosen === action.label} onClick={() => { onEvent('action_click', { action: action.id }); onAction(action); }}>{action.label}</button>)}
      </div>}
      {response.notices?.map((notice, index) => <Notice key={index}>{notice}</Notice>)}
    </div>
  </article>;
}

/** Working indicator with a plain-language status line (what the assistant is probably doing). */
export function Typing({ status }) {
  return <div className={styles.assistant} role="status" data-testid="typing">
    <span className={styles.avatar} aria-hidden="true"><Landmark size={16} /></span>
    <div className={`${styles.bubble} ${styles.typing}`}><span className={styles.dots} aria-hidden="true"><i /><i /><i /></span><span>{status}</span></div>
  </div>;
}
