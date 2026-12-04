"""Field-level OCR/VLM comparison: normalisation, the NXTxN slip, the re-read ladder and unchanged table behaviour (fake OCR and model)."""
from types import SimpleNamespace

import pytest

from app.ingest.fields import normalize
from app.ingest.images import ImageCascade
from tests.memory_store import MemoryStore
from tests.test_gate1 import image_fixture


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    # The vision disk cache lives under ROOT/data/test_cache; keep it out of the real folder.
    monkeypatch.setattr('app.ingest.images.ROOT', tmp_path)


def test_amounts_normalise_to_paise():
    same = ['₹1,500.00', 'Rs. 1500', 'INR 1,500.0', '1,5OO.00', 'Rs 1,500.00 debited']
    assert len({normalize('amount', value) for value in same}) == 1 and normalize('amount', same[0]) == 'paise:150000'
    assert normalize('amount', '₹1,500.01') != normalize('amount', same[0])
    assert normalize('amount', '7.10%') == normalize('amount', '7.1 %')


def test_dates_normalise_to_iso():
    for value in ['12/10/2026', '12-10-2026', '12 Oct 2026', '12 October 2026, 10:42 AM', 'Oct 12, 2026', '2026-10-12', '12-Oct-2026']:
        assert normalize('date', value) == '2026-10-12', value
    assert normalize('date', '13/10/2026') != normalize('date', '12/10/2026')


def test_ids_ignore_case_spaces_and_confusables():
    assert normalize('id', 'NXTxN-784219') == normalize('id', 'NXTXN 784219') == normalize('id', 'nxtxn784219')
    assert normalize('id', 'NXT0N-784219') == normalize('id', 'NXTON-784219')     # zero and letter O
    assert normalize('id', 'UTR1234') == normalize('id', 'UTRl234') == normalize('id', 'UTRI234')   # one, l and I
    assert normalize('id', 'NXTXN-784219') != normalize('id', 'NXTXN-784218')
    assert normalize('text', ' Payment   SUCCESS ') == normalize('text', 'payment success')


def block(text, x, y, width=220, confidence=0.99):
    return ([[x, y], [x + width, y], [x + width, y + 25], [x, y + 25]], text, confidence)


def slip(reference='NXTxN-784219'):
    """What local OCR reads from a payment slip: a label block with its value to the right on the same line."""
    return [block('Amount', 20, 40, 120), block('₹1,500.00', 360, 40), block('Date', 20, 100, 120), block('12 Oct 2026', 360, 100),
            block('UTR', 20, 160, 120), block(reference, 360, 160), block('Status', 20, 220, 120), block('Success', 360, 220)]


def vlm_reply(**fields):
    values = {'amount': '1500.00', 'date': '12/10/2026', 'reference': 'NXTXN-784219', 'status': 'Success', **fields}
    return {'structured': {'kind': 'payment_receipt', **{name: {'value': value, 'confidence': 1.0} for name, value in values.items()}}, 'text': 'x', 'status': 'readable'}


def read(owner, first, vlm, rereads=(), answer=None):
    """Run one slip through the cascade; rereads are what OCR returns for each zoomed crop, answer is the single-field reply."""
    store, scripted, asked = MemoryStore(), iter([first, *rereads]), []

    def vision(*args, **kwargs):
        if kwargs.get('local_ocr') == '':
            asked.append(kwargs)
            return {'structured': {'value': answer}, 'status': 'readable'}
        return vlm

    blob, _ = image_fixture(False)
    result = ImageCascade(store, SimpleNamespace(vision=vision), lambda image: next(scripted, [])).extract(blob, owner, mode='online')
    return result, store.one('extractions', {'extraction_id': result['extraction_id']}), asked


def table_of(record):
    return {item['field']: item for item in record['compare']['fields']}


