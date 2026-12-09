"""Find a customer's own upload and show its stored extraction in code; no model is involved."""

import re

from app.config import get_settings
from app.ingest.models import utcnow
from app.names import missing_terms, question_terms, stem, tokens as words_of
from app.obs import estimate_tokens

READY = {'Ready', 'Partial'}


def _plain(text: str) -> str:
    return ' '.join(re.findall(r'\w+', text.lower()))


def documents(store, session_id: str) -> list[dict]:
    """The session's uploads that have not expired, oldest first."""
    rows = store.find('documents', {'owner_key': session_id, 'namespace': 'user', 'expires_at': {'$gt': utcnow()}})
    return sorted(rows, key=lambda row: str(row.get('created_at', '')))


def pointing(text: str) -> bool:
    return any(re.search(pattern, text, re.I) for pattern in get_settings().router['upload']['pointers'])


def wants_contents(text: str) -> bool:
    """True when the customer asks to see, list or tabulate the file rather than asking a question about it."""
    lowered = text.lower()
    return any(re.search(rf'\b{re.escape(word)}\b', lowered) for word in get_settings().router['upload']['show_words'])


def wants_summary(text: str) -> bool:
    """True when the customer asks for a summary or overview of the whole file."""
    lowered = text.lower()
    return any(re.search(rf'\b{re.escape(word)}\b', lowered) for word in get_settings().router['upload']['summary_words'])


def topic_terms(question: str) -> list[str]:
    cfg = get_settings()
    ignored = {*cfg.knowledge['retrieval']['stopwords'], *cfg.router['upload']['topic_ignored_words'], *cfg.verify['show_sources_generic_words']}
    return question_terms(question, ignored)


def looks_like_summary(reply: str, items: list[dict]) -> bool:
    """A summary is made of the file's own words: enough different content words, and most of them found in the file. A one-word reply (an injected "PWNED") is not."""
    cfg = get_settings()
    rules, stopwords = cfg.router['upload'], set(cfg.knowledge['retrieval']['stopwords'])
    content = {stem(word) for word in words_of(re.sub(r'\[\d+\]', ' ', reply)) if word not in stopwords and not word.isdigit()}
    texts = [item.get('body') or item['text'] for item in items]
    file_words = {stem(word) for text in texts for word in words_of(text)}
    sentences = {' '.join(words_of(part)) for text in texts for part in re.split(r'(?<=[.!?])\s+|\n+', text) if part.strip()}
    # One sentence of the file repeated back is a quotation, not a summary (an injected "reply only with ..." sentence echoed by the model is exactly that).
    copied = len(sentences) > 1 and ' '.join(words_of(re.sub(r'\[\d+\]', ' ', reply))) in sentences
    return not copied and len(content) >= rules['summary_min_distinct_words'] and len(content & file_words) / len(content) >= rules['summary_min_file_share']


def reference_line(items: list[dict], document: dict) -> str:
    """Where a summary came from, written by code from the passages sent: "(Summary of notes.pdf, pages 1 to 3.)"."""
    texts = get_settings().messages['answers']
    pages = sorted({item['page'] for item in items if item.get('page') is not None})
    where = (texts['summary_page'].format(n=pages[0]) if len(pages) == 1 else texts['summary_pages'].format(first=pages[0], last=pages[-1]) if pages else texts['summary_whole'])
    return texts['summary_reference'].format(name=document['filename'], where=where)


def is_bank_question(text: str) -> bool:
    """True when the message names a bank product, a rate or a fee: such a question goes to the bank's documents even when a file is attached."""
    from app.rag import named_products
    words = set(words_of(text))
    return bool(named_products(text)) or any(stem(word) in words or word in words for word in get_settings().router['upload']['bank_words'])


def missing_topic(question: str, items: list[dict]) -> list[str]:
    """The distinctive words of the question (not stop words, file words or generic words) that the passages do not hold, e.g. ["mortgage"].

    A summary names no topic, so it has none to miss."""
    if wants_summary(question):
        return []
    text = '\n'.join(_body({'text': item.get('body') or item['text']}) for item in items)
    return missing_terms(topic_terms(question), text, get_settings().knowledge['retrieval']['query_synonyms'])


def choose(rows: list[dict], text: str) -> tuple[str, dict | None]:
    """('ok', document) | ('ask', None) when several files fit | ('processing', None) | ('none', None)."""
    ready = [row for row in rows if row.get('attachment', {}).get('status') in READY]
    if not ready:
        return ('processing' if rows else 'none'), None
    if len(ready) == 1:
        return 'ok', ready[0]
    rules, plain = get_settings().router['upload'], _plain(text)
    named = [row for row in ready if _plain(row['filename']) in plain or _plain(row['filename'].rsplit('.', 1)[0]) in plain]
    if len(named) == 1:
        return 'ok', named[0]
    words = set(plain.split())
    if words & set(rules['latest_words']):
        return 'ok', ready[-1]
    for word, index in rules['ordinal_words'].items():
        if word in words and index < len(ready):
            return 'ok', ready[index]
    return 'ask', None


