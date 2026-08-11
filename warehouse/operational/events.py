"""Operational event envelopes used by P5 execution runtime."""

from __future__ import annotations

from typing import Any, Mapping

from runtime.events import BaseEvent


class OperationalEvent(BaseEvent):
    EVENT_TYPE = "OperationalEvent"

    def __init__(
        self,
        scheduled_time: float,
        *,
        event_id: str = "",
        event_type: str | None = None,
        priority: int = 50,
        sequence_id: int = -1,
        source: str = "operational_runtime",
        parent_event: str | None = None,
        entity_refs: tuple[str, ...] = (),
        resource_refs: tuple[str, ...] = (),
        payload: Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        creation_time: float = 0.0,
    ) -> None:
        super().__init__(
            event_id=event_id,
            event_type=event_type or self.EVENT_TYPE,
            scheduled_time=scheduled_time,
            priority=priority,
            sequence_id=sequence_id,
            source=source,
            parent_event=parent_event,
            entity_refs=entity_refs,
            resource_refs=resource_refs,
            payload=payload or {},
            metadata=metadata or {},
            creation_time=creation_time,
        )


class OperationalStartEvent(OperationalEvent):
    EVENT_TYPE = "OperationalStart"


class OperationalCompleteEvent(OperationalEvent):
    EVENT_TYPE = "OperationalComplete"
