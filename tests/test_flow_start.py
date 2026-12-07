"""A request for a cheque book or debit card starts in code, a side question mid-request keeps it open, and a partial trace explains its limit. Offline, FakeLLM."""
import pytest

from app import obs_queries
from app.chat import Chat
from app.config import get_settings
from app.llm import FakeLLM
from tests.test_gate2 import store, verified  # noqa: F401  (shared fixtures)


def no_llm():
    return FakeLLM(['the model must not be asked'])


STARTS = [
    ('I want to request a chequebook', 'chequebook'),
    ('I need a new cheque book', 'chequebook'),
    ('please order a chequebook', 'chequebook'),
    ('can i get a new cheque book?', 'chequebook'),
    ('apply for a debit card', 'debit_card'),
    ("I'd like a new debit card", 'debit_card'),
    ('new debit card please', 'debit_card'),
    ('I want to order a new card', 'debit_card'),
    ('can you give me a new debit card', 'debit_card'),
]
NOT_STARTS = [
    'how many pages can a cheque book have?',
    'what is the fee for a new debit card',
    'I want to know how many pages a cheque book can have',
    'what is the status of my chequebook request',
    'cancel my debit card request',
    'block my debit card',
    'I want to increase the limit of my debit card',
    'my debit card was stolen, I need a new debit card',
    'I need a new chequebook and a new debit card',
    'show my balance',
    'Can a frozen account request a cheque book?',
    'does a new debit card need a request form',
]


@pytest.mark.parametrize('text,flow', STARTS)
def test_every_trigger_names_a_service_the_tool_is_offered_for(text, flow):
    cfg = get_settings()
    assert Chat._flow_to_start(text) == flow
    assert any(alias in text.lower() for alias in cfg.conversation['flow_words'][flow])


@pytest.mark.parametrize('text', NOT_STARTS)
def test_questions_status_checks_urgent_and_unsupported_requests_do_not_start_a_request(text):
    assert Chat._flow_to_start(text) is None


def test_every_flow_defines_its_trigger_phrases():
    assert all(flow.get('triggers') for flow in get_settings().flows.values())


@pytest.mark.parametrize('text,flow', [STARTS[0], STARTS[5]])
def test_a_verified_customer_gets_the_first_question_without_a_model_call(store, verified, text, flow):
    llm = no_llm()
    result = Chat(store, llm=llm).turn(text, session_id=verified['session_id'])
    first = get_settings().flows[flow]['steps'][0]
    assert result['reply'] == first['question'] and result['tools_called'] == [flow + '_set_slots'] and not llm.calls
    assert result['flow']['flow'] == flow and result['flow']['slots'] == {}
    assert result['options'] == [option['label'] for option in first['options']]


def test_a_guest_gets_the_login_prompt_and_the_request_opens_after_login_without_the_model(store):
    llm = no_llm()
    chat = Chat(store, llm=llm)
    first = chat.turn('I want to request a chequebook')
    assert 'mobile' in first['reply'] and 'account' in first['reply'] and not first['flow'] and not llm.calls
    sid = first['session_id']
    assert chat.turn('9000000001 000000000001', session_id=sid)['state'] == 'AWAITING_OTP'
    done = chat.turn('123456', session_id=sid)
    assert done['state'] == 'VERIFIED' and done['flow']['flow'] == 'chequebook' and done['tools_called'] == ['chequebook_set_slots']
    assert get_settings().flows['chequebook']['steps'][0]['question'] in done['reply'] and not llm.calls


def test_a_request_that_already_names_an_option_opens_the_flow_and_lets_the_agent_read_the_option(store, verified):
    llm = FakeLLM([{'tool_calls': [{'name': 'chequebook_set_slots', 'arguments': {'pages': 40}}]}])
    result = Chat(store, llm=llm).turn('I want a cheque book with 40 pages', session_id=verified['session_id'])
    assert len(llm.calls) == 1 and result['flow']['slots'] == {'pages': 40}
    assert get_settings().flows['chequebook']['steps'][1]['question'] in result['reply']


def test_a_question_does_not_open_a_request_and_still_reaches_the_agent(store, verified):
    llm = FakeLLM(['Cheque books come in 20, 40 or 60 pages.'])
    result = Chat(store, llm=llm).turn('I want to know how many pages a cheque book can have', session_id=verified['session_id'])
    assert result['flow'] is None and len(llm.calls) == 1


def test_a_side_question_is_answered_and_the_request_stays_at_the_same_step(store, verified):
    llm = no_llm()
    chat = Chat(store, llm=llm)
    sid = verified['session_id']
    chat.turn('I want to request a chequebook', session_id=sid)
    asked = chat.turn('how many pages can it have at maximum', session_id=sid)
    cfg = get_settings()
    assert '60' in asked['reply'] and 'maximum' in asked['reply']
    assert asked['reply'].endswith(cfg.flows['chequebook']['steps'][0]['question'])
    assert asked['flow']['flow'] == 'chequebook' and asked['flow']['slots'] == {} and asked['flow']['status'] == 'COLLECTING'
    # One step further: the same question changes nothing and the next question is the delivery one.
    answered = chat.turn('40 pages', session_id=sid)
    assert answered['flow']['slots'] == {'pages': 40}
    again = chat.turn('how many pages can it have at maximum?', session_id=sid)
    assert '60' in again['reply'] and again['reply'].endswith(cfg.flows['chequebook']['steps'][1]['question'])
    assert again['flow']['slots'] == {'pages': 40} and again['flow']['status'] == 'COLLECTING' and not llm.calls
    assert chat.turn('urgent', session_id=sid)['flow']['slots'] == {'pages': 40, 'delivery': 'emergency'}


def test_an_address_typed_during_the_request_is_not_taken_for_a_question(store, verified):
    chat = Chat(store, llm=no_llm())
    sid = verified['session_id']
    chat.turn('I want to request a chequebook', session_id=sid)
    chat.turn('40 pages', session_id=sid)
    chat.turn('normal', session_id=sid)
    result = chat.turn('deliver to my new address Flat 4 Test Road Pune', session_id=sid)
    assert result['flow']['flow'] == 'chequebook' and 'allowed options' not in result['reply']


# ---------------------------------------------------------------- the Why panel for a trace marked partial by a limit

def test_the_why_panel_explains_a_prompt_over_budget_in_plain_words():
    cfg = get_settings()
    assert cfg.agent['prompt_token_budget'] == 1600
    trace = {'status': 'partial', 'outcome': 'answered', 'intent': 'cheque_flow', 'reasons': [], 'limits_hit': ['agent.prompt_token_budget']}
    spans = [{'span_id': 'a', 'name': 'agent step 1', 'type': 'llm', 'status': 'ok', 'attrs': {'prompt_tokens': {'total': 1200}}},
             {'span_id': 'b', 'name': 'agent step 2', 'type': 'llm', 'status': 'ok', 'attrs': {'prompt_tokens': {'total': 1807}}}]
    item, = obs_queries.why(trace, spans)['items']
    assert (item['code'], item['span_id'], item['span_name'], item['severity']) == ('agent.prompt_token_budget', 'b', 'agent step 2', 'warning')
    assert '1807' in item['sentence'] and '1600' in item['sentence'] and 'still produced' in item['sentence']
    assert obs_queries.why({**trace, 'limits_hit': []}, spans)['items'] == []
    assert obs_queries.why({**trace, 'limits_hit': ['agent.unknown_limit']}, spans)['items'] == []
