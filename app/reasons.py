"""Reason codes are set in code where a decision is made and explained from config/reasons.yaml.

Nothing here may break a chat turn: every call is wrapped and a failure is dropped.
"""

from app.config import get_settings
from app.log import log, span_stack


def note(code: str, /, **detail) -> None:
    """Record why this turn went the way it did. The entry keeps the id of the open span, so the dashboard can link the reason to the step that caused it."""
    try:
        if code not in get_settings().reasons['turn_reasons']:
            log.step('OBS', 'unknown reason code', code=code, level='WARNING')
        stack = span_stack.get()
        log.trace(reason_codes=[code], reasons=[{'code': code, 'span_id': stack[-1]['span_id'] if stack else None, **({'detail': detail} if detail else {})}])
    except Exception:
        pass


def decide(outcome: str, intent: str, route: str) -> None:
    """The turn's outcome, intent and answering path, set by the router step that answered."""
    try:
        cfg = get_settings().reasons
        if outcome not in cfg['outcomes'] or intent not in cfg['intents'] or route not in cfg['routes']:
            log.step('OBS', 'unknown outcome, intent or route', outcome=outcome, intent=intent, route=route, level='WARNING')
        log.trace(outcome=outcome, intent=intent, route=route)
    except Exception:
        pass


def upload_reason(code: str, where: str = '') -> dict:
    """One status_reason entry: {code, where, message, severity, retryable}."""
    entry = get_settings().reasons['upload_reasons'][code]
    return {'code': code, 'where': where, 'message': entry['message'], 'severity': entry['severity'], 'retryable': entry['retryable']}