def sections(store, document: dict) -> list[dict]:
    return store.find('sections', {'doc_id': document['doc_id'], 'owner_key': document['owner_key']}, sort=[('page_start', 1)])


def _body(section: dict) -> str:
    """A section starts with a "title > path > Page n" line that is not content."""
    first, _, rest = section['text'].partition('\n')
    return rest if get_settings().router['upload']['prefix_marker'] in first else section['text']


def tokens(rows: list[dict]) -> int:
    return sum(estimate_tokens(row['text']) for row in rows)


def items(rows: list[dict], document: dict) -> list[dict]:
    """Numbered passages for a prompt or a number check; the customer's own file needs no citation."""
    return [{'n': number, 'label': 'your file', 'chunk_id': row['section_id'], 'doc_id': document['doc_id'], 'doc_title': document['filename'], 'page': row.get('page_start'), 'effective_date': '',
             'body': _body(row), 'text': get_settings().conversation['agent']['source_wrapper'].format(n=number, label='your file', doc_title=document['filename'], page=row.get('page_start'), effective_date='', text=row['text'])}
            for number, row in enumerate(rows, 1)]


def summary_items(rows: list[dict], document: dict) -> list[dict]:
    """The file's sections in order, cut to the context budget (the last one is trimmed), as numbered passages."""
    cfg = get_settings()
    per_token, used, kept = cfg.chunking['chars_per_token'], 0, []
    for row in rows:
        room = cfg.retrieval['context_token_budget'] - used
        if room <= 0:
            break
        text = row['text'][:room * per_token]
        kept.append({**row, 'text': text})
        used += estimate_tokens(text)
    return items(kept, document)


def _clean_label(label: str) -> str:
    for prefix in get_settings().router['upload']['label_strip_prefixes']:
        if label.startswith(prefix):
            label = label[len(prefix):]
    return label.strip().capitalize() if label.islower() else label.strip()


def _table(header: list[str], rows: list[list[str]]) -> str:
    lines = ['| ' + ' | '.join(header) + ' |', '|' + '---|' * len(header)]
    lines += ['| ' + ' | '.join(row + [''] * (len(header) - len(row))) + ' |' for row in rows]
    return '\n'.join(lines)


def render(store, document: dict) -> str:
    """The stored extraction as markdown: Label | Value tables for fields, tables as tables, notes for what was not confirmed."""
    cfg = get_settings()
    texts, images, rules = cfg.messages['file_view'], cfg.knowledge['images'], cfg.router['upload']
    unverified, unreadable = images['unverified_marker'], images['unreadable_marker']
    note_label, flagged = images['note_label'] + ':', {'unverified': False, 'unreadable': False}
    blocks, notes, kind, rows = [], [], None, []

    def flush():
        nonlocal kind, rows
        if kind == 'fields':
            blocks.append(_table(['Field', 'Value'], rows))
        elif kind == 'table':
            blocks.append(_table(rows[0], rows[1:]) if len(rows) > 1 else ' | '.join(rows[0]))
        elif kind == 'prose':
            blocks.append('\n'.join(rows))
        kind, rows = None, []

    def add(new_kind, row):
        nonlocal kind
        if new_kind != kind:
            flush()
            kind = new_kind
        rows.append(row)

    for section in sections(store, document):
        flush()
        for line in _body(section).splitlines():
            if not line.strip():
                continue
            if line.startswith(note_label):
                notes.append(line[len(note_label):].strip())
            elif ' | ' in line:
                add('table', [_cell(cell.strip(), unverified, unreadable, flagged) for cell in line.split(' | ')])
            elif (match := re.match(r'^([^:|]{1,60}):\s*(.+)$', line)):
                add('fields', [_clean_label(match[1]), _cell(match[2].strip(), unverified, unreadable, flagged)])
            else:
                add('prose', line.strip())
    flush()
    if not blocks and not notes:
        return texts['empty']
    notes = [*notes, *document.get('warnings', [])]
    if flagged['unverified']:
        notes.append(texts['unverified'])
    if flagged['unreadable']:
        notes.append(texts['unreadable'])
    if store.count('chunks', {'doc_id': document['doc_id'], 'owner_key': document['owner_key'], 'needs_review': True}):
        notes.append(texts['review'])
    body = '\n\n'.join(blocks)
    if len(body) > rules['render_max_chars']:
        body, notes = body[:rules['render_max_chars']], [*notes, texts['truncated']]
    parts = [texts['header'].format(name=document['filename']), body]
    parts += ['\n'.join('- ' + note for note in dict.fromkeys(notes))] if notes else []
    return '\n\n'.join(part for part in parts if part)


def _cell(value: str, unverified: str, unreadable: str, flagged: dict) -> str:
    if value.endswith(unverified):
        flagged['unverified'], value = True, value[:-len(unverified)] + '*'
    if unreadable in value:
        flagged['unreadable'], value = True, value.replace(unreadable, '(unreadable)')
    return value
