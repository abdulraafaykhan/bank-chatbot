"""One bounded CrewAI agent per turn, provider fallback and grounded output."""

import json
import os
import re
import time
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

from app.config import ROOT, get_settings
from app.ingest.models import digest
from app.llm import QuotaGuard, _agent_fallback_error, record_usage
from app.obs import estimate_tokens
from app.usage import meter, session_context
from app.log import log, mask_text, mask_payload, traced
from app.verify import check, canonical_citations

# Groq words its 429 hint as "try again in 360ms" or "try again in 29.1s"; longer forms ("1m2s") are not waited for.
RETRY_HINT = re.compile(r'try again in (?:(\d+(?:\.\d+)?)ms|(\d+(?:\.\d+)?)s)\b')


def retry_hint(response):
    match = RETRY_HINT.search(response.text)
    if not match:
        return None
    return float(match[1]) / 1000 if match[1] else float(match[2])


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
    def __init__(self, quota, usage, *, cache=False, sample='', schemas=None, validators=None, role='agent', fallback_from=None, budget=None):
        self.role, self.fallback_from, self.budget = role, fallback_from, budget
        self.inner = httpx.HTTPTransport()
        self.cooldown_until, self.cooldown_body = 0.0, b''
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
        limits = get_settings().llm
        for attempt in range(limits.rate_limit_retry_attempts + 1):
            if time.monotonic() < self.cooldown_until:
                # CrewAI retries 429s on its own; answering from the known hint spends no request or quota.
                return httpx.Response(429, content=self.cooldown_body)
            self.quota.reserve('llm')
            with log.span('LLM', 'CrewAI native request', model=model, type='llm_attempt', attempt=attempt + 1, **({'retried_for': 'rate_limit'} if attempt else {})):
                response = self.inner.handle_request(outbound)
                response.read()
                log.attrs(http_status=response.status_code)
            hint = retry_hint(response) if response.status_code == 429 else None
            if hint is None:
                return response
            if hint > limits.rate_limit_max_wait_seconds or attempt == limits.rate_limit_retry_attempts:
                self.cooldown_until, self.cooldown_body = time.monotonic() + hint, response.content
                return response
            log.step('LLM', 'rate limit wait', seconds=hint, why='the provider said capacity returns within the wait budget')
            time.sleep(hint + limits.rate_limit_wait_margin_seconds)

    @traced('LLM', 'provider request')
    def handle_request(self, request):
        cfg = get_settings()
        body, payload = self.prepare(request)
        log.annotate(model=body['model'])
        log.attrs(provider='groq', role=self.role, **({'fallback_from': self.fallback_from} if self.fallback_from else {}))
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
    if auth['state'] == 'VERIFIED':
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
    docs_block = blocks['docs_block']['some'].format(files=docs) if docs else blocks['docs_block']['none']
    prompt = cfg.prompts['agent_system']
    for key, value in {'bank_name': cfg.bank['name'], 'today': date.today().isoformat(), 'auth_block': auth_block, 'flow_block': flow_block, 'docs_block': docs_block}.items():
        prompt = prompt.replace('{{' + key + '}}', str(value))
    return mask_text(prompt)


