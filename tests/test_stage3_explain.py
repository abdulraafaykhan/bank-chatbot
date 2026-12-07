"""Stage 3: reason codes set at the point of decision, upload status_reason, Feature health and the Why panel (offline)."""
import re
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

from app import obs, obs_queries
from app.chat import Chat
from app.config import ROOT, get_settings
from app.ingest.models import DocumentMeta, utcnow
from app.ingest.pipeline import Pipeline, status_reasons
from app.llm import FakeLLM
from app.log import log
from app.reasons import upload_reason
from app.uploads import UploadService
from scripts.seed_traces import Seeder
from tests.memory_store import MemoryStore
from tests.test_chat_fixes import FakeEmbeddings
from tests.test_gate2 import call, store, verified  # noqa: F401  (shared fixtures)
from tests.test_stage1_security_reliability import ProviderError

UPLOAD_KEYS = {'code', 'where', 'message', 'severity', 'retryable'}


def traced_turn(chat, message, **kwargs):
    """Run one turn inside a request context and return (result, the trace state, the stored trace document)."""
    with log.request('/api/chat') as state:
        result = chat.turn(message, **kwargs)
    trace, _ = obs.trace_docs(state, '/api/chat', 5.0, get_settings().observability)
    return result, state, trace


# ---------------------------------------------------------------- reason codes at the point of decision

def test_a_decline_carries_outcome_intent_and_reason_and_is_never_ok(store):
    get_settings().router['knowledge_path'] = 'rag_first'
    result, state, trace = traced_turn(Chat(store, llm=FakeLLM(['never asked']), embeddings=FakeEmbeddings()), 'how long are cheque books valid')
    assert result['actions'] and (trace['outcome'], trace['intent'], trace['route']) == ('declined', 'knowledge', 'knowledge')
    assert trace['reason_codes'] == ['no_match']
    # The reason names the span that was open when it was decided, so the dashboard can link to it.
    assert trace['reasons'][0]['span_id'] in {span['span_id'] for span in state['spans']}
    assert trace['status'] == 'partial'


def test_unsupported_and_login_and_code_only_outcomes(store, verified):
    chat = Chat(store, llm=FakeLLM(['never asked']))
    _, _, unsupported = traced_turn(chat, 'increase my card limit', session_id=verified['session_id'])
    assert (unsupported['outcome'], unsupported['intent'], unsupported['reason_codes'], unsupported['status']) == ('unsupported', 'unsupported', ['unsupported_request'], 'partial')
    _, _, balance = traced_turn(chat, 'what is my balance', session_id=verified['session_id'])
    assert (balance['outcome'], balance['intent'], balance['route'], balance['reason_codes'], balance['status']) == ('code_only', 'balance', 'code_only', [], 'ok')
    _, _, guest = traced_turn(chat, 'what is my balance')
    assert guest['intent'] == 'balance' and guest['reason_codes'] == ['auth_required']


def test_a_rate_limit_fallback_records_the_429_the_cooldown_and_the_fallback(store, verified):
    llm = FakeLLM([ProviderError(429, retry_after=7), 'Hello there.'])
    result, state, trace = traced_turn(Chat(store, llm=llm), 'tell me something odd', session_id=verified['session_id'])
    assert result['reply'] == 'Hello there.' and trace['outcome'] == 'answered'
    assert {'rate_limited', 'model_fallback'} <= set(trace['reason_codes']) and trace['fallback_used'] and trace['status'] == 'partial'
    cooldown = next(span for span in state['spans'] if span['type'] == 'cooldown')
    assert next(entry for entry in trace['reasons'] if entry['code'] == 'rate_limited')['span_id'] == cooldown['span_id']


def test_every_failed_model_is_an_error_with_its_reasons(store, verified):
    llm = FakeLLM([TimeoutError(), TimeoutError(), TimeoutError()])
    result, _, trace = traced_turn(Chat(store, llm=llm), 'tell me something odd', session_id=verified['session_id'])
    assert result['reply'] == get_settings().messages['answers']['retry_later']
    assert trace['outcome'] == 'error' and 'model_failed' in trace['reason_codes'] and trace['status'] == 'error'


def test_a_failed_number_check_is_noted_inside_the_verify_span(store, verified):
    llm = FakeLLM(['Rate 99.9%', 'NO_ANSWER'])
    _, state, trace = traced_turn(Chat(store, llm=llm), 'what is the interest rate', session_id=verified['session_id'])
    verify = next(span for span in state['spans'] if span['name'] == 'number check')
    entry = next(item for item in trace['reasons'] if item['code'] == 'number_check_failed')
    assert entry['span_id'] == verify['span_id'] and trace['outcome'] == 'declined'


