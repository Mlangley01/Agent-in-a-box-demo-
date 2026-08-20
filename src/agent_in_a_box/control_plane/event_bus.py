"""
In-process Event Bus (Phase A).

Architecture v0.5: start in-process; schemas stable for later Redis Streams / NATS.
Subscribers must not assume strict ordering across different event types.
"""

from __future__ import annotations

import logging
from collections import defaultdict
from typing import Callable, DefaultDict, List

from agent_in_a_box.contracts.events import DomainEvent, EventType

logger = logging.getLogger(__name__)

EventHandler = Callable[[DomainEvent], None]


class EventBus:
    """Simple pub/sub. Thread-safety not guaranteed in Phase A (single-threaded CLI)."""

    def __init__(self) -> None:
        self._handlers: DefaultDict[EventType, List[EventHandler]] = defaultdict(list)
        self._all_handlers: List[EventHandler] = []
        self._history: List[DomainEvent] = []
        self._retain_history = True

    def subscribe(self, event_type: EventType, handler: EventHandler) -> None:
        self._handlers[event_type].append(handler)

    def subscribe_all(self, handler: EventHandler) -> None:
        """Receive every event (useful for audit bridging / metrics later)."""
        self._all_handlers.append(handler)

    def publish(self, event: DomainEvent) -> None:
        if self._retain_history:
            self._history.append(event)

        for handler in list(self._all_handlers):
            self._safe_call(handler, event)

        for handler in list(self._handlers.get(event.event_type, [])):
            self._safe_call(handler, event)

    def history(self, limit: int | None = None) -> List[DomainEvent]:
        if limit is None:
            return list(self._history)
        return list(self._history[-limit:])

    def clear_history(self) -> None:
        self._history.clear()

    @staticmethod
    def _safe_call(handler: EventHandler, event: DomainEvent) -> None:
        try:
            handler(event)
        except Exception:
            logger.exception(
                "Event handler failed for %s (%s)",
                event.event_type,
                event.event_id,
            )
