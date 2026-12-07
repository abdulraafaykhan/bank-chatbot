"""Stage 4: file previews, OCR check data and retrieval locations (docs/08 section 7b)."""

import json
import sys
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import obs_api, previews
from app.config import ROOT, get_settings
from app.ingest.chunking import chunk_elements
from app.ingest.models import DocumentMeta, utcnow
from app.ingest.parsers import parse_file
from app.ingest.pipeline import Pipeline
from app.uploads import UploadService
from tests.memory_store import MemoryStore
from tests.test_chat_fixes import FakeEmbeddings

sys.path.insert(0, str(ROOT))
from scripts.seed_files import SampleFiles, WRITERS  # noqa: E402
from scripts.seed_traces import Seeder  # noqa: E402

TOKEN = 'test-admin-token'
HEADERS = {'X-Admin-Token': TOKEN}
OWNER = 'sess-preview'


@pytest.fixture
def sandbox(tmp_path, monkeypatch):
    for module in ('pipeline', 'images', 'embeddings'):
        monkeypatch.setattr(f'app.ingest.{module}.ROOT', tmp_path)
    monkeypatch.setattr('app.uploads.ROOT', tmp_path)
    get_settings().observability.enabled = True
    return tmp_path


def upload(store, name='notes.txt', content=b'# Fees\nNEFT is free online.\n'):
    service = UploadService(store, Pipeline(store, embeddings=FakeEmbeddings()))
    attachment = service.save(OWNER, name, content)
    doc_id = store.one('documents', {'owner_key': OWNER})['doc_id']
    return service, attachment, doc_id


# ---------------------------------------------------------------- originals

def test_customer_uploads_off_stores_no_original(sandbox):
    get_settings().observability.previews['customer_uploads'] = 'off'
    store = MemoryStore()
    _, _, doc_id = upload(store)
    assert not previews.root().exists() or not any(previews.root().rglob('original.*'))
    row = store.one('obs_documents', {'doc_id': doc_id})
    assert row['preview'] == 'off' and row['owner'] == 'customer' and previews.original_path(row) is None


def test_original_mode_copies_the_upload_apart_from_the_session_files(sandbox):
    store = MemoryStore()
    service, attachment, doc_id = upload(store)
    stored = previews.root() / 'originals' / doc_id / 'original.txt'
    assert stored.read_bytes() == b'# Fees\nNEFT is free online.\n'
    assert store.one('obs_documents', {'doc_id': doc_id})['preview'] == 'original'
    # The session's own copy and rows go at idle timeout; the preview copy and its row stay.
    service.expire_session(OWNER)
    assert stored.exists() and store.one('obs_documents', {'doc_id': doc_id}) and not store.find('documents', {'owner_key': OWNER})


def test_a_processed_upload_gets_pages_masked_text_and_status(sandbox):
    store = MemoryStore()
    service, attachment, doc_id = upload(store, content=b'# Contact\nCall 9876543221 for help.\n')
    service.process(OWNER, attachment['id'], defer_embeddings=True)
    row = store.one('obs_documents', {'doc_id': doc_id})
    assert row['status'] == 'Ready' and row['counts']['chunks'] > 0 and row['session_id'] == OWNER
    assert '9876543221' not in row['pages'][0]['text'] and '98****21' in row['pages'][0]['text']
    kind, body = previews.get_preview(store, row['pages'][0]['preview_id'])
    # The preview itself is the upload as it was sent (a local demo with fake data); only the stored text is masked.
    assert kind == 'text' and any('9876543221' in line for line in body['lines'])


def test_too_large_original_is_not_copied(sandbox):
    get_settings().observability.previews['max_original_mb'] = 0
    store = MemoryStore()
    _, _, doc_id = upload(store)
    assert store.one('obs_documents', {'doc_id': doc_id})['preview'] == 'off'


def test_obs_files_is_git_ignored():
    lines = {line.strip() for line in (ROOT / '.gitignore').read_text().splitlines()}
    assert 'data/obs_files/' in lines


# ---------------------------------------------------------------- cleanup

