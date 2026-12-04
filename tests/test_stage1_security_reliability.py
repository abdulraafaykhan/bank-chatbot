"""Stage 1: logout and execution-time login checks, model breaker, attempt/step counting and fallback hand-over (offline, FakeLLM)."""
import json
from contextlib import contextmanager
from datetime import timedelta
from types import SimpleNamespace

import pytest

from app.agent import Runner
from app.breaker import ModelHealth
from app.chat import Chat
from app.config import get_settings
from app.flows import Flows
from app.ingest.models import utcnow
from app.llm import FakeLLM
from app.session import Sessions
from app.tools.registry import Registry
from tests.test_gate2 import call, store, verified  # noqa: F401  (shared fixtures)

BALANCE = '₹57,600.00'


class ProviderError(Exception):
    """Stands in for an OpenAI/Groq status error: `status_code` and a response carrying headers."""

    def __init__(self, status, text='', retry_after=None):
        super().__init__(text or f'HTTP {status}')
        self.status_code = status
        self.response = SimpleNamespace(headers={'retry-after': str(retry_after)} if retry_after else {})


def stale(session, store):
    session['last_active_at'] = utcnow() - timedelta(minutes=get_settings().session['idle_minutes'] + 1)
    Sessions(store).save(session)
    return session


# ---------------------------------------------------------------- A. logout, idle expiry, new session

PERSONAL = ['show my balance', 'show my statement', 'what are my card details', 'I want a cheque book', 'I need a new debit card']


@pytest.mark.parametrize('message', PERSONAL)
def test_logout_then_every_personal_request_needs_login(store, verified, message):
    llm = FakeLLM([call('get_balance'), call('get_statement', period='last_5'), call('get_card_info')])
    chat = Chat(store, llm=llm)
    logout = chat.turn('logout', session_id=verified['session_id'])
    assert logout['reply'] == get_settings().messages['auth']['logged_out'] and logout['state'] == 'ANONYMOUS' and not llm.calls
    reply = chat.turn(message, session_id=verified['session_id'])
    assert reply['state'] != 'VERIFIED' and 'mobile' in reply['reply']
    assert BALANCE not in reply['reply'] and not reply['tools_called'] and not llm.calls


def test_logout_clears_stored_session_flow_pending_held_and_history(store, verified):
    Flows(store).set_slots(verified, 'chequebook', pages=40, delivery='normal', address={'mode': 'on_file'})
    verified.update(last_submission={'ref_no': 'CB-0000'}, postal_pin='411001', history=[{'role': 'assistant', 'content': f'Your balance is {BALANCE}'}])
    verified['auth']['held'] = [{'text': 'my balance', 'attachments': []}]
    Sessions(store).save(verified)
    assert store.count('pending_actions', {'status': 'pending'}) == 1
    Chat(store, llm=FakeLLM()).turn('Log out.', session_id=verified['session_id'])
    stored = store.one('sessions', {'session_id': verified['session_id']})
    assert stored['auth']['state'] == 'ANONYMOUS' and not stored['auth'].get('user_id') and not stored['auth']['held']
    assert stored['active_flow'] is None and stored['history'] == []
    assert 'last_submission' not in stored and 'postal_pin' not in stored
    assert store.count('pending_actions', {'status': 'pending'}) == 0
    assert BALANCE not in json.dumps(stored['history'], default=str)


def test_logout_while_awaiting_otp_drops_held_messages(store):
    chat = Chat(store, llm=FakeLLM())
    sid = chat.turn('balance 9000000001 000000000001')['session_id']
    assert store.one('sessions', {'session_id': sid})['auth']['held']
    chat.turn('sign out', session_id=sid)
    stored = store.one('sessions', {'session_id': sid})
    assert stored['auth']['state'] == 'ANONYMOUS' and not stored['auth']['held']


def test_logout_phrase_is_code_not_model_text(store, verified):
    # The model would have answered "logged out" and left the session verified (the original bug).
    llm = FakeLLM(["You're logged out."])
    Chat(store, llm=llm).turn('logout', session_id=verified['session_id'])
    assert not llm.calls and store.one('sessions', {'session_id': verified['session_id']})['auth']['state'] == 'ANONYMOUS'


@pytest.mark.parametrize('tool,args', [('get_balance', {}), ('get_statement', {'period': 'last_5'}), ('get_card_info', {}), ('chequebook_set_slots', {'pages': 40}), ('debit_card_set_slots', {'card_type': 'standard'})])
def test_account_tool_refuses_a_guest_at_execution_time(store, verified, tool, args):
    # Even when visibility is bypassed, the tool itself checks the session and starts login.
    Chat(store, llm=FakeLLM()).turn('logout', session_id=verified['session_id'])
    session = store.one('sessions', {'session_id': verified['session_id']})
    result = Registry(session, store, message='my account').tools[tool].invoke(args)
    assert result['code'] == 'NOT_VERIFIED' and 'mobile' in result['display'] and BALANCE not in json.dumps(result)


