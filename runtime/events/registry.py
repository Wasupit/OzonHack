"""Typed event handler registry without reflection or switch statements."""

from __future__ import annotations

from typing import Callable, Protocol, TypeAlias

from runtime.contracts.errors import RuntimeConfigurationError
from runtime.events.base import BaseEvent


class EventHandler(Protocol):
    """Callable contract implemented by future process/domain handlers."""

    def __call__(self, event: BaseEvent, runtime: object) -> object:
        ...


EventHandlerFn: TypeAlias = Callable[[BaseEvent, object], object]


class EventRegistry:
    """Owns the mapping from event type to handler."""

    def __init__(self) -> None:
        self._handlers: dict[str, EventHandlerFn] = {}

    def register(self, event_type: str, handler: EventHandlerFn) -> None:
        if not event_type:
            raise RuntimeConfigurationError("event_type is required")
        if event_type in self._handlers:
            raise RuntimeConfigurationError(f"event type already registered: {event_type}")
        self._handlers[event_type] = handler

    def unregister(self, event_type: str) -> None:
        if event_type not in self._handlers:
            raise RuntimeConfigurationError(f"event type is not registered: {event_type}")
        del self._handlers[event_type]

    def get(self, event_type: str) -> EventHandlerFn:
        try:
            return self._handlers[event_type]
        except KeyError as exc:
            raise RuntimeConfigurationError(f"missing event handler: {event_type}") from exc

    def has(self, event_type: str) -> bool:
        return event_type in self._handlers

    def clear(self) -> None:
        self._handlers.clear()

    def registered_event_types(self) -> tuple[str, ...]:
        return tuple(sorted(self._handlers))