def test_every_reason_code_used_in_source_is_explained_in_config():
    cfg = get_settings().reasons
    source = '\n'.join(path.read_text(encoding='utf-8') for path in (ROOT / 'app').rglob('*.py'))
    noted = set(re.findall(r"(?:reasons\.|\b)note\('([a-z_]+)'", source)) | set(re.findall(r"note\('([a-z_]+)' if why", source)) | set(re.findall(r"else '([a-z_]+)', model=model\)", source))
    assert noted and noted <= set(cfg['turn_reasons']), noted - set(cfg['turn_reasons'])
    assert set(cfg['decline_codes'].values()) <= set(cfg['turn_reasons'])
    assert {'no_match', 'number_check_failed', 'limit_reached', 'token_budget', 'rate_limited', 'model_fallback', 'malformed_tool_call', 'tool_error', 'auth_required', 'guard_phrase', 'upload_not_ready', 'circuit_open'} <= set(cfg['turn_reasons'])
    assert all(meta['sentence'].strip() and meta['severity'] in {'info', 'warning', 'danger'} for meta in cfg['turn_reasons'].values())
    assert len(cfg['intents']) == 14 and set(cfg['outcomes']) == {'answered', 'declined', 'handoff', 'unsupported', 'code_only', 'error'}


# ---------------------------------------------------------------- uploads: status_reason

def test_status_reason_shape_for_every_configured_code():
    cfg = get_settings().reasons
    assert {'vlm_rate_limited', 'vlm_quota_exhausted', 'vlm_timeout', 'vlm_bad_json', 'image_too_large', 'ocr_low_confidence', 'numeric_disagreement', 'truncated_table', 'unreadable_image', 'page_unreadable', 'vlm_page_limit', 'parse_error'} <= set(cfg['upload_reasons'])
    for code in cfg['upload_reasons']:
        entry = upload_reason(code, 'page 2')
        assert set(entry) == UPLOAD_KEYS and entry['where'] == 'page 2' and entry['message'] and entry['severity'] in {'info', 'warning', 'danger'} and isinstance(entry['retryable'], bool)
    assert set(cfg['flag_codes'].values()) <= set(cfg['upload_reasons'])
    # A reader failure is retryable, a blurry picture is not.
    assert upload_reason('vlm_bad_json')['retryable'] and not upload_reason('unreadable_image')['retryable']


def test_status_reasons_from_one_image_result():
    result = {'method': 'vlm', 'classification': 'table', 'confidence': 0.9, 'failure': None,
              'flags': ['truncated', 'numeric_disagreement:0:1', 'numeric_disagreement:2:0', 'numeric_disagreement:2:1', 'unreadable_image']}
    found = {entry['code']: entry for entry in status_reasons(2, result)}
    assert set(found) == {'truncated_table', 'numeric_disagreement', 'unreadable_image'} and all(set(entry) == UPLOAD_KEYS for entry in found.values())
    assert found['numeric_disagreement']['where'] == 'page 2, 3 values' and found['truncated_table']['where'] == 'page 2'
    # A failed reader explains an unreadable image, so it is not reported twice.
    failed = status_reasons(1, {**result, 'flags': ['unreadable_image'], 'failure': 'vlm_rate_limited'})
    assert [entry['code'] for entry in failed] == ['vlm_rate_limited']
    low = status_reasons(1, {'method': 'ocr', 'classification': 'paragraph', 'confidence': 0.4, 'flags': []})
    assert [entry['code'] for entry in low] == ['ocr_low_confidence']


class Unreadable:
    """An image cascade that could not read the picture because the model's JSON was bad."""
    def extract(self, *args, **kwargs):
        return {'text': 'x', 'structured': None, 'method': 'vlm', 'classification': 'table', 'confidence': 0.5, 'flags': ['unreadable_image'], 'needs_review': True, 'failure': 'vlm_bad_json'}