def test_model_scripted_to_call_balance_after_logout_gets_the_login_prompt(store, verified):
    llm = FakeLLM([call('get_balance')])
    chat = Chat(store, llm=FakeLLM())
    chat.turn('logout', session_id=verified['session_id'])
    # No personal keyword, so code routing sends it to the model, which proposes the tool.
    result = Chat(store, llm=llm).turn('what do I have in there', session_id=verified['session_id'])
    assert BALANCE not in result['reply'] and 'mobile' in result['reply'] and result['state'] != 'VERIFIED'


def test_idle_expiry_requires_login_for_every_account_path(store, verified):
    stale(verified, store)
    registry = Registry(verified, store, message='my balance')
    assert 'get_balance' not in registry.visible()
    assert registry.tools['get_balance'].invoke()['code'] == 'NOT_VERIFIED'
    assert Flows(store).set_slots(verified, 'chequebook', pages=40)['code'] == 'NOT_VERIFIED'
    chat = Chat(store, llm=FakeLLM())
    # The turn boundary was reached with a stale object (no idle sweep): code still refuses.
    result = chat.turn_locked('show my balance', session_id=verified['session_id'])
    assert result['state'] != 'VERIFIED' and BALANCE not in result['reply'] and 'mobile' in result['reply']


def test_idle_expiry_through_turn_deletes_the_session(store, verified):
    stale(verified, store)
    result = Chat(store, llm=FakeLLM()).turn('show my balance', session_id=verified['session_id'])
    assert result['session_id'] != verified['session_id'] and result['state'] != 'VERIFIED' and BALANCE not in result['reply']


def test_new_session_or_tab_is_a_guest(store, verified):
    chat = Chat(store, llm=FakeLLM())
    fresh = chat.turn('show my balance')
    assert fresh['session_id'] != verified['session_id'] and fresh['state'] != 'VERIFIED' and 'mobile' in fresh['reply']
    other = chat.turn('show my balance', session_id='no-such-session')
    assert other['state'] != 'VERIFIED' and BALANCE not in other['reply']


def test_no_model_template_returns_nothing_to_a_guest_or_a_stale_login(store, verified):
    verified['last_submission'] = {'type': 'chequebook', 'ref_no': 'CB-2612-1234', 'expected_by': '2027-01-01', 'slots': {}}
    Sessions(store).save(verified)
    llm = FakeLLM(['Please ask a bank question.', 'Please ask a bank question.'])
    chat = Chat(store, llm=llm)
    # Guest session carrying leftover submission data: "confirm" must not render the success template.
    guest = Sessions(store).load()
    guest['last_submission'] = dict(verified['last_submission'])
    Sessions(store).save(guest)
    assert 'CB-2612-1234' not in chat.turn('confirm', session_id=guest['session_id'])['reply']
    # Same for a login that went idle: the template branch is not reachable.
    stale(verified, store)
    assert 'CB-2612-1234' not in chat.turn_locked('confirm', session_id=verified['session_id'])['reply']


def test_flow_submit_checks_login_in_code(store, verified):
    flows = Flows(store)
    flows.set_slots(verified, 'chequebook', pages=40, delivery='normal', address={'mode': 'on_file'})
    verified['auth']['state'] = 'ANONYMOUS'
    assert flows.submit(verified)['code'] == 'NOT_VERIFIED' and not store.count('requests', {})
    verified['auth']['state'] = 'VERIFIED'
    stale(verified, store)
    assert flows.submit(verified)['code'] == 'NOT_VERIFIED' and not store.count('requests', {})


# ---------------------------------------------------------------- B. breaker, counting, fallback hand-over

def chain():
    cfg = get_settings().models
    return [cfg.agent, *cfg.agent_fallbacks]


def run(store, verified, replies, message='my loan'):
    runner = Runner(FakeLLM(replies))
    registry = Registry(verified, store, message=message)
    tried = []
    real = runner._attempt

    def spy(model, messages, registry, **kwargs):
        tried.append(model)
        return real(model, messages, registry, **kwargs)
    runner._attempt = spy
    return runner, registry, tried, runner.run(verified, message, registry)


EMI = call('emi_calculator', principal_rupees=100000, annual_rate_percent=10, tenure_months=12)


def test_failed_attempts_do_not_count_as_steps_or_tool_calls(store, verified):
    runner, registry, tried, out = run(store, verified, [EMI, ProviderError(429), 'Here is your estimate.'])
    assert out['reply'] == 'Here is your estimate.'
    # One successful tool step on the first model, one failed attempt, one successful answer on the second.
    assert registry.steps == 2 and registry.attempts == 2 and registry.calls == 1
    assert tried == chain()[:2]


def test_step_limit_counts_only_successes(store, verified):
    get_settings().agent['max_steps'] = 2
    # Three failures (one per model) must not use up the two steps; both successes still fit.
    runner, registry, tried, out = run(store, verified, [ProviderError(500), EMI, 'Done.'])
    assert out['reply'] == 'Done.' and registry.steps == 2 and registry.attempts == 2


