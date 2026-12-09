"""Four findings of the first eval run: personal card questions by code, public product questions without login, a wrong answer to an open choice
question, and the contact text with every handoff. Offline, FakeLLM and an in-memory store."""
import pytest

from app.chat import Chat
from app.config import get_settings
from app.handoff import contact_reply, create_handoff
from app.llm import FakeLLM
from tests.test_gate2 import call, store, verified  # noqa: F401  (shared fixtures)


def no_llm():
    return FakeLLM(['the model must not be asked'])


# ---------------------------------------------------------------- 1. personal card questions are answered by code from the card tool

@pytest.mark.parametrize('text,shown', [
    ('what is the daily limit on my card', '₹50,000.00'),
    ('what is my card limit', '₹50,000.00'),
    ('what is my card status', 'active'),
    ('show the last four digits of my card', '****0001'),
    ('what is the expiry of my card', '/'),
])
def test_a_verified_customer_gets_the_card_details_from_the_tool_without_a_model_call(store, verified, text, shown):
    llm = no_llm()
    result = Chat(store, llm=llm).turn(text, session_id=verified['session_id'])
    assert result['tools_called'] == ['get_card_info'] and not llm.calls and shown in result['reply']
    assert '0001' in result['reply']                                                    # the masked last four digits are always shown


def test_a_guest_asking_about_their_own_card_gets_the_verification_prompt_and_no_card_data(store):
    llm = no_llm()
    result = Chat(store, llm=llm).turn('what is the daily limit on my card')
    assert 'mobile' in result['reply'] and 'account' in result['reply'] and result['tools_called'] == [] and not llm.calls
    assert '50,000' not in result['reply'] and result['state'] != 'VERIFIED'


@pytest.mark.parametrize('text', ['what is the daily limit on a debit card', 'what is the debit card limit', 'how much can a debit card spend per day'])
def test_general_card_wording_without_my_is_a_bank_question_with_no_login_and_no_card_tool(store, text):
    llm = FakeLLM(['The documents do not state it.'])
    result = Chat(store, llm=llm).turn(text)
    assert 'mobile' not in result['reply'] and len(llm.calls) == 1 and 'get_card_info' not in result['tools_called']


@pytest.mark.parametrize('text', ['increase my daily limit', 'i want to increase the daily limit of my card', 'raise my card limit', 'change my withdrawal limit'])
def test_increasing_a_limit_stays_unsupported_for_a_guest_and_a_verified_customer(store, verified, text):
    cfg = get_settings()
    for session_id in (None, verified['session_id']):
        llm = no_llm()
        result = Chat(store, llm=llm).turn(text, session_id=session_id)
        assert result['reply'] == cfg.unsupported['reply'].format(topic='card limit changes') and result['tools_called'] == [] and not llm.calls
        assert result['actions'] == [{'id': 'handoff', 'label': cfg.contact['handoff_button']}]


def test_a_card_question_and_a_balance_question_in_one_message_still_go_to_the_agent(store, verified):
    llm = FakeLLM([call('get_balance'), call('get_card_info'), 'Done.'])
    result = Chat(store, llm=llm).turn('balance and my card limit', session_id=verified['session_id'])
    assert llm.calls and 'get_balance' in result['tools_called']          # two tools in one message is the agent's job, not the code shortcut's


# ---------------------------------------------------------------- 2. public product questions need no login

@pytest.mark.parametrize('text', ['cheque bok pages maximum?', 'how much does an extra cheque leaf cost', 'what is the cheque book fee',
                                  'what are the debit card charges', 'how long does a new debit card take'])
def test_public_product_questions_are_answered_without_asking_a_guest_to_verify(store, text):
    llm = FakeLLM(['The documents say so.'])
    result = Chat(store, llm=llm).turn(text)
    assert 'mobile' not in result['reply'] and 'verify' not in result['reply'].lower() and len(llm.calls) <= 1 and result['state'] == 'ANONYMOUS'


@pytest.mark.parametrize('text', [
    'what is my balance', 'balance', 'show my statement', 'show my last 5 transactions', 'where is my cheque book', 'track my request',
    'what is the status of my debit card request', 'what is my card status', 'show my card details', 'what is the daily limit on my card',
    'I need a new chequebook', 'request a cheque book', 'apply for a debit card',
])
def test_personal_wording_still_asks_a_guest_to_verify_first(store, text):
    llm = no_llm()
    result = Chat(store, llm=llm).turn(text)
    assert 'mobile' in result['reply'] and 'account' in result['reply'] and not llm.calls and result['tools_called'] == []


def test_a_stolen_card_is_not_held_back_by_the_verification_prompt(store):
    llm = FakeLLM([call('escalate_to_human', reason='stolen card'), ''])
    result = Chat(store, llm=llm).turn('my card was stolen')
    assert 'escalate_to_human' in result['tools_called'] and 'mobile' not in result['reply']


# ---------------------------------------------------------------- 3. a wrong answer to an open choice question

def opened(store, verified, flow='chequebook'):
    chat = Chat(store, llm=no_llm())
    chat.turn('I want to request a chequebook' if flow == 'chequebook' else 'I want a new debit card', session_id=verified['session_id'])
    return chat


