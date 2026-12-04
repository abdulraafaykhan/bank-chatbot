"""Per-model circuit breaker and per-minute headroom for the agent model chain."""

import time
from collections import deque
from threading import Lock

from app.config import get_settings
from app.log import log
from app.reasons import note


class ModelBusy(RuntimeError):
    """The model has no headroom for this request; the turn moves to the next model without sending anything."""


def _chain(exc):
    # A framework may wrap the provider error, so look at what caused it too.
    for _ in range(5):
        if exc is None:
            return
        yield exc
        exc = exc.__cause__ or exc.__context__


def failure_status(exc) -> int | None:
    """HTTP status of a provider failure (OpenAI/Groq `status_code`, Gemini `code`); None for timeouts and other errors."""
    for error in _chain(exc):
        status = getattr(error, 'status_code', None) or getattr(error, 'code', None)
        if isinstance(status, int):
            return status
    return None


def retry_after(exc) -> float | None:
    """Seconds from a Retry-After header on the failed response, when the provider sent one."""
    for error in _chain(exc):
        headers = getattr(getattr(error, 'response', None), 'headers', None)
        try:
            if headers is not None and 'retry-after' in headers:
                return float(headers['retry-after'])
        except (TypeError, ValueError):
            return None
    return None


class ModelHealth:
    """Cooling models plus requests and tokens sent in the last minute. In memory on purpose: it only has to outlive one provider outage."""

    def __init__(self, clock=time.monotonic):
        self.clock, self.lock = clock, Lock()
        self.cooling, self.bad, self.window = {}, {}, {}

    def cooling_for(self, model: str) -> float:
        """Seconds until the model may be used again; 0 when it is available."""
        return max(0.0, self.cooling.get(model, 0.0) - self.clock())

    def _recent(self, model, now):
        window = self.window.setdefault(model, deque())
        while window and now - window[0][0] >= 60:
            window.popleft()
        return window

    def refusal(self, model: str, tokens: int) -> str | None:
        """Why this model cannot take a request of `tokens` right now (None when it can). Called before anything is sent."""
        with self.lock:
            now = self.clock()
            if self.cooling.get(model, 0.0) > now:
                return 'cooling'
            limit = get_settings().llm.model_limits.get(model)
            if limit is None:
                return None
            window = self._recent(model, now)
            if len(window) >= limit.rpm:
                return 'requests_per_minute'
            if sum(spent for _, spent in window) + tokens > limit.tpm:
                return 'tokens_per_minute'
            return None

    def reserve(self, model: str, tokens: int) -> None:
        with self.lock:
            now = self.clock()
            self._recent(model, now).append((now, tokens))

    def succeeded(self, model: str) -> None:
        with self.lock:
            self.bad[model] = 0

    def failed(self, model: str, status: int | None, retry_after_seconds: float | None = None) -> None:
        """A 429 cools the model at once; 400/413 only after `llm.bad_request_threshold` in a row."""
        cfg = get_settings().llm
        if status == 429:
            self._cool(model, retry_after_seconds or cfg.cooldown_seconds, status, 'rate limited')
        elif status in {400, 413}:
            with self.lock:
                self.bad[model] = self.bad.get(model, 0) + 1
                repeated = self.bad[model] >= cfg.bad_request_threshold
            if repeated:
                self._cool(model, cfg.bad_request_cooldown_seconds, status, 'repeated bad requests')

    def _cool(self, model, seconds, status, why):
        with self.lock:
            self.cooling[model] = self.clock() + seconds
            self.bad[model] = 0
        with log.span('LLM', 'model cooldown', type='cooldown', model=model, http_status=status, seconds=round(seconds, 1), why=why):
            note('rate_limited' if status == 429 else 'circuit_open', model=model, seconds=round(seconds, 1))