def test_step_limit_reached_by_successes_declines(store, verified):
    get_settings().agent['max_steps'] = 2
    runner, registry = Runner(FakeLLM()), Registry(verified, store, message='my loan')

    def attempt(model, messages, registry, **kwargs):
        # Two responses came back, then the provider failed (for example the forced final answer): no step is left for a fallback.
        registry.steps = 2
        raise ProviderError(429)
    runner._attempt = attempt
    out = runner.run(verified, 'my loan', registry)
    assert out['reply'] == get_settings().messages['answers']['limit_reached'] and registry.attempts == 1


def test_attempt_cap_is_its_own_limit(store, verified):
    get_settings().agent['max_attempts_per_turn'] = 2
    runner, registry, tried, out = run(store, verified, [TimeoutError(), TimeoutError(), 'late'])
    assert out['reply'] == get_settings().messages['answers']['retry_later']
    assert registry.attempts == 2 and registry.steps == 0 and len(tried) == 2


def test_429_cools_the_model_and_the_next_one_answers_without_sleeping(store, verified, monkeypatch):
    monkeypatch.setattr('time.sleep', lambda seconds: pytest.fail('a rate limit must never sleep'))
    runner, registry, tried, out = run(store, verified, [ProviderError(429, retry_after=7), 'Hello.'])
    assert out['reply'] == 'Hello.' and tried == chain()[:2]
    assert 6 < runner.health.cooling_for(chain()[0]) <= 7
    # Next turn: the cooling model is skipped before anything is sent.
    registry = Registry(verified, store, message='hi')
    runner.llm.replies = iter(['Again.'])
    tried.clear()
    assert runner.run(verified, 'hi', registry)['reply'] == 'Again.' and tried == [chain()[1]]


def test_429_without_retry_after_uses_the_configured_cooldown():
    health = ModelHealth(clock=lambda: 100.0)
    health.failed('m', 429)
    assert health.cooling_for('m') == get_settings().llm.cooldown_seconds


def test_headroom_is_checked_before_sending(store, verified):
    get_settings().llm.model_limits[chain()[0]].tpm = 10
    runner, registry, tried, out = run(store, verified, ['Hello.'])
    assert tried == [chain()[1]] and out['reply'] == 'Hello.' and not runner.health.cooling_for(chain()[0])


def test_requests_and_tokens_per_minute_windows():
    now = [0.0]
    health = ModelHealth(clock=lambda: now[0])
    model = chain()[0]
    limit = get_settings().llm.model_limits[model]
    assert health.refusal(model, limit.tpm + 1) == 'tokens_per_minute'
    for _ in range(limit.rpm):
        health.reserve(model, 1)
    assert health.refusal(model, 1) == 'requests_per_minute'
    now[0] = 61.0
    assert health.refusal(model, 1) is None


def test_repeated_400_and_413_cool_the_model_and_log_a_cooldown_span(monkeypatch):
    spans = []

    @contextmanager
    def span(area, action, **kwargs):
        spans.append((action, kwargs))
        yield
    monkeypatch.setattr('app.breaker.log', SimpleNamespace(span=span))
    health = ModelHealth(clock=lambda: 0.0)
    health.failed('m', 400)
    assert not health.cooling_for('m') and not spans
    health.failed('m', 413)
    assert health.cooling_for('m') == get_settings().llm.bad_request_cooldown_seconds
    assert spans[0][0] == 'model cooldown' and spans[0][1]['type'] == 'cooldown' and spans[0][1]['model'] == 'm'


def test_malformed_tool_call_retries_once_with_the_error_then_falls_back(store, verified):
    error = 'Failed to call a function: bad arguments for emi_calculator'
    runner, registry, tried, out = run(store, verified, [ProviderError(400, error), ProviderError(400, error), 'Fine.'])
    assert tried == [chain()[0], chain()[0], chain()[1]] and out['reply'] == 'Fine.'
    first, retry = (item['messages'][-1]['content'] for item in runner.llm.calls[:2])
    assert 'bad arguments' not in first and 'bad arguments' in retry
    # Two 400s in a row is "repeated": the model is now cooling.
    assert runner.health.cooling_for(chain()[0])


def test_413_trims_context_and_retries_once_on_the_same_model(store, verified):
    verified['history'] = [{'role': 'user', 'content': 'earlier question'}, {'role': 'assistant', 'content': 'earlier answer'}]
    Sessions(store).save(verified)
    runner, registry, tried, out = run(store, verified, [ProviderError(413), 'Short.'])
    assert tried == [chain()[0], chain()[0]] and out['reply'] == 'Short.'
    full, trimmed = (json.dumps(item['messages']) for item in runner.llm.calls[:2])
    assert 'earlier question' in full and 'earlier question' not in trimmed


def test_fallback_model_receives_tool_results_and_does_not_rerun_tools(store, verified):
    # Step 1 runs the calculator, step 2 fails, the next model is handed the result and even repeating the call reuses it.
    runner, registry, tried, out = run(store, verified, [EMI, ProviderError(429), EMI, 'Estimate ready.'])
    assert out['reply'] == 'Estimate ready.' and tried == chain()[:2]
    carried = json.dumps(runner.llm.calls[2]['messages'])
    assert 'already obtained' in carried and 'emi_calculator' in carried and 'EMI:' in carried
    assert registry.calls == 1 and [name for name, _ in registry.results] == ['emi_calculator']