def test_cleanup_deletes_expired_files_together_with_their_rows(sandbox):
    store = MemoryStore()
    _, _, doc_id = upload(store)
    row = store.one('obs_documents', {'doc_id': doc_id})
    previews.get_preview(store, row['pages'][0]['preview_id'])
    cached = list((previews.root() / 'previews' / doc_id).glob('*'))
    assert cached and store.one('obs_previews', {'preview_id': f'{doc_id}-p0'})
    assert previews.cleanup(store)['documents'] == 0   # nothing is due yet
    counts = previews.cleanup(store, utcnow() + timedelta(days=previews.settings()['customer_retention_days'] + 1))
    assert counts['documents'] == 1 and not any(previews.root().rglob('*.txt')) and not any(path.exists() for path in cached)
    assert store.one('obs_previews', {'preview_id': f'{doc_id}-p0'}) is None
    assert store.one('obs_documents', {'doc_id': doc_id})['preview'] == 'expired'
    with pytest.raises(previews.PreviewExpired):
        previews.get_preview(store, f'{doc_id}-p0')


def test_cleanup_evicts_oldest_first_when_over_the_size_limit(sandbox):
    store = MemoryStore()
    ids = []
    for number in range(2):
        service = UploadService(store, Pipeline(store, embeddings=FakeEmbeddings()))
        service.save(f'owner-{number}', 'a.txt', b'x' * 5000 + str(number).encode())
        ids.append(store.one('documents', {'owner_key': f'owner-{number}'})['doc_id'])
    store.patch('obs_documents', {'doc_id': ids[0]}, {'$set': {'created_at': utcnow() - timedelta(hours=1)}})
    previews.get_preview(store, f'{ids[1]}-p0')
    previews.settings()['max_total_mb'] = 6000 / 1024 / 1024   # room for one original but not two plus a cached preview
    counts = previews.cleanup(store)
    assert counts['evicted'] >= 1
    assert store.one('obs_documents', {'doc_id': ids[0]})['preview'] == 'expired'
    assert store.one('obs_documents', {'doc_id': ids[1]})['preview'] == 'original'


# ---------------------------------------------------------------- locations and previews per type

@pytest.fixture
def samples(tmp_path):
    get_settings().observability.enabled = True
    seeder = Seeder().run()
    return seeder


def locate(seeder, name):
    return [place for place in seeder.files.places if place['document'] == name]


def test_every_file_type_gets_the_right_kind_of_location(samples):
    kinds = {name: {place['location']['kind'] for place in locate(samples, name)} for name in WRITERS if name != 'sample_card_policy.docx'}
    assert kinds['sample_rate_card.pdf'] == {'page'} and kinds['sample_offers.pptx'] == {'slide'}
    assert kinds['sample_fees.xlsx'] == {'sheet'} and kinds['sample_eligibility.csv'] == {'sheet'}
    assert kinds['sample_savings_faq.md'] == {'lines'} and kinds['sample_fraud_policy.txt'] == {'lines'} and kinds['sample_products.json'] == {'json'}
    # Spreadsheet rows, text lines and the JSON path are exact, not just a page.
    rows = [place['location'] for place in locate(samples, 'sample_fees.xlsx') if place['kind'] == 'table_row']
    assert {'kind': 'sheet', 'sheet': 'Transfers', 'rows': [1, 1]} in rows
    lines = [place['location'] for place in locate(samples, 'sample_fraud_policy.txt')]
    assert {'kind': 'lines', 'start': 2, 'end': 4, 'section': 'Reporting fraud'} in lines
    assert {'kind': 'json', 'path': '$.home_loan'} in [place['location'] for place in locate(samples, 'sample_products.json')]


