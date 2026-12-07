"""What one run has spent, shared by the runner (the bot's calls at list price) and the judge (Jev's real spend)."""
from threading import Lock


class Spend:
    def __init__(self, limit_usd: float = 0.0):
        self.limit, self.bot, self.jev = limit_usd, 0.0, 0.0
        self._lock = Lock()

    def add_bot(self, usd: float) -> None:
        with self._lock:
            self.bot += usd

    def add_jev(self, usd: float) -> None:
        with self._lock:
            self.jev += usd

    @property
    def total(self) -> float:
        with self._lock:
            return self.bot + self.jev

    def exhausted(self) -> bool:
        """0 means no limit."""
        return bool(self.limit) and self.total >= self.limit
