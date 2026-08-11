"""Generic finite-capacity runtime resources."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping


class ResourceState(StrEnum):
    IDLE = "idle"
    RESERVED = "reserved"
    BUSY = "busy"
    BLOCKED = "blocked"
    FAILED = "failed"
    REPAIR = "repair"


def _freeze(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class Resource:
    """Domain-neutral finite-capacity resource."""

    resource_id: str
    resource_type: str
    capacity: int = 1
    availability: float = 1.0
    state: ResourceState = ResourceState.IDLE
    occupied_capacity: int = 0
    queue_id: str | None = None
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.resource_id:
            raise ValueError("resource_id is required")
        if not self.resource_type:
            raise ValueError("resource_type is required")
        if self.capacity <= 0:
            raise ValueError("resource capacity must be positive")
        if not 0 <= self.availability <= 1:
            raise ValueError("resource availability must be between 0 and 1")
        if not 0 <= self.occupied_capacity <= self.capacity:
            raise ValueError("occupied_capacity must be within resource capacity")
        object.__setattr__(self, "metadata", _freeze(self.metadata))

    @property
    def available_capacity(self) -> int:
        if self.state in {ResourceState.FAILED, ResourceState.REPAIR, ResourceState.BLOCKED}:
            return 0
        return self.capacity - self.occupied_capacity

    @property
    def utilization(self) -> float:
        return self.occupied_capacity / self.capacity

    def with_state(self, state: ResourceState, *, occupied_capacity: int | None = None) -> "Resource":
        return replace(
            self,
            state=state,
            occupied_capacity=self.occupied_capacity if occupied_capacity is None else occupied_capacity,
        )