def test_docx_and_image_locations(tmp_path):
    folder = tmp_path / 'docs'
    folder.mkdir()
    WRITERS['sample_card_policy.docx'](folder / 'policy.docx')
    elements, _, _ = parse_file(folder / 'policy.docx')
    document = {**DocumentMeta(title='Policy').model_dump(), 'doc_id': 'doc_' + 'a' * 24, 'owner_key': 'bank', 'namespace': 'bank', 'filename': 'policy.docx', 'mime': 'docx'}
    _, chunks = chunk_elements(elements, document)
    assert {chunk['location']['kind'] for chunk in chunks} == {'section'} and 'Cheque books' in {chunk['location']['section'] for chunk in chunks}
    from app import locations
    from app.ingest.models import Element
    assert locations.for_element(Element(type='text', content='x', page=1, source_method='ocr'), {'mime': 'png'}) == {'kind': 'image'}
    assert locations.label({'kind': 'sheet', 'sheet': 'Rates', 'rows': [3, 7]}) == 'sheet Rates, rows 3\u20137'


def test_one_preview_is_generated_per_type_and_then_served_from_the_cache(samples):
    store = MemoryStore()
    store.data['obs_documents'] = samples.documents
    seen = {}
    for row in samples.documents:
        if row['preview'] == 'expired':
            continue
        for page in row['pages']:
            seen.setdefault(row['type'], previews.get_preview(store, page['preview_id']))
    assert {name: kind for name, (kind, _) in seen.items()} == {'pdf': 'image', 'xlsx': 'table', 'csv': 'table', 'pptx': 'text', 'docx': 'text', 'md': 'text', 'txt': 'text', 'json': 'text', 'png': 'image'}
    assert seen['pdf'][1][:2] == b'\xff\xd8' and seen['png'][1][:2] == b'\xff\xd8'
    assert seen['xlsx'][1]['columns'] == ['Channel', 'Amount up to', 'Fee'] and seen['xlsx'][1]['rows'][0][0] == 'NEFT online'
    assert seen['json'][1]['lines'][0] == '{' and seen['md'][1]['lines'][0] == '# Savings account FAQ'
    first = next(row for row in samples.documents if row['type'] == 'pdf')
    cached = list((previews.root().parent / 'f' / 'previews').glob('*')) if False else list((previews.root() / 'previews' / first['doc_id']).glob('*.jpg'))
    assert cached and store.one('obs_previews', {'preview_id': first['pages'][0]['preview_id']})['kind'] == 'image'
    # Thumbnails and full size are separate cached renderings of the same page.
    thumb = previews.get_preview(store, first['pages'][0]['preview_id'], 'thumb')[1]
    full = previews.get_preview(store, first['pages'][0]['preview_id'], 'full')[1]
    assert len(thumb) < len(full)


def test_pptx_is_text_only_without_libreoffice(samples, monkeypatch):
    monkeypatch.setattr(previews, 'soffice', lambda: None)
    store = MemoryStore()
    store.data['obs_documents'] = samples.documents
    deck = next(row for row in samples.documents if row['type'] == 'pptx')
    assert previews.kind_of('pptx') == 'text'
    kind, body = previews.get_preview(store, deck['pages'][1]['preview_id'])
    assert kind == 'text' and body['note'] == 'text_only'
    # Title, a table row and the notes of a slide are all there.
    assert body['lines'][0] == 'Card offers' and 'Platinum debit | 5 percent cashback' in body['lines']
    notes = previews.get_preview(store, deck['pages'][0]['preview_id'])[1]['lines']
    assert 'Notes:' in notes and 'Offers run until 31 December.' in notes


def test_pptx_mode_text_never_looks_for_libreoffice(monkeypatch):
    get_settings().observability.previews['pptx_mode'] = 'text'
    monkeypatch.setattr('shutil.which', lambda name: '/usr/bin/soffice')
    assert previews.soffice() is None and previews.kind_of('pptx') == 'text'


def test_ocr_pages_carry_normalised_boxes_confidence_and_fields(samples):
    row = next(row for row in samples.documents if row['name'] == 'statement.pdf')
    page = row['pages'][1]
    item = page['ocr'][0]
    assert page['ocr_summary']['blocks'] == len(item['blocks']) > 0 and 0 < page['ocr_summary']['avg_confidence'] < 1
    assert all(0 <= value <= 1 for block in item['blocks'] for value in block['box']) and all(block['box'][0] < block['box'][2] for block in item['blocks'])
    assert {'match', 'mismatch'} <= {field['match'] for field in item['fields']} and page['flags']
    assert page['ocr_summary']['mismatched'] == 1 and page['ocr_summary']['matched'] > 0


