"""Registry that owns all generic entities and entity batches."""

from __future__ import annotations

from runtime.contracts.errors import InvariantViolation
from runtime.contracts.types import Time
from runtime.entities.entity import EntityBatch, EntityLifecycleState, SimulationEntity


class EntityRegistry:
    """Single owner for entity and batch records."""

    _ALLOWED_TRANSITIONS: dict[EntityLifecycleState, set[EntityLifecycleState]] = {
        EntityLifecycleState.CREATED: {EntityLifecycleState.ACTIVE, EntityLifecycleState.DISPOSED},
        EntityLifecycleState.ACTIVE: {
            EntityLifecycleState.HOLD,
            EntityLifecycleState.COMPLETED,
            EntityLifecycleState.DISPOSED,
        },
        EntityLifecycleState.HOLD: {EntityLifecycleState.ACTIVE, EntityLifecycleState.DISPOSED},
        EntityLifecycleState.COMPLETED: {EntityLifecycleState.DISPOSED},
        EntityLifecycleState.DISPOSED: set(),
    }

    def __init__(self) -> None:
        self._entities: dict[str, SimulationEntity] = {}
        self._batches: dict[str, EntityBatch] = {}
        self._next_entity_id = 0
        self._next_batch_id = 0

    def create_entity(self, entity_type: str, *, creation_time: Time = 0.0, **kwargs: object) -> SimulationEntity:
        entity_id = f"entity-{self._next_entity_id:012d}"
        self._next_entity_id += 1
        entity = SimulationEntity(entity_id=entity_id, entity_type=entity_type, creation_time=creation_time, **kwargs)
        self.register_entity(entity)
        return entity

    def create_batch(self, entity_type: str, quantity: int, *, creation_time: Time = 0.0, **kwargs: object) -> EntityBatch:
        batch_id = f"batch-{self._next_batch_id:012d}"
        self._next_batch_id += 1
        batch = EntityBatch(
            batch_id=batch_id,
            entity_type=entity_type,
            quantity=quantity,
            creation_time=creation_time,
            **kwargs,
        )
        self.register_batch(batch)
        return batch

    def register_entity(self, entity: SimulationEntity) -> None:
        if entity.entity_id in self._entities or entity.entity_id in self._batches:
            raise InvariantViolation(f"duplicate entity id: {entity.entity_id}")
        self._entities[entity.entity_id] = entity

    def register_batch(self, batch: EntityBatch) -> None:
        if batch.batch_id in self._entities or batch.batch_id in self._batches:
            raise InvariantViolation(f"duplicate batch id: {batch.batch_id}")
        self._batches[batch.batch_id] = batch

    def replace_entity(self, entity: SimulationEntity) -> None:
        if entity.entity_id not in self._entities:
            raise InvariantViolation(f"entity not found for replacement: {entity.entity_id}")
        self._entities[entity.entity_id] = entity

    def replace_batch(self, batch: EntityBatch) -> None:
        if batch.batch_id not in self._batches:
            raise InvariantViolation(f"batch not found for replacement: {batch.batch_id}")
        self._batches[batch.batch_id] = batch

    def get_entity(self, entity_id: str) -> SimulationEntity:
        try:
            return self._entities[entity_id]
        except KeyError as exc:
            raise InvariantViolation(f"entity not found: {entity_id}") from exc

    def get_batch(self, batch_id: str) -> EntityBatch:
        try:
            return self._batches[batch_id]
        except KeyError as exc:
            raise InvariantViolation(f"batch not found: {batch_id}") from exc

    def exists(self, item_id: str) -> bool:
        return item_id in self._entities or item_id in self._batches

    def transition_entity(
        self,
        entity_id: str,
        lifecycle_state: EntityLifecycleState,
        *,
        state: str | None = None,
    ) -> SimulationEntity:
        entity = self.get_entity(entity_id)
        self._validate_transition(entity.lifecycle_state, lifecycle_state)
        updated = entity.with_lifecycle(lifecycle_state, state=state)
        self._entities[entity_id] = updated
        return updated

    def transition_batch(
        self,
        batch_id: str,
        lifecycle_state: EntityLifecycleState,
        *,
        state: str | None = None,
    ) -> EntityBatch:
        batch = self.get_batch(batch_id)
        self._validate_transition(batch.lifecycle_state, lifecycle_state)
        updated = batch.with_lifecycle(lifecycle_state, state=state)
        self._batches[batch_id] = updated
        return updated

    def entities(self) -> tuple[SimulationEntity, ...]:
        return tuple(self._entities.values())

    def batches(self) -> tuple[EntityBatch, ...]:
        return tuple(self._batches.values())

    def entity_count(self) -> int:
        return len(self._entities)

    def batch_count(self) -> int:
        return len(self._batches)

    def clear(self) -> None:
        self._entities.clear()
        self._batches.clear()
        self._next_entity_id = 0
        self._next_batch_id = 0

    def _validate_transition(self, current: EntityLifecycleState, target: EntityLifecycleState) -> None:
        if target not in self._ALLOWED_TRANSITIONS[current]:
            raise InvariantViolation(f"invalid entity lifecycle transition: {current} -> {target}")