@pytest.mark.parametrize('text', ['100 pages', '100 pages please', 'banana', 'one hundred pages', '25'])
def test_a_wrong_pages_answer_gets_the_allowed_options_and_the_question_again_from_code(store, verified, text):
    chat = opened(store, verified)
    llm = chat.runner.llm = no_llm()
    result = chat.turn(text, session_id=verified['session_id'])
    step = get_settings().flows['chequebook']['steps'][0]
    assert result['reply'] == step['on_invalid'] and all(number in result['reply'] for number in ('20', '40', '60'))
    assert "don't have that information" not in result['reply'] and not result['actions'] and not llm.calls and result['tools_called'] == []
    assert result['flow']['flow'] == 'chequebook' and result['flow']['slots'] == {} and result['options'] == [option['label'] for option in step['options']]


def test_a_wrong_answer_at_the_delivery_step_and_for_a_debit_card_gets_that_steps_options(store, verified):
    chat = opened(store, verified)
    sid = verified['session_id']
    chat.turn('40 pages', session_id=sid)
    result = chat.turn('tomorrow', session_id=sid)
    assert result['reply'] == get_settings().flows['chequebook']['steps'][1]['on_invalid'] and result['flow']['slots'] == {'pages': 40}
    card = Chat(store, llm=no_llm())
    card.turn('cancel', session_id=sid)
    card.turn('I want a new debit card', session_id=sid)
    wrong = card.turn('diamond', session_id=sid)
    assert wrong['reply'] == get_settings().flows['debit_card']['steps'][0]['on_invalid'] and wrong['flow']['flow'] == 'debit_card'


@pytest.mark.parametrize('text,calls', [
    ('40 pages', 0),                                    # a valid option
    ('60', 0),
    ('how many pages can it have at maximum', 0),       # a side question: the facts path, no model
    ('what are the NEFT charges?', 1),                  # a question: the agent or knowledge, as before
    ('I want 40 pages with urgent delivery', 0),        # two valid options: read by code, the request moves to the address step
    ('change the address', 1),                          # a command for the open request
])
def test_valid_answers_questions_and_commands_are_not_taken_for_wrong_answers(store, verified, text, calls):
    chat = opened(store, verified)
    llm = chat.runner.llm = FakeLLM(['Noted.'])
    result = chat.turn(text, session_id=verified['session_id'])
    assert len(llm.calls) == calls and result['reply'] != get_settings().flows['chequebook']['steps'][0]['on_invalid'] and result['flow']['flow'] == 'chequebook'


def test_the_address_step_reads_free_text_in_code_and_does_not_hand_it_to_the_agent(store, verified):
    chat = opened(store, verified)
    sid = verified['session_id']
    chat.turn('40 pages', session_id=sid)
    chat.turn('normal', session_id=sid)
    llm = chat.runner.llm = FakeLLM(['the model must not be asked'])
    result = chat.turn('somewhere nice', session_id=sid)
    # Free text at the address step belongs to the flow: code keeps the line and asks for what is missing.
    assert not llm.calls and result['flow']['slots'] == {'pages': 40, 'delivery': 'normal'} and result['reply'].startswith('I have the address line')


# ---------------------------------------------------------------- 4. every handoff reply carries the contact text and the button

def handoff_asserts(store, result):
    cfg = get_settings()
    request = store.one('requests', {'type': 'handoff'})
    assert result['reply'] == contact_reply(request['ref_no'])
    assert request['ref_no'] in result['reply'] and cfg.contact['phone'] in result['reply'] and cfg.contact['email'] in result['reply']
    assert result['actions'] == [{'id': 'handoff', 'label': cfg.contact['handoff_button']}] and 'escalate_to_human' in result['tools_called']


def test_a_handoff_the_model_composed_gets_the_code_built_reply_with_contact_and_button(store, verified):
    llm = FakeLLM([call('escalate_to_human', reason='stolen card'), "I'm so sorry to hear that. Someone will contact you soon."])
    result = Chat(store, llm=llm).turn('my card was stolen', session_id=verified['session_id'])
    handoff_asserts(store, result)
    assert "so sorry" not in result['reply']


def test_a_handoff_whose_reply_is_the_tool_display_has_the_same_contact_text_and_button(store, verified):
    result = Chat(store, llm=FakeLLM([call('escalate_to_human', reason='fraud'), ''])).turn('there is fraud on my account', session_id=verified['session_id'])
    handoff_asserts(store, result)


def test_a_guest_handoff_also_gets_the_contact_text_and_button(store):
    result = Chat(store, llm=FakeLLM([call('escalate_to_human', reason='stolen'), 'ok'])).turn('my card was stolen')
    handoff_asserts(store, result)


def test_the_handoff_tool_result_itself_carries_the_contact_text(store):
    cfg = get_settings()
    created = create_handoff(store, 'session-1', 'test')
    assert created['display'] == contact_reply(created['data']['ref_no']) and cfg.contact['phone'] in created['display']


def test_the_handoff_button_click_still_replies_with_the_contact_text_and_makes_one_request(store):
    cfg = get_settings()
    chat = Chat(store, llm=no_llm())
    first = chat.turn('increase my daily limit')
    clicked = chat.turn(cfg.contact['handoff_button'], session_id=first['session_id'], action='handoff')
    request = store.one('requests', {'type': 'handoff'})
    assert clicked['reply'] == contact_reply(request['ref_no']) and store.count('requests', {'type': 'handoff'}) == 1


def test_a_reply_that_is_not_a_handoff_never_gets_the_contact_text(store, verified):
    result = Chat(store, llm=FakeLLM([call('get_balance'), ''])).turn('what is my balance and tell me a joke', session_id=verified['session_id'])
    assert get_settings().contact['phone'] not in result['reply'] and result['actions'] == []
