"""One bounded CrewAI agent per turn, provider fallback and grounded output."""

import json
import os
import re
from datetime import date
from types import SimpleNamespace

# Crew telemetry is unnecessary for banking data; disable it before importing the framework.
for _key in ('CREWAI_TRACING_ENABLED', 'CREWAI_TELEMETRY_ENABLED', 'LITELLM_TELEMETRY'):
    os.environ[_key] = 'false'
os.environ['OTEL_SDK_DISABLED'] = 'true'
os.environ['DO_NOT_TRACK'] = '1'

import httpx
from crewai import Agent, Crew, LLM, Task
from openai import OpenAI

from app.breaker import ModelBusy, ModelHealth, failure_status, retry_after
from app.config import ROOT, get_settings
from app.ingest.models import digest
from app.llm import QuotaGuard, _agent_fallback_error, record_usage
from app.obs import estimate_tokens
from app import reasons
from app.tools.registry import BoundTool
from app.usage import meter, session_context
from app.log import log, mask_text, mask_payload, traced
from app.names import question_terms, term_share
from app.verify import check, canonical_citations

def _count(value) -> int:
    return estimate_tokens(value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, default=str))


def prompt_breakdown(messages, tools, history_tokens=0) -> dict:
    """Estimated input tokens by component; tool results include the assistant's tool-call messages that produced them."""
    system = sum(_count(item.get('content') or '') for item in messages if item['role'] == 'system')
    results = sum(_count(item.get('content') or '') + _count(item.get('tool_calls') or '') for item in messages if item['role'] in {'tool', 'assistant'})
    users = sum(_count(item.get('content') or '') for item in messages if item['role'] == 'user')
    history = min(history_tokens, users)
    parts = {'system': system, 'tool_schemas': _count(tools) if tools else 0, 'history': history, 'tool_results': results, 'user_message': users - history}
    return {**parts, 'total': sum(parts.values()), 'estimated': True}


def note_prompt_size(parts: dict, role: str) -> None:
    """Store the breakdown on the open llm span; the agent path warns when its prompt passes the configured budget."""
    log.attrs(prompt_tokens=parts)
    limit = get_settings().agent['prompt_token_budget']
    if role == 'agent' and parts['total'] > limit:
        log.trace(limits_hit=['agent.prompt_token_budget'])
        log.step('LLM', 'prompt over budget', level='WARNING', estimated_tokens=parts['total'], budget=limit, parts=parts, why='system prompt, tool schemas and history should stay within agent.prompt_token_budget')


class TurnBudgetExceeded(Exception):
    pass


class TurnBudget:
    """Input tokens one turn may spend over every model step and fallback; checked before each step."""

    def __init__(self, limit):
        self.limit, self.spent, self.last, self.stopped = limit, 0, 0, False

    def check(self, prompt_tokens):
        # A later step re-sends the whole conversation, so it is at least as large as the previous one.
        if self.spent + max(prompt_tokens, self.last) > self.limit:
            self.stopped = True
            raise TurnBudgetExceeded()

    def add(self, tokens):
        self.spent, self.last = self.spent + tokens, tokens