def test_a_partial_upload_stores_status_reason_on_the_document_and_the_trace(tmp_path):
    path = tmp_path / 'scan.png'
    Image.new('RGB', (100, 100), 'white').save(path)
    store = MemoryStore()
    result = Pipeline(store, images=Unreadable()).ingest(path, DocumentMeta(title='scan'), defer_embeddings=True)
    document = store.one('documents', {'doc_id': result['doc_id']})
    codes = {entry['code']: entry for entry in document['status_reason']}
    assert document['processing_state'] == 'partial' and set(codes) == {'vlm_bad_json', 'page_unreadable'}
    assert all(set(entry) == UPLOAD_KEYS for entry in codes.values()) and codes['vlm_bad_json']['retryable'] and codes['vlm_bad_json']['where'] == 'page 1'
    # The ingest trace keeps the same list and its codes, and a partial upload is never "ok".
    state = {'id': 'r-x', 'trace_id': 'r-x-1', 'started_at': utcnow(), 'obs': {'ingest_status': 'Partial', 'status_reason': document['status_reason'], 'session_id': 's'}, 'path': 'upload', 'spans': [], 'upload': {}, 'tokens': {'in': 0, 'out': 0, 'total': 0, 'calls': 0}}
    trace, _ = obs.trace_docs(state, '/api/upload', 5.0, get_settings().observability)
    assert trace['status'] == 'partial' and set(trace['reason_codes']) == {'vlm_bad_json', 'page_unreadable'} and trace['status_reason'][0]['message']


def test_retry_drops_only_the_failed_reads_and_needs_a_retryable_reason():
    store = MemoryStore()
    owner = 'session-1'
    reasons = [upload_reason('vlm_bad_json', 'page 1'), upload_reason('numeric_disagreement', 'page 2')]
    store.data['documents'].append({'doc_id': 'd1', 'owner_key': owner, 'namespace': 'user', 'attachment': {'id': 'a1', 'status': 'Partial', 'status_reason': reasons, 'warnings': ['x']}, 'status_reason': reasons,
                                    'expires_at': utcnow() + timedelta(hours=1), 'processing_state': 'partial', 'job': {'state': 'done', 'stage': 'embed'}})
    store.data['extractions'] += [{'extraction_id': 'bad', 'doc_id': 'd1', 'owner_key': owner, 'flags': ['unreadable_image'], 'result': {'failure': 'vlm_bad_json'}},
                                  {'extraction_id': 'good', 'doc_id': 'd1', 'owner_key': owner, 'flags': [], 'result': {}}]
    store.data['chunks'].append({'chunk_id': 'c1', 'doc_id': 'd1', 'owner_key': owner})
    card = UploadService(store, pipeline=SimpleNamespace()).retry(owner, 'a1')
    assert card['status'] == 'Processing' and card['status_reason'] == []
    assert [row['extraction_id'] for row in store.data['extractions']] == ['good'] and not store.data['chunks']
    document = store.one('documents', {'doc_id': 'd1'})
    assert document['processing_state'] == 'needs_retry' and document['job']['stage'] == 'parse' and document['status_reason'] == []
    # Nothing left that trying again can fix: refused.
    with pytest.raises(ValueError):
        UploadService(store, pipeline=SimpleNamespace()).retry(owner, 'a1')


# ---------------------------------------------------------------- dashboard: Feature health, Why, markers

def turn_row(intent, outcome, ms, tokens, **extra):
    return {'intent': intent, 'outcome': outcome, 'duration_ms': ms, 'tokens_in': tokens, 'status': 'ok', **extra}


def test_feature_health_aggregates_per_intent():
    rows = [turn_row('knowledge', 'answered', 100, 600), turn_row('knowledge', 'declined', 300, 200), turn_row('knowledge', 'answered', 200, 400), turn_row('knowledge', 'error', 900, 0),
            turn_row('balance', 'code_only', 5, 0), turn_row('balance', 'code_only', 7, 0), {'intent': None, 'outcome': None, 'duration_ms': 50, 'tokens_in': 100, 'status': 'error'}]
    table = {row['intent']: row for row in obs_queries.feature_health(rows)}
    assert table['knowledge'] == {'intent': 'knowledge', 'turns': 4, 'answered': 0.5, 'declined': 0.25, 'error': 0.25, 'p50_ms': 200, 'avg_tokens_in': 300}
    assert table['balance']['answered'] == 1.0 and table['balance']['avg_tokens_in'] == 0
    # A turn stored before outcomes existed counts under "other", and as an error when it failed.
    assert table['other']['error'] == 1.0
    assert [row['turns'] for row in obs_queries.feature_health(rows)] == [4, 2, 1]


@pytest.fixture
def seeded():
    seed = Seeder().run()
    data = MemoryStore()
    for name, rows in (('obs_traces', seed.traces), ('obs_spans', seed.spans), ('obs_events', seed.events), ('obs_sessions', seed.sessions), ('obs_config_snapshots', seed.snapshot_docs()), ('obs_documents', seed.documents)):
        data.data[name] = rows
    return SimpleNamespace(store=data, seed=seed)


def window():
    return obs_queries.default_filters(start=utcnow() - timedelta(days=9), end=utcnow() + timedelta(hours=1))