def test_pdf_highlight_finds_the_chunk_on_the_page(samples):
    store = MemoryStore()
    store.data['obs_documents'] = samples.documents
    row = next(row for row in samples.documents if row['type'] == 'pdf' and row['owner'] == 'bank')
    place = next(place for place in locate(samples, 'sample_rate_card.pdf') if place['location']['page'] == 2)
    rects = previews.highlight_rects(row, 1, place['snippet'])
    assert rects and all(0 <= value <= 1 for rect in rects for value in rect)
    assert previews.highlight_rects(row, 1, 'nothing like this is written on the page anywhere') == []


# ---------------------------------------------------------------- API

@pytest.fixture
def client(samples):
    get_settings().secrets.admin_token = SecretStr(TOKEN)
    store = MemoryStore()
    for name, rows in (('obs_traces', samples.traces), ('obs_spans', samples.spans), ('obs_events', samples.events), ('obs_sessions', samples.sessions), ('obs_documents', samples.documents)):
        store.data[name] = rows
    app = FastAPI()
    app.include_router(obs_api.router)
    app.dependency_overrides[obs_api.get_store] = lambda: store
    return SimpleNamespace(http=TestClient(app), seed=samples, store=store)


def get(client, path, **params):
    window = {'from': (utcnow() - timedelta(days=8)).isoformat(), 'to': (utcnow() + timedelta(hours=1)).isoformat()}
    return client.http.get(path, params={**window, **params}, headers=HEADERS)


def test_file_endpoints_reject_a_missing_or_wrong_token(client):
    row = next(row for row in client.seed.documents if row['type'] == 'pdf')
    for path in ('/api/obs/documents', f"/api/obs/documents/{row['doc_id']}", f"/api/obs/previews/{row['pages'][0]['preview_id']}", '/api/obs/retrievals', '/api/obs/retrievals/anything'):
        assert client.http.get(path).status_code == 401
        assert client.http.get(path, headers={'X-Admin-Token': 'wrong'}).status_code == 401
        assert client.http.post(path, headers=HEADERS).status_code == 405


def test_unknown_ids_are_404_and_a_path_is_never_taken_from_the_request(client):
    for path in ('/api/obs/documents/doc_nope', '/api/obs/previews/doc_nope-p0', '/api/obs/previews/' + 'doc_' + '0' * 24 + '-p0', '/api/obs/retrievals/r-none', '/api/obs/previews/..%2F..%2F.env'):
        assert get(client, path).status_code == 404, path
    row = next(row for row in client.seed.documents if row['type'] == 'pdf')
    assert get(client, f"/api/obs/previews/{row['pages'][0]['preview_id']}", variant='../../x').status_code == 404
    # A page that does not exist in a known document is also unknown.
    assert get(client, f"/api/obs/previews/{row['doc_id']}-p99").status_code == 404


def test_preview_endpoint_serves_images_json_and_the_expired_state(client):
    pdf = next(row for row in client.seed.documents if row['type'] == 'pdf' and row['owner'] == 'bank')
    response = get(client, f"/api/obs/previews/{pdf['pages'][0]['preview_id']}")
    assert response.status_code == 200 and response.headers['content-type'] == 'image/jpeg' and response.headers['x-content-type-options'] == 'nosniff' and response.content[:2] == b'\xff\xd8'
    sheet = next(row for row in client.seed.documents if row['type'] == 'xlsx')
    body = get(client, f"/api/obs/previews/{sheet['pages'][0]['preview_id']}").json()
    assert body['kind'] == 'table' and body['columns'][0] == 'Channel'
    expired = next(row for row in client.seed.documents if row['preview'] == 'expired')
    gone = get(client, f"/api/obs/previews/{expired['pages'][0]['preview_id']}")
    assert gone.status_code == 410 and gone.json()['detail'] == 'expired'
    get_settings().observability.previews['max_response_mb'] = 0
    assert get(client, f"/api/obs/previews/{pdf['pages'][0]['preview_id']}").status_code == 413


