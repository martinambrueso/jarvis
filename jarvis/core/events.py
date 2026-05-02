import asyncio
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum, auto
from typing import Any, Callable

log = logging.getLogger(__name__)


class EventType(Enum):
    WAKE_WORD_DETECTED = auto()
    RECORDING_STARTED = auto()
    RECORDING_FINISHED = auto()
    TRANSCRIPTION_READY = auto()
    INTENT_RESOLVED = auto()
    LLM_RESPONSE_READY = auto()
    TOOL_EXECUTED = auto()
    TTS_STARTED = auto()
    TTS_FINISHED = auto()
    ERROR = auto()
    SHUTDOWN = auto()


@dataclass
class Event:
    type: EventType
    data: Any = None
    metadata: dict = field(default_factory=dict)


class EventBus:
    def __init__(self):
        self._listeners: dict[EventType, list[Callable]] = defaultdict(list)
        self._queue: asyncio.Queue[Event] = asyncio.Queue()

    def subscribe(self, event_type: EventType, callback: Callable):
        self._listeners[event_type].append(callback)

    def unsubscribe(self, event_type: EventType, callback: Callable):
        self._listeners[event_type].remove(callback)

    async def publish(self, event: Event):
        await self._queue.put(event)

    def publish_sync(self, event: Event):
        self._queue.put_nowait(event)

    async def process_events(self):
        while True:
            event = await self._queue.get()
            if event.type == EventType.SHUTDOWN:
                log.info("Shutdown event received")
                for cb in self._listeners.get(EventType.SHUTDOWN, []):
                    await self._call(cb, event)
                break
            for cb in self._listeners.get(event.type, []):
                await self._call(cb, event)
            self._queue.task_done()

    async def _call(self, cb: Callable, event: Event):
        try:
            result = cb(event)
            if asyncio.iscoroutine(result):
                await result
        except Exception:
            log.exception("Error in event handler for %s", event.type)
