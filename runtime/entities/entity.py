"""Generic simulation entities and batches."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum
from types import MappingProxyType
from typing import Any, Mapping

from runtime.contracts.types import Time


class EntityLifecycleState(StrEnum):
    CREATED = "created"
    ACTIVE = "active"
    HOLD = "hold"
    COMPLETED = "completed"
    DISPOSED = "disposed"


def _freeze(value: Mapping[str, Any] | None) -> Mapping[str, Any]:
    return MappingProxyType(dict(value or {}))


@dataclass(frozen=True, slots=True)
class SimulationEntity:
    """Domain-neutral simulation entity."""

    entity_id: str
    entity_type: str
    creation_time: Time
    state: str = "created"
    metadata: Mapping[str, Any] = field(default_factory=dict)
    attributes: Mapping[str, Any] = field(default_factory=dict)
    tags: frozenset[str] = field(default_factory=frozenset)
    lifecycle_state: EntityLifecycleState = EntityLifecycleState.CREATED

    def __post_init__(self) -> None:
        if not self.entity_id:
            raise ValueError("entity_id is required")
        if not self.entity_type:
            raise ValueError("entity_type is required")
        object.__setattr__(self, "metadata", _freeze(self.metadata))
        object.__setattr__(self, "attributes", _freeze(self.attributes))
        object.__setattr__(self, "tags", frozenset(self.tags))

    def with_lifecycle(self, lifecycle_state: EntityLifecycleState, *, state: str | None = None) -> "SimulationEntity":
        return replace(self, lifecycle_state=lifecycle_state, state=self.state if state is None else state)


@dataclass(frozen=True, slots=True)
class EntityBatch:
    """Aggregated entity representation for high-throughput simulations."""

    batch_id: str
    entity_type: str
    quantity: int
    creation_time: Time
    member_entity_ids: tuple[str, ...] = field(default_factory=tuple)
    state: str = "created"
    metadata: Mapping[str, Any] = field(default_factory=dict)
    attributes: Mapping[str, Any] = field(default_factory=dict)
    tags: frozenset[str] = field(default_factory=frozenset)
    lifecycle_state: EntityLifecycleState = EntityLifecycleState.CREATED

    def __post_init__(self) -> None:
        if not self.batch_id:
            raise ValueError("batch_id is required")
        if not self.entity_type:
            raise ValueError("entity_type is required")
        if self.quantity <= 0:
            raise ValueError("batch quantity must be positive")
        object.__setattr__(self, "member_entity_ids", tuple(self.member_entity_ids))
        object.__setattr__(self, "metadata", _freeze(self.metadata))
        object.__setattr__(self, "attributes", _freeze(self.attributes))
        object.__setattr__(self, "tags", frozenset(self.tags))

    def with_lifecycle(self, lifecycle_state: EntityLifecycleState, *, state: str | None = None) -> "EntityBatch":
        return replace(self, lifecycle_state=lifecycle_state, state=self.state if state is None else state)