def test_nxtxn_slip_now_agrees_and_confidence_comes_from_ocr():
    result, record, asked = read('s1', slip('NXTxN-784219'), vlm_reply())
    fields = table_of(record)
    assert record['compare']['status'] == 'agree' and record['compare']['disagreed_count'] == 0 and not asked
    assert {item['match'] for item in fields.values()} == {'match'} and set(fields) == {'amount', 'date', 'reference', 'status'}
    assert not result['needs_review'] and result['flags'] == []
    # The model said 1.0 for everything; the stored confidence is the OCR block confidence, and the claim is only kept for debugging.
    assert result['structured']['amount']['confidence'] == 0.99 and result['confidence'] == 0.99
    assert record['vlm']['reported_confidence']['fields']['amount'] == 1.0
    # One output style: "Label: value" lines, no JSON.
    assert 'Reference: NXTXN-784219' in result['text'] and 'Amount: 1500.00' in result['text'] and '{' not in result['text']


def test_reread_settles_a_mismatch_on_either_side_and_the_model_is_asked_last():
    # OCR first read ...218; the zoomed re-read says ...219 (the model was right).
    result, record, asked = read('s2', slip('NXTXN-784218'), vlm_reply(), rereads=[[block('NXTXN-784219', 10, 10)]])
    item = table_of(record)['reference']
    assert item['match'] == 'mismatch' and item['resolved_by'] == 'reread' and item['selected'] == 'NXTXN-784219'
    assert record['compare']['status'] == 'agree' and not asked and not any(flag.startswith('field_mismatch') for flag in result['flags'])
    assert result['structured']['reference']['value'] == 'NXTXN-784219'
    # The re-read agrees with the first OCR instead: OCR wins.
    result, record, _ = read('s3', slip('NXTXN-784218'), vlm_reply(), rereads=[[block('NXTXN-784218', 10, 10)]])
    assert table_of(record)['reference']['resolved_by'] == 'reread' and result['structured']['reference']['value'] == 'NXTXN-784218'
    # Re-read reads nothing: one question to the model; it moves to the OCR value, so that settles it.
    result, record, asked = read('s4', slip('NXTXN-784218'), vlm_reply(), answer='NXTXN-784218')
    assert len(asked) == 1 and table_of(record)['reference']['resolved_by'] == 'vlm_single' and result['structured']['reference']['value'] == 'NXTXN-784218'
    # The model repeats itself and the re-read is empty: flagged, as before.
    result, record, asked = read('s5', slip('NXTXN-784218'), vlm_reply(), answer='NXTXN-784219')
    assert len(asked) == 1 and record['compare']['status'] == 'disagree' and result['needs_review']
    assert 'field_mismatch:reference' in result['flags'] and table_of(record)['reference']['resolved_by'] is None


def test_table_behaviour_is_unchanged():
    blob, blocks = image_fixture()
    vision = lambda *args, **kwargs: {'structured': {'columns': ['Tenure', 'General rate', 'Senior rate'], 'rows': [['12', '7.90%', '7.60%']], 'overall_confidence': 0.5}, 'text': 'x', 'status': 'readable'}
    store = MemoryStore()
    result = ImageCascade(store, SimpleNamespace(vision=vision), lambda image: blocks).extract(blob, 'bank', mode='ingest')
    record = store.one('extractions', {'extraction_id': result['extraction_id']})
    # Same selection and flags as before: the disagreeing cell is nulled and flagged, the agreeing cells stay.
    assert result['structured']['rows'][0] == ['12', None, '7.60%'] and 'unreadable_cell:0:1' in result['flags'] and result['needs_review']
    cells = table_of(record)
    assert cells['row 1 / col General rate']['match'] == 'mismatch' and cells['row 1 / col Tenure']['match'] == 'match'
    assert record['compare']['status'] == 'disagree' and record['compare']['disagreed_count'] == 1
    # The model's self-reported 0.5 is not used; OCR confidence is.
    assert result['confidence'] == 0.99 and record['vlm']['reported_confidence']['overall'] == 0.5