class LoggedTransport(httpx.BaseTransport):
    def __init__(self, quota, usage, *, cache=False, sample='', schemas=None, validators=None, role='agent', fallback_from=None, budget=None, health=None, history_tokens=lambda: 0):
        self.role, self.fallback_from, self.budget, self.health, self.history_tokens = role, fallback_from, budget, health, history_tokens
        self.inner = httpx.HTTPTransport()
        self.quota, self.usage = quota, usage
        self.cache, self.sample = cache, sample
        self.schemas = schemas or {}
        self.validators = validators or {}

    def proposals(self, payload):
        result = []
        for choice in payload.get('choices', []):
            for call in choice.get('message', {}).get('tool_calls', []):
                function = call.get('function', {})
                name = function.get('name')
                try:
                    self.validators[name].model_validate(json.loads(function.get('arguments', '{}')))
                    valid = True
                except (KeyError, ValueError):
                    valid = False
                result.append({'name': name, 'schema_valid': valid})
        return result

    def prepare(self, request):
        body = json.loads(request.content)
        body['messages'] = mask_payload(body.get('messages', []))
        # Groq requires an explicit empty properties map on argument-free native tools.
        for tool in body.get('tools', []):
            name = tool['function']['name']
            if name in self.schemas:
                schema = self.schemas[name]
                def expand(value):
                    if isinstance(value, list):
                        return [expand(child) for child in value]
                    if not isinstance(value, dict):
                        return value
                    if '$ref' in value:
                        return expand(schema['$defs'][value['$ref'].split('/')[-1]])
                    options = value.get('anyOf', [])
                    # Optional fields stay optional without the verbose null branch; pydantic still validates every call.
                    if len(options) == 2 and {'type': 'null'} in options:
                        kept = next(option for option in options if option != {'type': 'null'})
                        return expand({**{key: child for key, child in value.items() if key != 'anyOf'}, **kept})
                    return {key: expand(child) for key, child in value.items() if key not in {'$defs', 'title'} and not (key == 'default' and child is None)}
                tool['function']['parameters'] = expand(schema)
                tool['function']['strict'] = False
            parameters = tool['function'].setdefault('parameters', {})
            parameters.setdefault('properties', {})
            if not parameters['properties']:
                parameters.pop('required', None)
        payload = json.dumps(body, ensure_ascii=False).encode()
        from app.prepass import MOBILE, ACCOUNT
        # Independent scan catches any future prompt builder that bypasses the pre-pass.
        for message in body['messages']:
            content = str(message.get('content', ''))
            if MOBILE.search(content) or ACCOUNT.search(content):
                raise ValueError('Unmasked identity in provider prompt')
        return body, payload

    def send(self, outbound, model):
        left = self.health.cooling_for(model) if self.health else 0
        if left:
            # A framework retry right after a 429 is answered from the known cooldown: no request, no quota, no sleeping.
            return httpx.Response(429, headers={'retry-after': str(left)}, content=b'model cooling')
        self.quota.reserve('llm')
        with log.span('LLM', 'CrewAI native request', model=model, type='llm_attempt'):
            response = self.inner.handle_request(outbound)
            response.read()
            log.attrs(http_status=response.status_code)
        return response

    @traced('LLM', 'provider request')
    def handle_request(self, request):
        cfg = get_settings()
        body, payload = self.prepare(request)
        log.annotate(model=body['model'])
        log.attrs(provider='groq', role=self.role, **({'fallback_from': self.fallback_from} if self.fallback_from else {}))
        note_prompt_size(prompt_breakdown(body['messages'], body.get('tools', []), self.history_tokens()), self.role)
        key = digest(payload + self.sample.encode() + str(cfg.conversation['agent']['cache_version']).encode())
        path = ROOT / 'data/test_cache' / f'agent_{digest(session_context.get() or "bank")}_{key}.json'
        if self.cache and path.exists():
            saved = json.loads(path.read_text(encoding='utf-8'))
            self.usage.append({**saved['usage'], 'cached': True, 'tool_proposals': self.proposals(saved['payload'])})
            record_usage(model=body['model'], cached=True)
            return httpx.Response(200, json=saved['payload'], headers=saved.get('headers', {}))
        outbound = httpx.Request(request.method, request.url, headers=request.headers, content=payload, extensions=request.extensions)
        outbound.headers['content-length'] = str(len(payload))
        response = self.send(outbound, body['model'])
        log.step('LLM', 'provider status', status=response.status_code)
        if response.status_code >= 400:
            log.step('LLM', 'provider error', detail=response.text)
            # The OpenAI client raises later; mark the span now so the failed attempt is visible in the trace.
            log.annotate(status='error')
            log.attrs(http_status=response.status_code, error={'type': f'HTTP {response.status_code}', 'message': response.text})
        if response.status_code == 200:
            result = response.json()
            usage = result.get('usage', {})
            message = (result.get('choices') or [{}])[0]
            log.io(input=body['messages'], output=message.get('message'))
            log.attrs(finish_reason=message.get('finish_reason'))
            self.usage.append({**usage, 'cached': False, 'model': body['model'], 'tpm': response.headers.get('x-ratelimit-limit-tokens'), 'tool_proposals': self.proposals(result)})
            reported = 'prompt_tokens' in usage
            if self.budget:
                self.budget.add(usage['prompt_tokens'] if reported else estimate_tokens(payload.decode()))
            counted = meter.add(session_context.get(), body['model'], 'llm', usage.get('prompt_tokens') if reported else estimate_tokens(payload.decode()), usage.get('completion_tokens') if reported else estimate_tokens(json.dumps(message.get('message', {}))), estimated=not reported)
            log.step('LLM', 'token usage', model=body['model'], **counted)
            if self.cache:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(json.dumps({'payload': result, 'usage': self.usage[-1], 'headers': {key: value for key, value in response.headers.items() if key.startswith('x-ratelimit-')}}), encoding='utf-8')
        return response

    def close(self):
        self.inner.close()