def test_text_in_a_preview_is_data_never_markup(client, tmp_path):
    doc_id = 'doc_' + 'b' * 24
    path = previews.original_target(doc_id, 'md')
    path.parent.mkdir(parents=True)
    path.write_text('# <script>alert(1)</script>\n<img src=x onerror=alert(1)>\n', encoding='utf-8')
    client.store.data['obs_documents'].append({'doc_id': doc_id, 'name': 'evil.md', 'type': 'md', 'owner': 'customer', 'preview': 'original', 'pages': [{'index': 0, 'label': 'section', 'preview_id': f'{doc_id}-p0'}]})
    response = get(client, f'/api/obs/previews/{doc_id}-p0')
    assert response.headers['content-type'].startswith('application/json') and response.json()['lines'][0] == '# <script>alert(1)</script>'


def test_documents_endpoints_list_filter_and_describe(client):
    items = get(client, '/api/obs/documents', limit=100).json()['items']
    assert {'bank', 'customer'} == {item['owner'] for item in items} and {'pdf', 'pptx', 'xlsx', 'csv', 'md', 'txt', 'json', 'png'} <= {item['type'] for item in items}
    assert all(item['owner'] == 'bank' for item in get(client, '/api/obs/documents', owner='bank', limit=100).json()['items'])
    assert {item['type'] for item in get(client, '/api/obs/documents', type='csv').json()['items']} == {'csv'}
    scan = next(item for item in items if item['name'] == 'statement.pdf')
    detail = get(client, f"/api/obs/documents/{scan['doc_id']}").json()
    assert detail['unredacted'] and detail['available'] and detail['pages'][1]['kind'] == 'image' and detail['pages'][1]['ocr'][0]['blocks']
    bank = get(client, f"/api/obs/documents/{next(item['doc_id'] for item in items if item['type'] == 'pdf' and item['owner'] == 'bank')}").json()
    assert not bank['unredacted']
    old = next(item for item in items if item['preview'] == 'expired')
    assert not get(client, f"/api/obs/documents/{old['doc_id']}").json()['available']


def test_retrievals_list_filters_and_cards(client):
    body = get(client, '/api/obs/retrievals', limit=200).json()
    assert body['total'] > 0 and {'top_documents', 'top_pages', 'never_retrieved'} == set(body['cards'])
    first = body['items'][0]
    assert {'doc_id', 'document', 'chunk_id', 'location', 'label', 'vector_score', 'keyword_score', 'rrf_rank', 'used', 'cited', 'snippet', 'trace_id'} <= set(first)
    window = {'limit': 200}
    cited = get(client, '/api/obs/retrievals', cited='true', **window).json()
    assert cited['items'] and all(item['cited'] for item in cited['items'])
    pdf = get(client, '/api/obs/retrievals', document='rate_card', **window).json()
    assert pdf['items'] and {item['document'] for item in pdf['items']} == {'sample_rate_card.pdf'}
    page = get(client, '/api/obs/retrievals', document='rate_card', location='page 2', **window).json()
    assert page['items'] and all(item['label'] == 'page 2' for item in page['items'])
    assert [item['name'] for item in body['cards']['never_retrieved']] == ['sample_card_policy.docx']


def test_retrieval_detail_shows_the_cited_sentence_the_location_and_the_highlight(client):
    trace = next(row for row in client.seed.traces if row['cited_chunks'])
    detail = get(client, f"/api/obs/retrievals/{trace['trace_id']}").json()
    hit = detail['searches'][0]['hits'][0]
    assert hit['cited'] and hit['number'] == 1 and hit['sentences'] and all('[1]' in sentence for sentence in hit['sentences'])
    assert hit['label'] and hit['text'] and hit['preview']['preview_id'].startswith(hit['doc_id']) and hit['preview']['available']
    assert detail['trace']['assistant_message'] and detail['searches'][0]['query']
    # Whatever the type, the hit says what to mark: boxes on a PDF page, lines, or rows.
    marks = {key for search in detail['searches'] for item in search['hits'] for key in item['highlight']}
    assert marks <= {'rects', 'lines', 'rows'}