def test_overview_feature_health_and_reason_cards_match_the_seed(seeded):
    body = obs_queries.overview(seeded.store, window())
    turns = [t for t in seeded.seed.traces if t['kind'] == 'turn']
    assert sum(row['turns'] for row in body['feature_health']) == len(turns)
    assert {row['intent'] for row in body['feature_health']} <= set(get_settings().reasons['intents'])
    declined = [t for t in turns if t['outcome'] in {'declined', 'unsupported', 'error'}]
    assert body['decline_reasons'] and body['decline_reasons'][0]['count'] == max(sum(code in t['reason_codes'] for t in declined) for code in {c for t in declined for c in t['reason_codes']})
    assert all(row['sentence'] for row in body['decline_reasons'])
    uploads = [t for t in seeded.seed.traces if t['kind'] == 'ingest' and t['status_reason']]
    assert body['partial_upload_reasons'] and sum(row['count'] for row in body['partial_upload_reasons']) <= sum(len({e['code'] for e in t['status_reason']}) for t in uploads)
    assert all(t['status'] == 'partial' for t in turns if t['outcome'] in {'declined', 'unsupported'})


def test_trace_detail_explains_a_decline_and_marks_the_waterfall(seeded):
    declined = next(t for t in seeded.seed.traces if t['kind'] == 'turn' and 'no_match' in t['reason_codes'])
    body = obs_queries.trace_detail(seeded.store, declined['trace_id'])
    item = next(entry for entry in body['why']['items'] if entry['code'] == 'no_match')
    assert body['why']['outcome'] == 'declined' and item['sentence'] and item['span_id'] in {span['span_id'] for span in body['spans']}
    assert {'span_id': item['span_id'], 'kind': 'decline'} in [{key: marker[key] for key in ('span_id', 'kind')} for marker in body['markers']]
    fallback = next(t for t in seeded.seed.traces if t['kind'] == 'turn' and 'model_fallback' in t['reason_codes'])
    kinds = {marker['kind'] for marker in obs_queries.trace_detail(seeded.store, fallback['trace_id'])['markers']}
    assert {'429', 'cooldown', 'fallback'} <= kinds
    number = next(t for t in seeded.seed.traces if t['kind'] == 'turn' and 'number_check_failed' in t['reason_codes'])
    marker = next(m for m in obs_queries.trace_detail(seeded.store, number['trace_id'])['markers'] if m['kind'] == 'number_check')
    assert '99.9' in marker['detail']


def test_upload_reasons_appear_in_the_why_panel_and_ingestion_jobs(seeded):
    upload = next(t for t in seeded.seed.traces if t['kind'] == 'ingest' and t['status_reason'])
    why = obs_queries.trace_detail(seeded.store, upload['trace_id'])['why']
    assert {entry['code'] for entry in why['items']} == {entry['code'] for entry in upload['status_reason']} and all(entry['sentence'] for entry in why['items'])
    jobs = obs_queries.ingestion(seeded.store, window())['jobs']
    job = next(job for job in jobs if job['trace_id'] == upload['trace_id'])
    assert job['status_reason'] == upload['status_reason'] and job['retryable'] == any(entry['retryable'] for entry in upload['status_reason'])
    assert any(job['retried'] for job in jobs)


def test_llm_page_causes_cooldowns_components_and_paths(seeded):
    body = obs_queries.llm(seeded.store, window())
    assert any(model['causes'] for model in body['models']) and body['cooldowns'] and body['cooldowns'][0]['seconds']
    assert body['token_components'] and set(body['token_components'][0]) >= {'model', 'calls', 'system', 'tool_schemas', 'history', 'tool_results', 'user_message'}
    paths = {row['path']: row for row in body['tokens_by_path']}
    assert set(paths) == set(get_settings().reasons['routes']) and paths['code_only']['avg_tokens_in'] == 0 and paths['agent']['avg_tokens_in'] > 0


def test_trace_filters_by_outcome_intent_and_reason(seeded):
    base = window()
    declined = obs_queries.traces(seeded.store, obs_queries.Filters(**{**base.__dict__, 'outcome': 'declined', 'limit': 200}))
    assert declined['items'] and {row['outcome'] for row in declined['items']} == {'declined'} and 'knowledge' in declined['catalog']['intents']
    reason = obs_queries.traces(seeded.store, obs_queries.Filters(**{**base.__dict__, 'reason': 'no_match', 'limit': 200}))
    assert reason['items'] and all('no_match' in [entry['code'] for entry in row['reasons']] for row in reason['items'])
    both = obs_queries.traces(seeded.store, obs_queries.Filters(**{**base.__dict__, 'intent': 'unsupported', 'limit': 200}))
    assert both['items'] and {row['intent'] for row in both['items']} == {'unsupported'}