def system_prompt(session, registry):
    cfg, blocks = get_settings(), get_settings().prompts['agent_blocks']
    auth = session['auth']
    auth_block = blocks['auth_block']['anonymous']
    if auth['state'] == 'AWAITING_OTP':
        auth_block = blocks['auth_block']['awaiting']
    if registry.verified():
        user = registry.store.one('users', {'user_id': auth['user_id']})
        auth_block = blocks['auth_block']['verified'].format(first_name=user['full_name'].split()[0])
    active = session.get('active_flow')
    flow_block = blocks['flow_block']['none']
    if active:
        definition = cfg.flows[active['flow']]
        if active['status'] == 'AWAITING_CONFIRM':
            flow_block = blocks['flow_block']['confirming'].format(flow_title=definition['title'])
        else:
            step = registry.flows.next_step(session)
            flow_block = blocks['flow_block']['open'].format(flow_title=definition['title'], filled=registry.flows.hide_pin(session, mask_text(json.dumps(active['slots']))), missing=[step['slot']] if step else [], next_question=step['question'] if step else '')
    docs = registry.files()['data']['files']
    docs_block = blocks['docs_block']['some'].format(files=', '.join(str(row['filename']) for row in docs)) if docs else blocks['docs_block']['none']
    prompt = cfg.prompts['agent_system']
    for key, value in {'bank_name': cfg.bank['name'], 'today': date.today().isoformat(), 'auth_block': auth_block, 'flow_block': flow_block, 'docs_block': docs_block}.items():
        prompt = prompt.replace('{{' + key + '}}', str(value))
    return mask_text(prompt)


