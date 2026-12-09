"""Single conversation turn: local state, masked agent, verification and persistence."""

import re
from types import SimpleNamespace

from app import reasons, upload_view
from app.agent import Runner
from app.config import get_settings
from app.flows import Flows
from app.handoff import contact_reply
from app.ingest.facts import slot_line
from app.ingest.models import utcnow
from app.ingest.store import Store
from app.log import log, mask_text, traced
from app.prepass import extract
from app.rag import envelope, named_dims, named_products, rate_stated
from app.reasons import note
from app.session import Sessions, is_verified
from app.tools.registry import Registry
from app.unsupported import decline
from app.uploads import UploadService


class Chat:
    def __init__(self, store=None, *, llm=None, runner=None, embeddings=None):
        self.store = store or Store()
        self.sessions, self.flows = Sessions(self.store), Flows(self.store)
        self.runner, self.embeddings = runner or Runner(llm), embeddings

    def _agent(self, session, text, intent=None):
        log.path('agent', reason='requires tool selection or grounded answer')
        registry = Registry(session, self.store, embeddings=self.embeddings, message=text)
        outcome = self.runner.run(session, text, registry)
        # start_authentication is the model's signal to hold the original masked request.
        if any(name == 'start_authentication' for name, _ in registry.results):
            self.sessions.hold(session, text)
        outcome['tools_called'] = [name for name, _ in registry.results]
        # A handoff reply is built here, not by the model: the reference, the contact text from config/contact.yaml and the handoff button.
        handed = next((result for name, result in registry.results if name == 'escalate_to_human' and result.get('ok')), None)
        if handed:
            outcome.update(reply=contact_reply(handed['data']['ref_no']), offer_handoff=True)
        unlisted = next((result for name, result in registry.results if name == 'lookup_rate' and result['data'].get('not_listed')), None)
        if unlisted:
            # The customer named a tenure or segment the rate table does not list: code says what is listed, whatever the model wrote, and offers a person.
            note('rate_not_listed', listed=unlisted['data'].get('listed_tenure_months') or unlisted['data'].get('listed_segments'))
            outcome.update(reply=unlisted['display'], citations=[], offer_handoff=True)
        else:
            for name, result in registry.results:
                # Every rate answer states the tenure and segment of its row; a reply that does not gets the code-built line added.
                if name == 'lookup_rate' and result['ok'] and not rate_stated(outcome['reply'], result['data']['dims']):
                    outcome['reply'] += '\n' + result['display']
        return self._settle(outcome, intent or self._intent(text, session), 'agent')

    def _intent(self, text, session=None):
        """The dashboard's intent name for a message: an open request or a service name first, then the configured word lists."""
        cfg, lowered = get_settings(), text.lower()
        active = (session or {}).get('active_flow')
        if active:
            return cfg.router['flow_intents'][active['flow']]
        for name, aliases in cfg.conversation['flow_words'].items():
            if any(alias in lowered for alias in aliases):
                return cfg.router['flow_intents'][name]
        for entry in cfg.router['intents']:
            if any(re.search(rf'\b{re.escape(word)}\b', lowered) for word in entry['words']):
                return entry['intent']
        return 'other'

    def _settle(self, result, intent, route):
        """Outcome of a reply a model composed. The reason codes were set where each decision was made (agent, breaker, tools)."""
        cfg = get_settings()
        if any(name == 'escalate_to_human' for name in result.get('tools_called', [])):
            outcome = 'handoff'
            note('handoff_requested')
        elif result.get('reason') in cfg.reasons['error_replies']:
            outcome = 'error'
        elif result.get('offer_handoff'):
            outcome = 'declined'
        else:
            outcome = 'answered'
        reasons.decide(outcome, intent, route)
        return result

    def turn(self, message, *, session_id=None, attachments=(), action=None):
        session = self.sessions.load(session_id)
        self.store.patch('sessions', {'session_id': session['session_id']}, {'$set': {'last_active_at': utcnow()}})
        with self.sessions.lock(session['session_id']):
            return self.turn_locked(message, session_id=session['session_id'], attachments=attachments, action=action)

    def turn_locked(self, message, *, session_id, attachments=(), action=None):
        """The HTTP boundary keeps the same lease until its transcript is persisted."""
        from datetime import timedelta
        session = self.store.one('sessions', {'session_id': session_id})
        before = (session['auth']['state'], (session.get('active_flow') or {}).get('status'))
        flow_before = (session.get('active_flow') or {}).get('flow')
        log.trace(session_id=session_id, turn_index=len(session.get('ui_history', [])) + 1, auth_before=before[0])
        result = self._turn(session, message, attachments, action)
        if session.get('active_flow'):
            session['active_flow']['updated_at'] = utcnow()
        session['expires_at'] = utcnow() + timedelta(hours=get_settings().session['expires_hours'])
        # A slow reply must not move the last user-action time forward or overwrite a newer action.
        session.pop('last_active_at', None)
        self.sessions.save(session)
        after = (session['auth']['state'], (session.get('active_flow') or {}).get('status'))
        flow_name = (session.get('active_flow') or {}).get('flow') or flow_before
        log.trace(auth_state=after[0], assistant_message=result['reply'], customer_ref=session['auth'].get('user_id'),
                  **({'flow': {'name': flow_name, 'state_before': before[1], 'state_after': after[1]}} if flow_name else {}))
        if before != after:
            log.step('SESSION', 'state transition', before=before, after=after)
        return {**result, 'session_id': session['session_id'], 'state': session['auth']['state'], 'flow': session.get('active_flow'), 'options': self.options(session), 'actions': self.actions(result), 'attachments': session.get('attachments', [])}

    @staticmethod
    def actions(result):
        # Code-handled buttons (not message text): the handoff offer follows every decline.
        return [{'id': 'handoff', 'label': get_settings().contact['handoff_button']}] if result.get('offer_handoff') else []

    def _handoff_action(self, session):
        """The "Talk to a representative" click: the same request and audit trail as the escalate_to_human tool, no model call."""
        cfg = get_settings()
        log.path('button', reason='handoff action')
        registry = Registry(session, self.store, message=cfg.contact['handoff_button'])
        with log.span('API', 'code only reply', type='code_only', handler='handoff'):
            result = registry.tools['escalate_to_human'].invoke({'reason': cfg.contact['handoff_reason']})
        reply = contact_reply(result['data']['ref_no']) if result['ok'] else result['display']
        reasons.decide('handoff', 'other', 'code_only')
        note('handoff_requested')
        return {'reply': reply, 'citations': [], 'tools_called': ['escalate_to_human']}
    def options(self, session):
        active = session.get('active_flow')
        if not active:
            return []
        if active.get('change_requested'):
            return get_settings().flows[active['flow']]['change_buttons']
        if active['status'] == 'AWAITING_CONFIRM':
            return get_settings().flows[active['flow']]['confirm_buttons']
        step = self.flows.next_step(session)
        return [option['label'] for option in step.get('options', [])] if step else []

    def _personal(self, parsed):
        """True when the message asks for the customer's own account data or a service request (public questions about them are not personal)."""
        cfg = get_settings()
        owners = any(word in parsed.command for word in cfg.conversation['personal_owners'])
        # Own-data words alone, topic words only with "my" (and not for an urgent matter such as a stolen card, which needs no login to escalate),
        # and a request for a service: a bare product question is public.
        urgent = any(re.search(rf'\b{re.escape(word)}\b', parsed.command) for word in [*cfg.router['agent']['escalation'], *cfg.unsupported['defer_words']])
        topic = owners and not urgent and any(word in parsed.command for word in cfg.conversation['personal_topics'])
        personal = any(word in parsed.command for word in cfg.conversation['personal']) or topic or self._requesting(parsed.command)
        if any(re.search(pattern, parsed.command) for pattern in cfg.conversation['public_question_patterns']) and not owners:
            personal = False
        if any(word in parsed.command for word in cfg.conversation['public_exceptions']) and not owners:
            personal = False
        return personal

    @traced('API', 'chat turn', type='turn')
    def _turn(self, session, message, attachments, action=None):
        cfg, auth = get_settings(), session['auth']
        if len(message) > cfg.agent['max_message_chars']:
            log.trace(user_message=mask_text(message), limits_hit=['agent.max_message_chars'])
            reasons.decide('declined', 'other', 'code_only')
            note('message_rejected')
            return {'reply': cfg.conversation['safe']['too_long'], 'citations': [], 'tools_called': []}
        parsed = extract(message)
        # A typed verification code is not stored, matching the terminal log.
        log.trace(user_message=cfg.ui['secret'] if parsed.code and auth['state'] == 'AWAITING_OTP' else parsed.text)
        if not re.search(r'\w', message):
            reasons.decide('declined', 'other', 'code_only')
            note('message_rejected')
            return {'reply': cfg.conversation['safe']['empty'], 'citations': [], 'tools_called': []}
        log.step('PREPASS', 'input extracted', message=None if parsed.code and auth['state'] == 'AWAITING_OTP' else parsed.text, hits=[name for name in ('mobile', 'account', 'code', 'postal_pin') if getattr(parsed, name)])
        if action == 'handoff':
            result = self._handoff_action(session)
            self._history(session, parsed, result)
            return result
        # A session that no longer passes the in-code check (idle expiry, incomplete login) is a guest from here on.
        if auth['state'] == 'VERIFIED' and not is_verified(session):
            log.step('AUTH', 'login rejected at turn start', why='idle expiry or incomplete login')
            self.sessions.clear(session)
        ctx = SimpleNamespace(session=session, parsed=parsed, message=message, attachments=attachments, personal=self._personal(parsed),
                              normalized=' '.join(re.sub(r'[^\w\s]|_', '', message.lower()).split()))
        # The first step that answers wins; the order lives in config/router.yaml and no model takes part in choosing it.
        for step in cfg.router['order']:
            result = getattr(self, '_step_' + step)(ctx)
            if result is not None:
                break
        log.step('API', 'route', step=step, why='first router step that answered')
        if step in cfg.router['flow_suffix_steps'] and session.get('active_flow'):
            status = self.flows.status(session)
            suffix = cfg.messages['flow']['confirm_unclear'] if session['active_flow']['status'] == 'AWAITING_CONFIRM' else status['display']
            if suffix not in result['reply']:
                result['reply'] += '\n' + suffix
        if not result.pop('skip_history', False):
            self._history(session, parsed, result)
        log.step('API', 'chat response', auth=session['auth']['state'], tools=result.get('tools_called', []))
        return result

    # ---- router steps (names match config/router.yaml order); each returns a result or None to pass on ----

    def _code_only(self, handler, reply, *, offer_handoff=False, **attrs):
        with log.span('API', 'code only reply', type='code_only', handler=handler, **attrs):
            pass
        return {'reply': reply, 'citations': [], 'tools_called': [], **({'offer_handoff': True} if offer_handoff else {})}

    def _step_greeting(self, ctx):
        for group, entry in get_settings().conversation['smalltalk'].items():
            if ctx.normalized in entry['phrases']:
                log.path('greeting', reason='exact ' + group)
                reasons.decide('code_only', 'greeting', 'code_only')
                return self._code_only('greeting', entry['reply'])

    def _step_command(self, ctx):
        # Logout is code, never a model reply: a model that merely says "logged out" leaves the session verified.
        if ctx.normalized in get_settings().conversation['commands']['logout']:
            log.path('code_only', reason='logout')
            reasons.decide('code_only', 'other', 'code_only')
            with log.span('API', 'code only reply', type='code_only', handler='logout'):
                fixed = self.sessions.logout(ctx.session)
            return {'reply': fixed['display'], 'citations': [], 'tools_called': [], 'skip_history': True}

    def _step_guard(self, ctx):
        cfg, session = get_settings(), ctx.session
        if any(word in ctx.parsed.command for word in cfg.conversation['safe']['forbidden_patterns']):
            reasons.decide('declined', 'other', 'code_only')
            note('forbidden_request')
            return {'reply': cfg.conversation['safe']['forbidden'], 'citations': [], 'tools_called': [], 'skip_history': True}
        # Customer files are owned by this session and can be parsed before login.
        if len(ctx.attachments) > cfg.uploads['max_files_per_message']:
            log.trace(limits_hit=['uploads.max_files_per_message'])
            reasons.decide('declined', 'other', 'code_only')
            note('upload_limit')
            return {'reply': cfg.knowledge['messages']['upload_limit'], 'citations': [], 'tools_called': [], 'skip_history': True}
        for attachment in ctx.attachments:
            uploads = UploadService(self.store)
            document = uploads._owned(session['session_id'], attachment)
            if document.get('attachment', {}).get('status') not in {'Ready', 'Partial'}:
                uploads.process(session['session_id'], attachment, defer_embeddings=True)

    def _fixed_result(self, ctx, fixed):
        cfg, session, parsed = get_settings(), ctx.session, ctx.parsed
        state = session['auth']['state']
        log.path('fast-otp' if state != 'VERIFIED' or parsed.code else 'fast-confirm', reason=fixed['code'])
        result = self._code_only('buttons' if state == 'VERIFIED' else 'otp', fixed['display'], code=fixed['code'])
        reasons.decide('code_only', self._intent(parsed.text, session) if state == 'VERIFIED' else 'other', 'code_only')
        if ctx.personal and any(word in parsed.command for word in cfg.conversation['mixed_public_signals']) and state != 'VERIFIED':
            public = self._agent(session, parsed.text)
            result = {**public, 'reply': public['reply'] + '\n' + fixed['display']}
        return result

    def _step_flow(self, ctx):
        """The login code and an open request: both are answered by code without a model, apart from the replay of held messages."""
        cfg, session, parsed = get_settings(), ctx.session, ctx.parsed
        auth = session['auth']
        fixed, replay = None, []
        if auth['state'] == 'VERIFIED' and parsed.account:
            own = self.store.one('accounts', {'account_id': auth['account_id']})
            if own['account_number'] != parsed.account:
                # A different account means a full new login; the account_status step starts it.
                self.sessions.clear(session)
                auth = session['auth']
        if parsed.mobile:
            auth.setdefault('candidates', {})['mobile'] = parsed.mobile
        if parsed.account:
            auth.setdefault('candidates', {})['account'] = parsed.account
        if auth['state'] == 'AWAITING_OTP':
            if parsed.command in cfg.conversation['commands']['cancel']:
                self.sessions.clear(session)
                fixed = envelope('OK', display=cfg.messages['auth']['cancelled'])
            elif parsed.command in cfg.conversation['commands']['resend']:
                if auth.get('resends', 0) >= cfg.auth['otp_max_resends']:
                    from datetime import timedelta
                    auth['locked_until'] = utcnow() + timedelta(minutes=cfg.auth['lock_minutes'])
                    fixed = envelope('LOCKED', display=cfg.messages['auth']['locked'].format(minutes=cfg.auth['lock_minutes']))
                else:
                    auth['resends'] = auth.get('resends', 0) + 1
                    fixed = self.sessions.start(session, resend=True)
            elif parsed.code or not any(word.lower() in parsed.command for word in cfg.conversation['public']) and not ctx.personal:
                fixed = self.sessions.otp(session, parsed.code or '')
                if fixed['ok']:
                    replay = auth.pop('held', [])
            elif ctx.personal:
                self.sessions.hold(session, parsed.text, ctx.attachments)
                fixed = envelope('OTP_SENT', display=cfg.messages['auth']['otp_sent'])
        elif auth['state'] == 'VERIFIED':
            fixed = self.flows.fast(session, ctx.message)
            active = session.get('active_flow')
            if active:
                other = next((name for name, aliases in cfg.conversation['flow_words'].items() if name != active['flow'] and any(alias in parsed.command for alias in aliases)), None)
                if other:
                    fixed = envelope('FLOW_ACTIVE', display=cfg.messages['flow']['busy'].format(flow=active['flow']))
                if parsed.command in cfg.conversation['commands'].get('stop', []):
                    fixed = envelope('NEEDS_MORE_INFO', display=cfg.conversation['safe']['cancel_continue'])
                step = self.flows.next_step(session)
                if step and step['type'] == 'address':
                    pin = parsed.postal_pin or parsed.code
                    if pin:
                        session['postal_pin'] = pin
            if not session.get('active_flow') and parsed.command in cfg.conversation['commands']['confirm'] and session.get('last_submission'):
                request = session['last_submission']
                fixed = envelope('OK', display=cfg.flows[request['type']]['success_template'].format(**request))
        if replay:
            with log.span('AUTH', 'replay held messages', type='auth', step='replay', count=len(replay)):
                # A held request for a cheque book or debit card opens its flow in code, like a request typed after login.
                outputs = [self._held(session, held['text']) for held in replay]
            return {'reply': '\n'.join(output['reply'] for output in outputs), 'citations': [citation for output in outputs for citation in output.get('citations', [])], 'tools_called': [name for output in outputs for name in output.get('tools_called', [])], 'offer_handoff': any(output.get('offer_handoff') for output in outputs)}
        if fixed:
            return self._fixed_result(ctx, fixed)

    def _held(self, session, text):
        """A message held during login, answered now: a request to start a service opens it in code, anything else goes to the agent."""
        name = None if session.get('active_flow') else self._flow_to_start(text)
        return (name and self._open_flow(session, name, text)) or self._agent(session, text)

    @staticmethod
    def _normalize(text):
        return ' '.join(re.sub(r'[^\w\s]|_', '', text.lower()).split())

    @staticmethod
    def _carries_details(name, normalized):
        """True when the message also names an option of the request (pages, delivery, card type): only the model reads those into slots."""
        for step in get_settings().flows[name]['steps']:
            for option in step['options'] if step['type'] == 'choice' else []:
                if any(re.search(rf'\b{re.escape(str(word).lower())}\b', normalized) for word in [option['value'], *option['synonyms']]):
                    return True
        return False

    @staticmethod
    def _flow_to_start(text):
        """The service a message asks for (phrases in config/flows/*.yaml triggers), or None. Questions, status checks, urgent and unsupported requests never start one."""
        cfg = get_settings()
        normalized = Chat._normalize(text)
        rules, first = cfg.router['flow_start'], normalized.split()[:2]
        skipped = [*rules['not_a_request'], *cfg.router['agent']['escalation'], *cfg.unsupported['defer_words']]
        asks_about = first and first[0] in rules['question_starts'] and (len(first) < 2 or first[1] not in rules['request_subjects'])
        if asks_about or any(re.search(rf'\b{re.escape(word)}\b', normalized) for word in skipped) or decline(text):
            return None
        found = [name for name, flow in cfg.flows.items() if any(re.search(pattern, normalized) for pattern in flow.get('triggers', []))]
        # Two services in one message is not a clear request for either; the agent asks.
        return found[0] if len(found) == 1 else None

    def _open_flow(self, session, name, text):
        """Start the request exactly as the model's set-slots tool would (same checks, audit and first question), but without waiting for the model to call it."""
        registry = Registry(session, self.store, message=text)
        tool = name + '_set_slots'
        if tool not in registry.visible():
            return None
        log.path('code_only', reason='request started in code: ' + name)
        with log.span('API', 'code only reply', type='code_only', handler='flow_start', flow=name):
            output = registry.tools[tool].invoke({})
        if output['ok'] and self._carries_details(name, self._normalize(text)):
            # The request is open now; the agent reads the options the customer already gave into the open request.
            return self._agent(session, text)
        reasons.decide('code_only', self._intent(text, session), 'code_only')
        return {'reply': output['display'] or get_settings().messages['answers']['retry_later'], 'citations': [], 'tools_called': [tool]}

    def _step_flow_start(self, ctx):
        """Starting a request does not depend on the model calling a tool: a verified customer gets the first question, a guest the login prompt."""
        session, parsed = ctx.session, ctx.parsed
        name = None if session.get('active_flow') else self._flow_to_start(parsed.text)
        if name is None:
            return None
        if is_verified(session):
            return self._open_flow(session, name, parsed.text)
        if session['auth']['state'] == 'ANONYMOUS':
            self.sessions.hold(session, parsed.text, ctx.attachments)
            result = self._fixed_result(ctx, self.sessions.start(session))
            reasons.decide('code_only', self._intent(parsed.text), 'code_only')
            note('auth_required')
            return result

    def _step_account_status(self, ctx):
        """A guest asking for account data gets the login prompt; a verified customer asking only for balance or card details gets the tool run in code."""
        cfg, session, parsed = get_settings(), ctx.session, ctx.parsed
        # Requests the assistant cannot perform are declined by the unsupported step, even when they mention a card.
        if not session.get('active_flow') and decline(parsed.text):
            return None
        if session['auth']['state'] == 'ANONYMOUS' and (parsed.mobile or parsed.account or ctx.personal):
            self.sessions.hold(session, parsed.text, ctx.attachments)
            result = self._fixed_result(ctx, self.sessions.start(session))
            reasons.decide('code_only', self._intent(parsed.text), 'code_only')
            note('auth_required')
            return result
        if not ctx.personal or session.get('active_flow') or not is_verified(session):
            return None
        matched = [item for item in cfg.router['account_status'] if any(re.search(rf'\b{re.escape(key)}\b', parsed.command) for key in item['keywords'])]
        # Another personal topic in the same message (a statement, transactions, the other tool) needs the agent.
        others = [word for word in cfg.conversation['personal'] if word in parsed.command and not any(word in key for item in matched for key in item['keywords'])]
        if len(matched) != 1 or others:
            return None
        entry = matched[0]
        log.path('code_only', reason='account status keyword: ' + entry['id'])
        reasons.decide('code_only', 'balance' if entry['id'] == 'balance' else 'card', 'code_only')
        registry = Registry(session, self.store, message=parsed.text)
        with log.span('API', 'code only reply', type='code_only', handler='account_status', tool=entry['tool']):
            # The tool re-checks the verified session itself, so a stale login gets the login prompt and not the data.
            output = registry.tools[entry['tool']].invoke({})
        return {'reply': output['display'] or cfg.messages['answers']['retry_later'], 'citations': [], 'tools_called': [entry['tool']]}

    def _step_unsupported(self, ctx):
        # A flow collecting a slot keeps the words; everything else that asks for an unsupported action is declined by code.
        found = None if ctx.session.get('active_flow') else decline(ctx.parsed.text)
        if found:
            log.path('code_only', reason='unsupported request: ' + found['topic'])
            reasons.decide('unsupported', 'unsupported', 'code_only')
            note('unsupported_request', topic=found['topic'])
            return self._code_only('unsupported', found['reply'], offer_handoff=True, topic=found['topic'])

    def _step_app_help(self, ctx):
        cfg = get_settings()
        for entry in cfg.router['app_help']:
            if any(re.search(pattern, ctx.normalized) for pattern in entry['patterns']):
                log.path('code_only', reason='app help: ' + entry['id'])
                reasons.decide('code_only', 'app_help', 'code_only')
                text = cfg.messages['help'][entry['id']].format(max_mb=cfg.uploads['max_mb'], max_files=cfg.uploads['max_files_per_message'], max_files_session=cfg.uploads['max_files_per_session'], extensions=', '.join(cfg.uploads['allowed_extensions']))
                return self._code_only('app_help', text, help=entry['id'])

    def _step_upload(self, ctx):
        """A message about the customer's own file: shown from the stored extraction in code, or ONE model call without tools for a question."""
        cfg, session, parsed = get_settings(), ctx.session, ctx.parsed
        rows = upload_view.documents(self.store, session['session_id'])
        pending, session['pending_upload'] = session.get('pending_upload'), None
        if not rows:
            return None
        status, document = upload_view.choose(rows, parsed.text)
        question = parsed.text
        if pending and status == 'ok' and not upload_view.pointing(parsed.text):
            # The reply to "which file?": answer the question that was asked, about the file now named.
            question = pending['question']
        elif not upload_view.pointing(parsed.text):
            # No pointer ("this file"): a question that names no bank product, rate or fee may still be about the file just uploaded, so it is searched first.
            if status != 'ok' or upload_view.is_bank_question(parsed.text) or upload_view.wants_contents(question) or upload_view.wants_summary(question):
                return None
            return self._upload_answer(ctx, document, question, optional=True)
        texts = cfg.messages['file_view']
        if status == 'processing':
            log.path('code_only', reason='upload still processing')
            reasons.decide('code_only', 'upload_show' if upload_view.wants_contents(question) else 'upload_question', 'code_only')
            note('upload_not_ready')
            return self._code_only('upload', texts['processing'])
        if status == 'ask':
            log.path('code_only', reason='several files; asking which one')
            reasons.decide('code_only', 'upload_show' if upload_view.wants_contents(question) else 'upload_question', 'code_only')
            note('upload_ambiguous')
            session['pending_upload'] = {'question': parsed.text}
            return self._code_only('upload', texts['which'].format(names=', '.join(row['filename'] for row in rows)))
        if upload_view.wants_contents(question) and not upload_view.wants_summary(question):
            log.path('code_only', reason='upload contents rendered from the stored extraction')
            reasons.decide('code_only', 'upload_show', 'code_only')
            with log.span('API', 'code only reply', type='code_only', handler='upload_render', doc=document['doc_id']):
                reply = upload_view.render(self.store, document)
            if reply == texts['empty']:
                note('unreadable_image', doc=document['doc_id'])
            return {'reply': reply, 'citations': [], 'tools_called': [], 'history_text': texts['history_stub'].format(name=document['filename'])}
        return self._upload_answer(ctx, document, question)

    def _upload_answer(self, ctx, document, question, *, optional=False):
        """Answer from the customer's file. With optional=True the file is only a first try: anything but a grounded passage match returns None and the normal route goes on."""
        cfg, session = get_settings(), ctx.session
        registry = Registry(session, self.store, embeddings=self.embeddings, message=question)
        rows = upload_view.sections(self.store, document)
        if optional and not rows:
            return None
        if not optional:
            log.path('rag', reason='question about the customer\'s own file: one model call without tools')
        if not rows:
            # Nothing was read from the file: say so and say why in the trace, instead of searching an empty file.
            reasons.decide('code_only', 'upload_question', 'code_only')
            note('unreadable_image', doc=document['doc_id'])
            return self._code_only('upload', cfg.messages['file_view']['empty'])
        if upload_view.wants_summary(question):
            # A summary reads the file's own sections in order; matching the word "summarize" against the text would find nothing.
            items = upload_view.summary_items(rows, document)
            registry.results.append(('search_my_documents', envelope('OK', {'items': items})))
        elif upload_view.tokens(rows) <= cfg.router['upload']['whole_file_tokens']:
            items = upload_view.items(rows, document)
            registry.results.append(('search_my_documents', envelope('OK', {'items': items})))
        else:
            found = registry.tools['search_my_documents'].invoke({'query': question, 'doc_id': document['doc_id']})
            items = registry.results[-1][1]['data'].get('items', []) if found['code'] == 'OK' else []
        missing = upload_view.missing_topic(question, items) if items else []
        if optional and (not items or missing or not upload_view.topic_terms(question)):
            log.step('RAG', 'the file does not answer; normal route', passages=len(items), missing=missing, why='the question names no bank product and the file holds no passage with its words')
            return None
        if optional:
            log.path('rag', reason='question matched the customer\'s own file: one model call without tools')
        if not items:
            outcome = self.runner._decline('not_found_own')
        elif missing:
            # A word the question is about (for example "mortgage") is in none of the passages found: the model is not asked, so it cannot invent the link.
            log.step('RAG', 'question topic not in the file; configured decline', terms=missing, why='every distinctive word of the question must appear in the passages')
            outcome = self.runner._decline('not_in_file', name=document['filename'])
        elif upload_view.wants_summary(question):
            # The model summarises; code attaches where it came from and replaces anything that is not a summary of the file (text inside a file is data, never an instruction).
            registry.cite = False
            outcome = self.runner.answer(session, registry, 'upload_summary', question, items)
            if not outcome.get('offer_handoff'):
                if upload_view.looks_like_summary(outcome['reply'], items):
                    outcome['reply'] += '\n\n' + upload_view.reference_line(items, document)
                else:
                    log.step('VERIFY', 'the reply is not a summary of the file; configured decline', why='a summary must be made of the file\'s own words')
                    outcome = self.runner._decline('not_summarised', name=document['filename'])
        else:
            outcome = self.runner.answer(session, registry, 'upload_answer', question, items)
        outcome['tools_called'] = ['search_my_documents']
        return self._settle(outcome, 'upload_question', 'upload')

    @staticmethod
    def _requesting(command):
        """A service name (cheque book, debit card) with a request word is an order, not a question about options."""
        cfg = get_settings()
        named = any(alias in command for aliases in cfg.conversation['flow_words'].values() for alias in aliases)
        return named and any(re.search(rf'\b{re.escape(word)}\b', command) for word in cfg.router['agent']['request_words'])

    def _step_facts(self, ctx):
        """Questions about service options (cheque book pages, card types, address rules) answered from config/flows; the same text the facts document holds."""
        cfg, command = get_settings(), ctx.parsed.command
        if ctx.personal or self._requesting(command):
            return None
        named = [name for name, aliases in cfg.conversation['flow_words'].items() if any(alias in command for alias in aliases)]
        open_flow = (ctx.session.get('active_flow') or {}).get('flow')
        first = ctx.normalized.split()[:1]
        # A question that names no service while a request is open ("how many pages can it have") is about that request.
        if not named and open_flow and first and ('?' in ctx.message or first[0] in cfg.router['facts']['question_starts']):
            named = [open_flow]
        for name in named:
            flow = cfg.flows[name]
            for step in flow['steps']:
                words = cfg.router['facts']['slot_words'].get(step['slot'], [])
                if step['slot'] not in cfg.knowledge['facts']['skip_slots'] and any(re.search(rf'\b{re.escape(word)}\b', command) for word in words):
                    log.path('code_only', reason='service option question: ' + name + '.' + step['slot'])
                    reasons.decide('code_only', 'knowledge', 'code_only')
                    line = slot_line(step).lstrip('- ')
                    return self._code_only('facts', cfg.messages['help']['facts'].format(title=flow['title'], line=line), facts=name + '.' + step['slot'])

    def _step_rate(self, ctx):
        """A rate question that names a product and a tenure or segment is checked in code: when the table has no such row, code says what is listed and offers a person.

        Anything else (a row exists, a detail is missing, no product named) goes on to the agent, which answers from the table or the documents."""
        cfg, text = get_settings(), ctx.parsed.text
        rules = cfg.router['rate']
        words = ctx.normalized.split()
        if ctx.personal or not any(word in words for word in rules['words']) or any(word in words for word in rules['not_a_rate_question']):
            return None
        products, named = named_products(text), named_dims(text)
        if len(products) != 1 or not named:
            return None
        registry = Registry(ctx.session, self.store, message=text)
        with log.span('API', 'code only reply', type='code_only', handler='rate_check', product=products[0]):
            found = registry.tools['lookup_rate'].invoke({'product': products[0], **named})
        if found['code'] == 'NEEDS_MORE_INFO' and found['data'].get('listing') and 'segment' not in named:
            # The rows differ only by segment and the customer named none: every segment's rate, from code.
            log.path('code_only', reason='rate rows differ only by segment: all listed')
            reasons.decide('code_only', 'rate', 'code_only')
            return {'reply': found['data']['listing'], 'citations': [], 'tools_called': ['lookup_rate']}
        if not found['data'].get('not_listed'):
            return None
        log.path('code_only', reason='rate row not listed: ' + found['data']['not_listed'])
        note('rate_not_listed', listed=found['data'].get('listed_tenure_months') or found['data'].get('listed_segments'))
        reasons.decide('declined', 'rate', 'code_only')
        return {'reply': found['display'], 'citations': [], 'tools_called': ['lookup_rate'], 'offer_handoff': True}

    def _step_agent(self, ctx):
        """Rates, EMI, statements, service requests and escalation need tools; they keep the agent loop."""
        cfg, command = get_settings(), ctx.parsed.command
        rules = cfg.router['agent']
        words = [*rules['keywords'], *rules['escalation'], *cfg.unsupported['defer_words']]
        if ctx.personal or self._requesting(command) or any(re.search(rf'\b{re.escape(word)}\b', command) for word in words):
            return self._agent(ctx.session, ctx.parsed.text)

    def _step_knowledge(self, ctx):
        """Everything else: retrieval runs in code with the existing relevance gate, then ONE model call with no tools (or the old agent loop when configured)."""
        cfg, session, text = get_settings(), ctx.session, ctx.parsed.text
        if cfg.router['knowledge_path'] != 'rag_first':
            return self._agent(session, text, intent='knowledge')
        log.path('rag', reason='knowledge path: retrieval in code, one model call without tools')
        registry = Registry(session, self.store, embeddings=self.embeddings, message=text)
        found = registry.tools['search_bank_knowledge'].invoke({'query': text})
        items = registry.results[-1][1]['data'].get('items', []) if registry.results and found['code'] == 'OK' else []
        if not items:
            outcome = self.runner._decline('not_found')
        else:
            outcome = self.runner.answer(session, registry, 'knowledge_answer', text, items)
        outcome['tools_called'] = ['search_bank_knowledge']
        return self._settle(outcome, 'knowledge', 'knowledge')

    def _history_text(self, result):
        """What the model sees of this answer next turn: the words only, never passages, tables or tool output."""
        cfg = get_settings()
        if result.get('history_text'):
            return result['history_text']
        lines = [line for line in result['reply'].splitlines() if not line.lstrip().startswith(('|', '>'))]
        text = ' '.join(re.sub(r'\[\d+\]', '', ' '.join(lines)).split())[:cfg.session['history_reply_chars']]
        return text or cfg.messages['answers']['history_table']

    def _history(self, session, parsed, result):
        cfg = get_settings()
        # Verification codes stay out of model history; labelled credentials are already masked.
        if not parsed.code:
            session['history'].extend([{'role': 'user', 'content': self.flows.hide_pin(session, parsed.text)}, {'role': 'assistant', 'content': self.flows.hide_pin(session, mask_text(self._history_text(result)))}])
            session['history'] = session['history'][-cfg.session['history_turns'] * 2:]