class Runner:
    def __init__(self, llm=None, *, model=None, cache=False, sample='', quota=None):
        self.llm, self.model, self.cache, self.sample, self.quota = llm, model, cache, sample, quota
        self.usage, self.budget = [], TurnBudget(0)

    def _fake(self, messages, registry):
        for _ in range(get_settings().agent['max_steps']):
            self.budget.check(estimate_tokens(json.dumps(messages, default=str)))
            with log.span('LLM', 'scripted request', model='scripted'):
                result = self.llm.chat(messages)
            self.budget.add(estimate_tokens(json.dumps(messages, default=str)))
            if isinstance(result, str):
                return result
            outputs = []
            for call in result.get('tool_calls', []):
                tool = registry.tools.get(call['name'])
                output = tool.invoke(call.get('arguments', {})) if tool and call['name'] in registry.visible() else {'ok': False, 'code': 'NOT_VERIFIED'}
                outputs.append((call['name'], output))
                messages.append({'role': 'tool', 'content': registry.flows.hide_pin(registry.session, json.dumps(output))})
            display = registry.direct_display(outputs)
            if display:
                return display
            if not result.get('tool_calls'):
                return result.get('text', '')
        return get_settings().conversation['safe']['tool_limit']

    @traced('AGENT', 'native agent')
    def _native(self, model, messages, registry, *, repair=False, fallback_from=None):
        cfg = get_settings()
        client = None
        log.annotate(model=model)
        if model.startswith('groq/'):
            transport = LoggedTransport(self.quota or QuotaGuard(), self.usage, cache=self.cache, sample=self.sample, schemas={tool.name: tool.args_schema.model_json_schema() for tool in registry.list()}, validators={tool.name: tool.args_schema for tool in registry.list()}, role='repair' if repair else 'agent', fallback_from=fallback_from, budget=self.budget)
            client = OpenAI(api_key=cfg.secrets.groq_api_key.get_secret_value(), base_url=cfg.conversation['agent']['endpoint'], timeout=cfg.llm.timeout_seconds, max_retries=0, http_client=httpx.Client(transport=transport, timeout=cfg.llm.timeout_seconds))
            llm = LLM(model=model.removeprefix('groq/'), custom_openai=True, base_url=cfg.conversation['agent']['endpoint'], api_key=cfg.secrets.groq_api_key.get_secret_value(), timeout=cfg.llm.timeout_seconds, max_retries=0, temperature=cfg.models.temperature, max_tokens=cfg.conversation['agent']['max_output_tokens'])
            llm.model = model.removeprefix('groq/')
            llm._get_sync_client = lambda: client
            assert llm._get_sync_client() is client
        else:
            # Native Gemini is available without LiteLLM; keys remain inside the SDK.
            llm = LLM(model=model, api_key=cfg.secrets.gemini_api_key.get_secret_value(), timeout=cfg.llm.timeout_seconds, temperature=cfg.models.temperature)
            gemini_call = llm.call
            def guarded_call(*args, **kwargs):
                with log.span('LLM', 'CrewAI native Gemini request', model=model):
                    # Reserved inside the span so the quota headroom is stored on the call it paid for.
                    (self.quota or QuotaGuard()).reserve('llm')
                    log.attrs(provider='gemini', role='repair' if repair else 'agent', **({'fallback_from': fallback_from} if fallback_from else {}))
                    before = llm.get_token_usage_summary()
                    result = gemini_call(*args, **kwargs)
                    # The summary is a pydantic model, not a dict, so this call's tokens are its delta.
                    delta = llm.get_token_usage_summary().delta_since(before)
                    record_usage(SimpleNamespace(usage=delta), model)
                    self.budget.add(getattr(delta, 'prompt_tokens', 0) or estimate_tokens(json.dumps(args, default=str)))
                    return result
            llm.call = guarded_call
        try:
            if repair:
                with log.span('VERIFY', 'one repair call', model=model, type='repair'):
                    return llm.call(messages)
            original_call = llm.call
            def step_call(*args, **kwargs):
                self.budget.check(estimate_tokens(json.dumps(args or kwargs, default=str)))
                log.trace_inc('reasoning_steps')
                registry.display_start = len(registry.results)
                result = original_call(*args, **kwargs)
                # Decide from the entire batch so search plus display keeps its write-up.
                registry.display_step = []
                if isinstance(result, list):
                    for call in result:
                        function = call.get('function', call) if isinstance(call, dict) else call.function
                        name = function.get('name') if isinstance(function, dict) else function.name
                        registry.display_step.append(name)
                return result
            llm.call = step_call
            agent = Agent(role=cfg.conversation['agent']['role'], goal=cfg.conversation['agent']['goal'], backstory=messages[0]['content'], llm=llm, tools=registry.list(), allow_delegation=False, verbose=False, max_iter=cfg.agent['max_steps'], max_retry_limit=0)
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

    def _decline(self, key):
        return {'reply': get_settings().messages['answers'][key], 'citations': [], 'usage': self.usage, 'offer_handoff': True}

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
            try:
                text = self._native(self.model or cfg.models.agent, [{'role': 'user', 'content': prompt}], registry, repair=True)
            except Exception:
                return None
        if not isinstance(text, str) or not text.strip() or token in text:
            return None
        fixed = reply.replace(failed[0], text.strip())
        return fixed if check(fixed, registry.results)[0] else None

    @staticmethod
    def _guard(reply):
        """Remove any sentence holding configured internal tool wording; None when nothing is left."""
        phrases = [phrase.casefold() for phrase in get_settings().messages['guard']['internal_phrases']]
        internal = lambda text: any(phrase in text.casefold() for phrase in phrases)
        lines = [' '.join(part for part in re.split(r'(?<=[.!?])\s+', line) if not internal(part)) if internal(line) else line for line in reply.split('\n')]
        return '\n'.join(lines).strip() or None

    @traced('AGENT', 'agent turn')
    def run(self, session, message, registry):
        cfg = get_settings()
        visible = registry.visible()
        log.step('AGENT', 'turn start', state=session['auth']['state'], tools=visible, why='tool visibility follows authentication and active flow state')
        flow = session.get('active_flow')
        log.trace(tools_visible=visible, tools_visible_reason=f"auth={session['auth']['state']}; flow={flow['flow'] + ':' + flow['status'] if flow else 'none'}; uploads={'yes' if registry.uploads() else 'no'}; flow_words={registry.flow_starts()}")
        history, used = [], 0
        for item in reversed(session.get('history', [])[-cfg.session['history_turns'] * 2:]):
            cost = len(item['content']) // cfg.chunking['chars_per_token']
            if used + cost > cfg.conversation['agent']['history_token_budget']:
                break
            history.insert(0, item)
            used += cost
        # Plain role lines cost fewer tokens than a Python list repr of dicts.
        lines = '\n'.join(f"{item['role']}: {item['content']}" for item in history)
        task = cfg.conversation['agent']['task'].format(history=lines, message=message)
        messages = [{'role': 'system', 'content': system_prompt(session, registry)}, {'role': 'user', 'content': mask_text(task)}]
        self.budget = TurnBudget(cfg.agent['turn_input_token_budget'])
        reply = None
        if self.llm is not None:
            try:
                reply = self._fake(messages, registry)
                log.step('LLM', 'model answered', model='scripted')
            except TurnBudgetExceeded:
                pass
        else:
            previous = None
            for model in ([self.model] if self.model else [cfg.models.agent, *cfg.models.agent_fallbacks]):
                registry.reset_search_state()
                try:
                    reply = self._native(model, messages, registry, fallback_from=previous)
                    log.step('LLM', 'model answered', model=model)
                    break
                except Exception as exc:
                    # The budget error may arrive wrapped by the framework, so the flag decides.
                    if self.budget.stopped:
                        break
                    log.step('AGENT', 'provider failed', model=model, error=type(exc).__name__)
                    if not _agent_fallback_error(exc):
                        break
                    log.trace(fallback_used=True)
                    log.step('AGENT', 'fallback switch', model=model)
                    previous = model
        if self.budget.stopped:
            log.trace(limits_hit=['agent.turn_input_token_budget'])
            log.step('AGENT', 'turn token budget reached; configured decline', spent=self.budget.spent, limit=self.budget.limit, why='the next step would pass the per-turn input token budget')
            return self._decline('limit_reached')
        if reply is None:
            log.trace(error_summary='every configured agent model failed')
            return {'reply': cfg.messages['answers']['retry_later'], 'citations': [], 'usage': self.usage}
        # A search that found nothing relevant is declined by code, whatever the model wrote, so nothing is made up.
        if self._nothing_found(registry):
            log.step('VERIFY', 'no good match; configured decline', why='every search was below the relevance thresholds')
            return self._decline('not_found' if any(name == 'search_bank_knowledge' for name, _ in registry.results) else 'not_found_own')
        reply = canonical_citations(reply)
        # Only exact-display tools are appended; other tool displays (such as a search message) are for the model only.
        shown = cfg.conversation['display_tools']
        displays = list(dict.fromkeys(result['display'] for name, result in registry.results if name in shown and result.get('display')))
        for display in displays:
            if display not in reply:
                reply += '\n' + display
        with log.span('VERIFY', 'number check', module=check.__module__, function=check.__qualname__):
            valid, errors = check(reply, registry.results)
            log.attrs(number_check=not errors['numbers'], citation_check=not errors['citations'] and not errors['missing_citation'], repaired=not valid)
        used = len(re.findall(r'\[(\d+)\]', reply))
        log.trace(citations={'used': used, 'valid': used - len(errors['citations']), 'invalid': len(errors['citations'])}, number_check={'passed': valid, 'repaired': False})
        log.step('VERIFY', 'number and citation check', passed=valid, errors=errors, why='every number and citation must match tool evidence')
        if not valid:
            log.step('VERIFY', 'repair required', errors=errors, why='answer failed number or citation validation')
            fixed = self._repair(reply, errors, registry)
            log.trace(number_check={'passed': fixed is not None, 'repaired': True})
            if fixed is None:
                return self._decline('unverified_number')
            reply = fixed
        reply = canonical_citations(reply)
        guarded = self._guard(reply)
        if guarded != reply:
            log.step('VERIFY', 'internal tool wording removed from the reply', why='configured internal phrases never reach a customer')
        if guarded is None:
            return self._decline('not_found')
        reply = guarded
        # Only passages the reply cites are returned: none cited means no Sources line.
        cited = set(re.findall(r'\[(\d+)\]', reply))
        citations = [item for _, result in registry.results for item in result.get('data', {}).get('items', []) if str(item.get('n')) in cited]
        log.step('AGENT', 'final response', chars=len(reply), calls=len(registry.results), cited=len(citations))
        return {'reply': mask_text(reply), 'citations': citations, 'usage': self.usage}