class Runner:
    def __init__(self, llm=None, *, model=None, cache=False, sample='', quota=None):
        self.llm, self.model, self.cache, self.sample, self.quota = llm, model, cache, sample, quota
        self.usage, self.budget = [], TurnBudget(0)
        # One breaker for the whole app: a model that returned 429 for one customer is skipped for the next one too.
        self.health = ModelHealth()

    def _admit(self, registry, model, tokens):
        """Headroom check and reservation before every request of a turn, not only the first."""
        why = self.health.refusal(model, tokens)
        if why:
            registry.refused = why
            raise ModelBusy(why)
        self.health.reserve(model, tokens)

    def _fake(self, messages, registry, model='scripted'):
        for _ in range(max(0, get_settings().agent['max_steps'] - registry.steps)):
            tokens = estimate_tokens(json.dumps(messages, default=str))
            self.budget.check(tokens)
            self._admit(registry, model, tokens + get_settings().llm.max_output_tokens['agent'])
            with log.span('LLM', 'scripted request', model='scripted'):
                result = self.llm.chat(messages)
            # Only a response that came back counts as a reasoning step; a raised failure above never reaches here.
            registry.steps += 1
            self.budget.add(tokens)
            if isinstance(result, str):
                return result
            outputs = []
            for call in result.get('tool_calls', []):
                tool = registry.tools.get(call['name'])
                output = tool.invoke(call.get('arguments', {})) if tool else {'ok': False, 'code': 'NOT_VERIFIED'}
                outputs.append((call['name'], output))
                messages.append({'role': 'tool', 'content': registry.flows.hide_pin(registry.session, json.dumps(output))})
            display = registry.direct_display(outputs)
            if display:
                return display
            if not result.get('tool_calls'):
                return result.get('text', '')
        return get_settings().conversation['safe']['tool_limit']

    @traced('AGENT', 'native agent')
    def _native(self, model, messages, registry, *, repair=False, fallback_from=None, role='agent'):
        cfg = get_settings()
        client = None
        role = 'repair' if repair else role
        # Any role but the agent is one plain call with no tools: it skips the CrewAI agent and its extra prompt.
        plain = role != 'agent'
        out_cap = cfg.llm.max_output_tokens[role]
        log.annotate(model=model)
        if model.startswith('groq/'):
            transport = LoggedTransport(self.quota or QuotaGuard(), self.usage, cache=self.cache, sample=self.sample, schemas={} if plain else {tool.name: tool.args_schema.model_json_schema() for tool in registry.list()}, validators={} if plain else {tool.name: tool.args_schema for tool in registry.list()}, role=role, fallback_from=fallback_from, budget=self.budget, health=self.health, history_tokens=lambda: registry.history_tokens)
            client = OpenAI(api_key=cfg.secrets.groq_api_key.get_secret_value(), base_url=cfg.conversation['agent']['endpoint'], timeout=cfg.llm.timeout_seconds, max_retries=0, http_client=httpx.Client(transport=transport, timeout=cfg.llm.timeout_seconds))
            llm = LLM(model=model.removeprefix('groq/'), custom_openai=True, base_url=cfg.conversation['agent']['endpoint'], api_key=cfg.secrets.groq_api_key.get_secret_value(), timeout=cfg.llm.timeout_seconds, max_retries=0, temperature=cfg.models.temperature, max_tokens=out_cap)
            llm.model = model.removeprefix('groq/')
            llm._get_sync_client = lambda: client
            assert llm._get_sync_client() is client
        else:
            tools_hint = [] if plain else [{'name': tool.name, 'description': tool.description, 'parameters': tool.args_schema.model_json_schema()} for tool in registry.list()]
            # Native Gemini is available without LiteLLM; keys remain inside the SDK.
            llm = LLM(model=model, api_key=cfg.secrets.gemini_api_key.get_secret_value(), timeout=cfg.llm.timeout_seconds, temperature=cfg.models.temperature, max_tokens=out_cap)
            gemini_call = llm.call
            def guarded_call(*args, **kwargs):
                with log.span('LLM', 'CrewAI native Gemini request', model=model):
                    # Reserved inside the span so the quota headroom is stored on the call it paid for.
                    (self.quota or QuotaGuard()).reserve('llm')
                    log.attrs(provider='gemini', role=role, **({'fallback_from': fallback_from} if fallback_from else {}))
                    note_prompt_size(prompt_breakdown(args[0] if args and isinstance(args[0], list) else [], tools_hint, registry.history_tokens), role)
                    before = llm.get_token_usage_summary()
                    result = gemini_call(*args, **kwargs)
                    # The summary is a pydantic model, not a dict, so this call's tokens are its delta.
                    delta = llm.get_token_usage_summary().delta_since(before)
                    record_usage(SimpleNamespace(usage=delta), model)
                    self.budget.add(getattr(delta, 'prompt_tokens', 0) or estimate_tokens(json.dumps(args, default=str)))
                    return result
            llm.call = guarded_call
        try:
            if plain:
                with log.span('VERIFY' if repair else 'AGENT', 'one repair call' if repair else 'answer call', model=model, type=role):
                    return llm.call(messages)
            original_call = llm.call
            def step_call(*args, **kwargs):
                tokens = estimate_tokens(json.dumps(args or kwargs, default=str))
                self.budget.check(tokens)
                self._admit(registry, model, tokens + out_cap)
                registry.display_start = len(registry.results)
                result = original_call(*args, **kwargs)
                # Counted after the response: a call that raised (429, 400, 413, timeout) is an attempt, not a reasoning step.
                registry.steps += 1
                log.trace_inc('reasoning_steps')
                # Decide from the entire batch so search plus display keeps its write-up.
                registry.display_step = []
                if isinstance(result, list):
                    for call in result:
                        function = call.get('function', call) if isinstance(call, dict) else call.function
                        name = function.get('name') if isinstance(function, dict) else function.name
                        registry.display_step.append(name)
                return result
            llm.call = step_call
            agent = Agent(role=cfg.conversation['agent']['role'], goal=cfg.conversation['agent']['goal'], backstory=messages[0]['content'], llm=llm, tools=registry.list(), allow_delegation=False, verbose=False, max_iter=max(1, cfg.agent['max_steps'] - registry.steps), max_retry_limit=0)
            task = Task(description=messages[-1]['content'], expected_output=cfg.conversation['agent']['expected_output'], agent=agent)
            with log.span('AGENT', 'turn', model=model):
                return str(Crew(agents=[agent], tasks=[task], verbose=False, memory=False, cache=False, tracing=False).kickoff())
        finally:
            if client:
                client.close()

    @staticmethod
    def _nothing_found(registry):
        searches = [(name, result) for name, result in registry.results if name.startswith('search_')]
        # A search the turn limits refused found nothing and says nothing about relevance.
        results = [(name, result) for name, result in registry.results if result['code'] != 'RATE_LIMITED']
        searches = [(name, result) for name, result in results if name.startswith('search_')]
        return bool(results) and len(searches) == len(results) and all(result['data'].get('no_good_match') for _, result in searches)

    def _decline(self, key, code=None, **fields):
        reasons.note(code or get_settings().reasons['decline_codes'].get(key, key))
        reply = get_settings().messages['answers'][key]
        return {'reply': reply.format(**fields) if fields else reply, 'citations': [], 'usage': self.usage, 'offer_handoff': True, 'reason': key}

    def _repair(self, reply, errors, registry):
        """Rewrite the one failing sentence from the passages it cites. None (then a decline) when that is not possible."""
        cfg = get_settings()
        sentences = [part for part in re.split(r'(?<=[.!?])\s+|\n+', reply) if part.strip()]
        failed = [part for part in sentences if any(check(part, registry.results)[1][key] for key in ('numbers', 'citations'))]
        passages = {str(item['n']): item['text'] for _, result in registry.results for item in result.get('data', {}).get('items', [])}
        cited = sorted({n for part in failed for n in re.findall(r'\[(\d+)\]', part) if n in passages})
        if len(failed) != 1 or not cited:
            log.step('VERIFY', 'no repair possible; configured decline', failed=len(failed), cited=len(cited), why='only one failing sentence with cited passages can be repaired')
            return None
        token = cfg.conversation['agent']['repair_decline_token']
        prompt = mask_text(cfg.prompts['repair'].replace('{{bad_numbers}}', json.dumps(errors['numbers'])).replace('{{sentence}}', failed[0]).replace('{{sources}}', '\n'.join(passages[n] for n in cited)).replace('{{decline_token}}', token))
        if self.llm is not None:
            text = self.llm.chat([{'role': 'system', 'content': prompt}])
        else:
            # Reuse the guarded native adapter, never an unmetered repair call; only the sentence and its passages are sent.
            model = next((name for name in self._chain() if not self.health.cooling_for(name)), None)
            if model is None:
                return None
            try:
                text = self._native(model, [{'role': 'user', 'content': prompt}], registry, repair=True)
            except Exception:
                return None
        if not isinstance(text, str) or not text.strip() or token in text:
            return None
        fixed = reply.replace(failed[0], text.strip())
        return fixed if check(fixed, registry.results, registry.cite)[0] else None

    @staticmethod
    def _guard(reply):
        """Remove any sentence holding configured internal tool wording; None when nothing is left."""
        phrases = [phrase.casefold() for phrase in get_settings().messages['guard']['internal_phrases']]
        internal = lambda text: any(phrase in text.casefold() for phrase in phrases)
        lines = [' '.join(part for part in re.split(r'(?<=[.!?])\s+', line) if not internal(part)) if internal(line) else line for line in reply.split('\n')]
        return '\n'.join(lines).strip() or None

    def _chain(self):
        cfg = get_settings()
        return [self.model] if self.model else [cfg.models.agent, *cfg.models.agent_fallbacks]

    def _attempt(self, model, messages, registry, *, fallback_from, role='agent'):
        if self.llm is not None:
            return self._fake(messages, registry, model)
        return self._native(model, messages, registry, fallback_from=fallback_from, role=role)

    @staticmethod
    def _carried(registry, trimmed):
        """Tool results a failed model already obtained, so the next model answers from them instead of running the tools again."""
        cfg = get_settings()
        lines = [f"{name}: {registry.flows.hide_pin(registry.session, json.dumps(BoundTool._model_view(mask_payload(result)), ensure_ascii=False, default=str))}"
                 for name, result in registry.results if result['code'] == 'OK']
        if not lines:
            return ''
        text = cfg.conversation['agent']['carried_results'].format(results='\n'.join(lines))
        # A 413 retry keeps only as much result text as the turn's context budget allows.
        return text[:cfg.retrieval['turn_context_tokens'] * cfg.chunking['chars_per_token']] if trimmed else text

    def _messages(self, session, registry, message, *, note='', trimmed=False):
        cfg = get_settings()
        history, used = [], 0
        for item in reversed([] if trimmed else session.get('history', [])[-cfg.session['history_turns'] * 2:]):
            cost = len(item['content']) // cfg.chunking['chars_per_token']
            if used + cost > cfg.conversation['agent']['history_token_budget']:
                break
            history.insert(0, item)
            used += cost
        # Plain role lines cost fewer tokens than a Python list repr of dicts.
        lines = '\n'.join(f"{item['role']}: {item['content']}" for item in history)
        registry.history_tokens = estimate_tokens(lines)
        carried = self._carried(registry, trimmed)
        task = cfg.conversation['agent']['task'].format(history=lines, message=message) + ('\n' + carried if carried else '') + note
        return [{'role': 'system', 'content': system_prompt(session, registry)}, {'role': 'user', 'content': mask_text(task)}]

    def _ask(self, session, registry, build, *, role='agent'):
        """Walk the model chain. Failed attempts spend `agent.max_attempts_per_turn`, never reasoning steps or tool calls. None when no model answered.

        `build(note, trimmed)` makes the messages: `note` is the error shown to a model after a malformed tool call, `trimmed` asks for the smaller 413 retry."""
        cfg, limits = get_settings(), get_settings().llm
        previous = None
        for model in self._chain():
            note, trimmed, corrected = '', False, False
            while registry.steps < cfg.agent['max_steps']:
                messages = build(note, trimmed)
                # Headroom is checked before sending, so a model that would answer 429 is never asked.
                why = self.health.refusal(model, estimate_tokens(json.dumps(messages, default=str)) + limits.max_output_tokens[role])
                if why:
                    log.step('AGENT', 'model skipped before sending', model=model, why=why)
                    reasons.note('circuit_open' if why == 'cooling' else 'no_headroom', model=model)
                    break
                if registry.attempts >= cfg.agent['max_attempts_per_turn']:
                    log.trace(limits_hit=['agent.max_attempts_per_turn'])
                    reasons.note('attempts_exhausted')
                    return None
                registry.attempts += 1
                registry.refused = None
                registry.replay = dict(registry.executed)
                try:
                    reply = self._attempt(model, messages, registry, fallback_from=previous, role=role)
                except Exception as exc:
                    # The budget error may arrive wrapped by the framework, so the flag decides.
                    if self.budget.stopped:
                        return None
                    status = failure_status(exc)
                    log.step('AGENT', 'provider failed', model=model, error=type(exc).__name__, status=status)
                    if registry.refused:
                        break
                    if status == 413 and not trimmed:
                        # Too large: one retry on the same model with history dropped and results cut to the context budget.
                        self.health.failed(model, status)
                        reasons.note('request_too_large', model=model)
                        trimmed = True
                        continue
                    if status == 400 and not corrected:
                        # Malformed tool call: one retry on the same model that shows it its own error.
                        self.health.failed(model, status)
                        reasons.note('malformed_tool_call', model=model)
                        corrected = True
                        note = '\n' + cfg.conversation['agent']['tool_error_note'].format(error=mask_text(str(exc))[:limits.error_text_chars])
                        continue
                    if status not in {400, 413} and not _agent_fallback_error(exc):
                        return None
                    self.health.failed(model, status, retry_after(exc))
                    break
                self.health.succeeded(model)
                log.step('LLM', 'model answered', model=model)
                return reply
            if registry.steps >= cfg.agent['max_steps']:
                return None
            log.trace(fallback_used=True)
            log.step('AGENT', 'fallback switch', model=model)
            reasons.note('model_fallback', frm=model)
            previous = model
        return None

    def answer(self, session, registry, template, question, items):
        """ONE model call with no tools: the passages are in the prompt. The same verification follows as for the agent."""
        cfg = get_settings()
        token = cfg.conversation['agent']['repair_decline_token']
        own = all(item.get('label') == 'your file' for item in items)

        def build(note, trimmed):
            passages = '\n'.join(item['text'] for item in items)
            if trimmed:
                passages = passages[:cfg.retrieval['turn_context_tokens'] * cfg.chunking['chars_per_token']]
            prompt = cfg.prompts[template].replace('{{bank_name}}', cfg.bank['name']).replace('{{decline_token}}', token).replace('{{passages}}', passages)
            return [{'role': 'system', 'content': mask_text(prompt)}, {'role': 'user', 'content': mask_text(question)}]
        self.budget = TurnBudget(cfg.agent['turn_input_token_budget'])
        reply = self._ask(session, registry, build, role='answer')
        if reply is not None and token in reply:
            log.step('VERIFY', 'the passages do not answer the question; configured decline', why='the model replied with the decline token')
            return self._decline('not_found_own' if own else 'not_found')
        return self._conclude(registry, reply)

    @traced('AGENT', 'agent turn')
    def run(self, session, message, registry):
        cfg = get_settings()
        visible = registry.visible()
        log.step('AGENT', 'turn start', state=session['auth']['state'], tools=visible, why='tool visibility follows authentication and active flow state')
        flow = session.get('active_flow')
        log.trace(tools_visible=visible, tools_visible_reason=f"auth={session['auth']['state']}; flow={flow['flow'] + ':' + flow['status'] if flow else 'none'}; uploads={'yes' if registry.uploads() else 'no'}; flow_words={registry.flow_starts()}")
        self.budget = TurnBudget(cfg.agent['turn_input_token_budget'])
        reply = self._ask(session, registry, lambda note, trimmed: self._messages(session, registry, message, note=note, trimmed=trimmed))
        return self._conclude(registry, reply)

    def _show_sources(self, registry, reply, errors):
        """A reply that failed verification and could not be repaired: show the cited passages (or the customer's own extraction) instead of a bare decline."""
        from app import upload_view
        cfg = get_settings()
        rules = cfg.verify
        items = [item for _, result in registry.results for item in result.get('data', {}).get('items', []) if 'n' in item]
        cited = set(re.findall(r'\[(\d+)\]', reply))
        chosen = ([item for item in items if str(item['n']) in cited] or items)[:rules['show_sources_max']]
        if not chosen:
            return None
        reason = 'number' if errors['numbers'] else 'citation'
        bank = [item for item in chosen if item.get('label') != 'your file']
        # Only passages that hold the question's distinctive words are quoted; unrelated ones would read as an answer.
        ignored = {*cfg.knowledge['retrieval']['stopwords'], *rules['show_sources_generic_words']}
        terms = question_terms(registry.message, ignored)
        related = [item for item in bank if term_share(terms, item.get('body') or item['text']) >= rules['show_sources_min_term_share']]
        if bank and not related and len(bank) == len(chosen):
            log.step('VERIFY', 'no passage holds the question\'s words; configured decline', terms=terms, why='unrelated passages are not quoted')
            return self._decline('not_found')
        bank = related
        parts = []
        for item in bank:
            body = item.get('body') or item['text']
            first, _, rest = body.partition('\n')
            body = (rest if cfg.router['upload']['prefix_marker'] in first and rest else body)[:rules['show_source_chars']]
            parts.append('\n'.join('> ' + line for line in body.splitlines() if line.strip()) + '\n\n' + cfg.messages['answers']['source_line'].format(title=item.get('doc_title', ''), page=item.get('page', '')))
        for doc_id in dict.fromkeys(item['doc_id'] for item in chosen if item.get('label') == 'your file'):
            document = registry.store.one('documents', {'doc_id': doc_id, 'owner_key': registry.session['session_id']})
            parts.append(upload_view.render(registry.store, document) if document else '')
        preface = cfg.messages['answers']['show_sources'][f"{reason}_{'bank' if bank else 'own'}"]
        log.step('VERIFY', 'sources shown instead of a decline', reason=reason, passages=len(chosen), why='the reply could not be verified or repaired')
        return {'reply': mask_text(preface + '\n\n' + '\n\n'.join(part for part in parts if part)), 'citations': [], 'usage': self.usage, 'offer_handoff': True, 'reason': 'unverified_' + reason,
                'history_text': cfg.messages['answers']['history_stub']}

    def _conclude(self, registry, reply):
        """Everything after the model answered: limits, the no-match decline, the number and citation check, repair, the customer-safe guard."""
        cfg = get_settings()
        if self.budget.stopped:
            log.trace(limits_hit=['agent.turn_input_token_budget'])
            log.step('AGENT', 'turn token budget reached; configured decline', spent=self.budget.spent, limit=self.budget.limit, why='the next step would pass the per-turn input token budget')
            return self._decline('limit_reached', code='token_budget')
        if reply is None and registry.steps >= cfg.agent['max_steps']:
            log.trace(limits_hit=['agent.max_steps'])
            return self._decline('limit_reached')
        # The customer's own file is never "the bank's documents" in a reply.
        own = any(name == 'search_my_documents' for name, _ in registry.results) and not any(name == 'search_bank_knowledge' for name, _ in registry.results)
        if reply is None:
            log.trace(error_summary='every configured agent model failed')
            reasons.note('model_failed')
            return {'reply': cfg.messages['answers']['retry_later'], 'citations': [], 'usage': self.usage, 'reason': 'retry_later'}
        # A search that found nothing relevant is declined by code, whatever the model wrote, so nothing is made up.
        if self._nothing_found(registry):
            log.step('VERIFY', 'no good match; configured decline', why='every search was below the relevance thresholds')
            return self._decline('not_found' if any(name == 'search_bank_knowledge' for name, _ in registry.results) else 'not_found_own')
        reply = canonical_citations(reply)
        if own:
            from app import upload_view
            cited = {str(number) for number in re.findall(r'\[(\d+)\]', reply)}
            passages = [item for _, result in registry.results for item in result.get('data', {}).get('items', []) if str(item.get('n')) in cited]
            missing = upload_view.missing_topic(registry.message, passages) if passages else []
            if missing:
                log.step('VERIFY', 'the cited passages do not hold the question topic; configured decline', terms=missing, why='every distinctive word of the question must appear in the passages the answer cites')
                return self._decline('not_in_file', name=passages[0].get('doc_title', ''))
        # Only exact-display tools are appended; other tool displays (such as a search message) are for the model only.
        shown = cfg.conversation['display_tools']
        displays = list(dict.fromkeys(result['display'] for name, result in registry.results if name in shown and result.get('display')))
        for display in displays:
            if display not in reply:
                reply += '\n' + display
        with log.span('VERIFY', 'number check', module=check.__module__, function=check.__qualname__):
            valid, errors = check(reply, registry.results, registry.cite)
            log.attrs(number_check=not errors['numbers'], citation_check=not errors['citations'] and not errors['missing_citation'], repaired=not valid,
                      failed_numbers=[f'{value}{" " + unit if unit else ""}' for value, unit in errors['numbers']], failed_citations=errors['citations'], missing_citation=errors['missing_citation'])
            # Noted inside the span, so the dashboard links the reason to this check.
            if errors['numbers']:
                reasons.note('number_check_failed', numbers=[value for value, _ in errors['numbers']])
            if errors['citations'] or errors['missing_citation']:
                reasons.note('citation_check_failed', invalid=errors['citations'], missing=errors['missing_citation'])
        used = len(re.findall(r'\[(\d+)\]', reply))
        log.trace(citations={'used': used, 'valid': used - len(errors['citations']), 'invalid': len(errors['citations'])}, number_check={'passed': valid, 'repaired': False})
        log.step('VERIFY', 'number and citation check', passed=valid, errors=errors, why='every number and citation must match tool evidence')
        if not valid:
            log.step('VERIFY', 'repair required', errors=errors, why='answer failed number or citation validation')
            fixed = self._repair(reply, errors, registry)
            log.trace(number_check={'passed': fixed is not None, 'repaired': True})
            if fixed is None:
                return self._show_sources(registry, reply, errors) or self._decline('unverified_number_own' if own else 'unverified_number')
            reply = fixed
        reply = canonical_citations(reply)
        guarded = self._guard(reply)
        if guarded != reply:
            log.step('VERIFY', 'internal tool wording removed from the reply', why='configured internal phrases never reach a customer')
            reasons.note('guard_phrase')
        if guarded is None:
            # A failed tool or a refusal is told in the configured customer wording, never the tool's own.
            code = next((result['code'] for _, result in reversed(registry.results) if result['code'] in cfg.messages['errors']), None)
            if code:
                return {'reply': cfg.messages['errors'][code], 'citations': [], 'usage': self.usage, 'reason': code.lower()}
            return self._decline('not_found_own' if own else 'not_found')
        reply = guarded
        # Only passages the reply cites are returned: none cited means no Sources line.
        cited = set(re.findall(r'\[(\d+)\]', reply))
        citations = [item for _, result in registry.results for item in result.get('data', {}).get('items', []) if str(item.get('n')) in cited]
        log.step('AGENT', 'final response', chars=len(reply), calls=len(registry.results), cited=len(citations))
        log.trace(cited_chunks=[item['chunk_id'] for item in citations])
        return {'reply': mask_text(reply), 'citations': citations, 'usage': self.usage}
