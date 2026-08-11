"""Generic event contract for every future domain event."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from types import MappingProxyType
from typing import Any, Mapping

from runtime.contracts.types import Time


def _immutable_mapping(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class BaseEvent:
    """Domain-neutral event scheduled on deterministic virtual time."""

    event_id: str
    event_type: str
    scheduled_time: Time
    priority: int = 50
    sequence_id: int = -1
    source: str | None = None
    parent_event: str | None = None
    entity_refs: tuple[str, ...] = field(default_factory=tuple)
    resource_refs: tuple[str, ...] = field(default_factory=tuple)
    payload: Mapping[str, Any] = field(default_factory=dict)
    metadata: Mapping[str, Any] = field(default_factory=dict)
    creation_time: Time = 0.0

    def __post_init__(self) -> None:
        if not self.event_type:
            raise ValueError("event_type is required")
        if self.scheduled_time < 0:
            raise ValueError("scheduled_time must be non-negative")
        if self.sequence_id < -1:
            raise ValueError("sequence_id must be -1 or non-negative")
        object.__setattr__(self, "entity_refs", tuple(self.entity_refs))
        object.__setattr__(self, "resource_refs", tuple(self.resource_refs))
        object.__setattr__(self, "payload", _immutable_mapping(self.payload))
        object.__setattr__(self, "metadata", _immutable_mapping(self.metadata))

    def with_runtime_fields(
        self,
        *,
        event_id: str | None = None,
        sequence_id: int | None = None,
        creation_time: Time | None = None,
    ) -> "BaseEvent":
        """Return a copy with scheduler-owned fields assigned."""

        return replace(
            self,
            event_id=self.event_id if event_id is None else event_id,
            sequence_id=self.sequence_id if sequence_id is None else sequence_id,
            creation_time=self.creation_time if creation_time is None else creation_time,
        )
