import logging
from collections import deque

from jarvis.core.config import Config

log = logging.getLogger(__name__)


class ShortTermMemory:
    def __init__(self, config: Config):
        max_n = config.get("memory.short_term.max_interactions", 20)
        self._history: deque[dict] = deque(maxlen=max_n)

    def add(self, role: str, content: str):
        self._history.append({"role": role, "content": content})

    def get_context(self) -> list[dict]:
        return list(self._history)

    def clear(self):
        self._history.clear()

    @property
    def last(self) -> dict | None:
        return self._history[-1] if self._history else None
