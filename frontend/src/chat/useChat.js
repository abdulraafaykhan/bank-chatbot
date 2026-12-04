import { useEffect, useRef, useState } from 'react';
import { api, post, clientId, fileURL, releaseTab, safeText } from '../api.js';
import { useToast } from '../components/Feedback.jsx';
import ui from '../../../config/ui.json';

const IN_PROGRESS = ['Uploading', 'Processing'];

/**
 * All chat behaviour: session start/restore, heartbeat, uploads, the send queue and retries.
 * The view only renders what this returns. Every user action is also reported to /api/ui-event.
 */
export function useChat() {
  const toast = useToast();
  const [session, setSession] = useState(null), [turns, setTurns] = useState([]);
  const [text, setText] = useState(''), [pending, setPending] = useState([]);
  const [busy, setBusy] = useState(false), [error, setError] = useState(''), [preview, setPreview] = useState(null), [blocked, setBlocked] = useState(false);
  const [ended, setEnded] = useState(''), [loadFailed, setLoadFailed] = useState('');
  const requests = useRef(new Map());
  const queue = useRef([]), active = useRef(null), generation = useRef(0), removed = useRef(new Set()), uploads = useRef(new Map()), blobURLs = useRef(new Set());
  const limits = session?.upload_limits;

  // The server ends an idle chat. Keep the transcript on screen and let the customer choose to start again.
  async function expired(err) {
    if (err.code !== 'SESSION_EXPIRED') return false;
    generation.current++; active.current?.controller.abort(); active.current = null; queue.current = [];
    setBusy(false); setEnded(err.message); setError('');
    return true;
  }
  // Another page holds the chat: say so and offer a takeover instead of leaving Send silently dead.
  function lost(err) {
    const second = err.status === 409 && err.message === ui.second_tab;
    if (second) { setError(err.message); setBlocked(true); }
    return second;
  }
  const event = (name, detail = {}) => {
    const version = generation.current;
    if (session && !ended) post('/ui-event', { session_id: session.session_id, event: name, detail }).catch(err => { if (version === generation.current && err.code === 'SESSION_EXPIRED') expired(err); });
  };

  async function start(newChat = false, takeOver = false) {
    const version = ++generation.current;
    setBlocked(false); setEnded(''); setLoadFailed('');
    active.current?.controller.abort(); active.current = null; queue.current = [];
    setBusy(false);
    if (newChat) {
      setSession(null); setTurns([]); setPending([]); setPreview(null); setText('');
      requests.current.clear(); removed.current.clear(); uploads.current.clear();
      for (const url of blobURLs.current) URL.revokeObjectURL(url);
      blobURLs.current.clear();
    }
    setError('');
    try {
      const state = await post('/session', { client_id: clientId, new_chat: newChat, take_over: takeOver });
      const restored = await api('/session');
      if (version !== generation.current) return;
      setSession({ ...state, ...restored }); setTurns(restored.history);
      if (newChat) requests.current.clear();
      setPending(restored.attachments.filter(card => !restored.history.some(turn => turn.attachments.some(sent => sent.id === card.id))));
    } catch (err) {
      if (version === generation.current && !lost(err)) { setError(err.message); setLoadFailed(err.message); }
    }
  }
  useEffect(() => { start(); }, []);
  useEffect(() => { window.addEventListener('pagehide', releaseTab); return () => window.removeEventListener('pagehide', releaseTab); }, []);
  useEffect(() => {
    if (!session || ended) return;
    const version = generation.current;
    const timer = setInterval(() => api('/session').then(state => { if (version === generation.current) setSession(old => ({ ...old, ...state })); }).catch(err => { if (version === generation.current && !lost(err)) expired(err); }), ui.heartbeat_ms);
    return () => clearInterval(timer);
  }, [session?.session_id, ended]);

  // Poll cards that are still uploading or processing until they settle.
  useEffect(() => {
    const cards = [...pending, ...turns.flatMap(turn => turn.attachments || [])];
    const ids = [...new Set(cards.filter(card => !card.local && IN_PROGRESS.includes(card.status)).map(card => card.id))];
    if (!ids.length || !session || ended) return;
    const version = generation.current;
    const timer = setInterval(async () => {
      for (const id of ids) {
        let card;
        try { card = await api(`/upload/${id}`); }
        catch (err) { if (version !== generation.current) return; if (await expired(err)) return; if (err.status !== 404) { setError(err.message); continue; } card = { id, status: ui.expired }; }
        if (version !== generation.current) return;
        const update = old => old.map(item => item.id === id ? { ...item, ...card } : item);
        setPending(update); setTurns(old => old.map(turn => ({ ...turn, attachments: update(turn.attachments || []) })));
        setSession(old => ({ ...old, attachments: update(old.attachments || []) }));
      }
    }, ui.poll_ms);
    return () => clearInterval(timer);
  }, [pending, turns, session?.session_id, ended]);

  async function attach(files) {
    if (!session || ended) return;
    const version = generation.current;
    event('attach', { count: files.length }); setError('');
    if (files.length + pending.length > limits.max_files) { toast(ui.too_many.replace('{count}', limits.max_files)); return; }
    for (const file of files) {
      if (!limits.allowed_extensions.includes(file.name.split('.').pop().toLowerCase())) { toast(`${file.name}: ${ui.bad_type}`); continue; }
      if (file.size > limits.max_mb * 1024 * 1024) { toast(`${file.name}: ${ui.too_large.replace('{size}', limits.max_mb)}`); continue; }
      const localId = crypto.randomUUID(), local = { id: localId, name: file.name, size: file.size, kind: file.type.startsWith('image/') ? 'image' : 'document', status: ui.uploading, local: true, url: URL.createObjectURL(file) };
      blobURLs.current.add(local.url);
      setPending(old => [...old, local]);
      const data = new FormData(); data.append('file', file); data.append('session_id', session.session_id); data.append('client_id', clientId);
      const upload = api('/upload', { method: 'POST', body: data });
      uploads.current.set(localId, upload);
      try {
        const card = await upload;
        if (version !== generation.current) return;
        if (removed.current.has(localId)) { await api(`/upload/${card.id}`, { method: 'DELETE' }); continue; }
        setPending(old => old.map(item => item.id === localId ? card : item));
        setTurns(old => old.map(turn => ({ ...turn, attachments: (turn.attachments || []).map(item => item.id === localId ? card : item) })));
        setSession(old => ({ ...old, attachments: [...old.attachments.filter(item => item.id !== card.id), card] }));
      }
      catch (err) { if (version === generation.current && !await expired(err)) { setPending(old => old.filter(item => item.id !== localId)); toast(`${file.name}: ${err.message}`); } }
    }
  }
  async function remove(card) {
    const version = generation.current;
    event('remove', { attachment_id: card.id });
    if (card.local) { removed.current.add(card.id); setPending(old => old.filter(item => item.id !== card.id)); URL.revokeObjectURL(card.url); return; }
    try {
      await api(`/upload/${card.id}`, { method: 'DELETE' });
      if (version !== generation.current) return;
      setPending(old => old.filter(item => item.id !== card.id));
      setSession(old => ({ ...old, attachments: old.attachments.filter(item => item.id !== card.id) }));
      setTurns(old => old.map(turn => ({ ...turn, attachments: turn.attachments.map(item => item.id === card.id ? { ...item, status: ui.deleted } : item) })));
    }
    catch (err) { if (version === generation.current && !await expired(err)) toast(err.message); }
  }
  // Retry only the images the reader failed on; the server answers with the card (now Processing) and the poll above settles it.
  async function retryFile(card) {
    const version = generation.current;
    event('retry_file', { attachment_id: card.id });
    try {
      const fresh = await post(`/upload/${card.id}/retry`, {});
      if (version !== generation.current) return;
      const update = old => old.map(item => item.id === card.id ? { ...item, ...fresh } : item);
      setPending(update); setTurns(old => old.map(turn => ({ ...turn, attachments: update(turn.attachments || []) })));
      setSession(old => ({ ...old, attachments: update(old.attachments || []) }));
    }
    catch (err) { if (version === generation.current && !await expired(err)) toast(`${card.name}: ${err.message || ui.retry_failed}`); }
  }
  function open(card) {
    event('attachment_open', { attachment_id: card.id });
    if ([ui.expired, ui.failed, ui.deleted].includes(card.status)) return;
    if (card.kind === 'image') setPreview(card); else window.open(card.url || fileURL(card), '_blank', 'noopener,noreferrer');
  }

  async function pump() {
    if (active.current || !queue.current.length) return;
    const job = queue.current.shift(), controller = new AbortController(), running = { controller };
    active.current = running; setBusy(true);
    const valid = () => job.version === generation.current && !controller.signal.aborted;
    setTurns(old => old.map(item => item.id === job.turn.id ? { ...item, queued: false } : item));
    try {
      const cards = [];
      for (const item of job.turn.attachments) {
        let card = item.local ? await uploads.current.get(item.id) : item;
        while (valid() && IN_PROGRESS.includes(card.status)) {
          await new Promise(resolve => setTimeout(resolve, ui.poll_ms));
          if (valid()) card = await api(`/upload/${card.id}`, { signal: controller.signal });
        }
        if (!['Ready', 'Partial'].includes(card.status)) throw new Error(ui.attachment_failed);
        cards.push(card);
      }
      if (!valid()) return;
      const response = await post('/chat', { session_id: job.sessionId, client_id: clientId, message: job.message, attachment_ids: cards.map(card => card.id), request_id: job.turn.id, ...(job.action ? { action: job.action } : {}) }, { signal: controller.signal });
      if (!valid()) return;
      setTurns(old => old.map(item => item.id === job.turn.id ? { ...item, attachments: cards, response, answered_at: new Date().toISOString(), sending: false, queued: false } : item));
      setSession(old => ({ ...old, ...response })); requests.current.delete(job.turn.id);
    } catch (err) {
      if (valid()) {
        lost(err);
        const gone = await expired(err);
        setTurns(old => old.map(item => item.id === job.turn.id ? { ...item, failed: err.message, noRetry: gone, sending: false, queued: false } : item));
      }
    } finally {
      if (active.current === running) { active.current = null; setBusy(false); pump(); }
    }
  }
  async function send(message = text, cards = pending, retryTurn = null, action = null) {
    if (!session || ended || (!message.trim() && !cards.length)) return;
    const id = retryTurn?.id || crypto.randomUUID();
    message = requests.current.get(id) ?? message;
    requests.current.set(id, message);
    const turn = { id, request_id: id, message: safeText(message), attachments: cards, action, sending: true, queued: !!active.current, created_at: retryTurn?.created_at || new Date().toISOString() };
    // Insert first, before fetch, so slow providers cannot hide a sent message.
    setTurns(old => retryTurn ? old.map(item => item.id === id ? turn : item) : [...old, turn]);
    setText(''); setPending([]); setError(''); event('send', { attachments: cards.length });
    queue.current.push({ turn, message, action, sessionId: session.session_id, version: generation.current }); pump();
  }

  return { session, turns, text, setText, pending, busy, error, setError, blocked, ended, loadFailed, preview, setPreview, limits, event, start, attach, remove, open, retryFile, send };
}
