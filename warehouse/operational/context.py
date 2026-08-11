"""Operational execution state, context and results."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping

from runtime.events import BaseEvent


class OperationState(StrEnum):
    CREATED = "created"
    WAITING_QUEUE = "waiting_queue"
    WAITING_RESOURCE = "waiting_resource"
    BLOCKED = "blocked"
    STARVED = "starved"
    EXECUTING = "executing"
    TRAVELING = "traveling"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


def _freeze(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class OperationExecutionContext:
    operation_id: str
    operation_type: str
    state: OperationState
    source_event: BaseEvent
    entity_refs: tuple[str, ...]
    batch_refs: tuple[str, ...]
    resource_reservations: tuple[str, ...]
    queue_id: str
    created_time: float
    queue_enter_time: float | None = None
    queue_exit_time: float | None = None
    resource_wait_start_time: float | None = None
    resource_reserved_time: float | None = None
    execution_start_time: float | None = None
    service_time: float = 0.0
    travel_time: float = 0.0
    completion_time: float | None = None
    parent_event: str | None = None
    child_events: tuple[BaseEvent, ...] = ()
    random_stream: str = "event"
    configuration_snapshot: Mapping[str, Any] = field(default_factory=dict)
    metrics_context: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "entity_refs", tuple(self.entity_refs))
        object.__setattr__(self, "batch_refs", tuple(self.batch_refs))
        object.__setattr__(self, "resource_reservations", tuple(self.resource_reservations))
        object.__setattr__(self, "child_events", tuple(self.child_events))
        object.__setattr__(self, "configuration_snapshot", _freeze(self.configuration_snapshot))
        object.__setattr__(self, "metrics_context", _freeze(self.metrics_context))


@dataclass(frozen=True, slots=True)
class OperationExecutionResult:
    status: OperationState
    completed_entities: tuple[str, ...] = ()
    created_entities: tuple[str, ...] = ()
    released_resources: tuple[str, ...] = ()
    generated_events: tuple[BaseEvent, ...] = ()
    execution_statistics: Mapping[str, Any] = field(default_factory=dict)
    timeline_records: tuple["OperationTimelineRecord", ...] = ()
    validation_status: str = "passed"

    def __post_init__(self) -> None:
        object.__setattr__(self, "completed_entities", tuple(self.completed_entities))
        object.__setattr__(self, "created_entities", tuple(self.created_entities))
        object.__setattr__(self, "released_resources", tuple(self.released_resources))
        object.__setattr__(self, "generated_events", tuple(self.generated_events))
        object.__setattr__(self, "execution_statistics", _freeze(self.execution_statistics))
        object.__setattr__(self, "timeline_records", tuple(self.timeline_records))


@dataclass(frozen=True, slots=True)
class OperationTimelineRecord:
    simulation_time: float
    operation_id: str
    operation_type: str
    phase: str
    queue_id: str | None = None
    resource_ids: tuple[str, ...] = ()
    waiting_duration: float = 0.0
    service_duration: float = 0.0
    travel_duration: float = 0.0
    result: str = "ok"
    child_event_count: int = 0

    def __post_init__(self) -> None:
        object.__setattr__(self, "resource_ids", tuple(self.resource_ids))

    def signature(self) -> tuple[object, ...]:
        return (
            self.simulation_time,
            self.operation_id,
            self.operation_type,
            self.phase,
            self.queue_id,
            self.resource_ids,
            self.waiting_duration,
            self.service_duration,
            self.travel_duration,
            self.result,
            self.child_event_count,
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "simulation_time": self.simulation_time,
            "operation_id": self.operation_id,
            "operation_type": self.operation_type,
            "phase": self.phase,
            "queue_id": self.queue_id,
            "resource_ids": self.resource_ids,
            "waiting_duration": self.waiting_duration,
            "service_duration": self.service_duration,
            "travel_duration": self.travel_duration,
            "result": self.result,
            "child_event_count": self.child_event_count,
        }
