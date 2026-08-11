"""Immutable runtime snapshots without UI or visualization state."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Any

from runtime.clock import SimulationClock
from runtime.entities import EntityBatch, SimulationEntity
from runtime.events import BaseEvent
from runtime.metrics import MetricsRuntime
from runtime.queues import QueueEntry, QueuePolicy, QueueRegistry, QueueStatistics, SimulationQueue
from runtime.resources import Resource
from runtime.scenario import ScenarioRuntime
from runtime.state import RuntimeStatistics, SimulationState


@dataclass(frozen=True, slots=True)
class QueueSnapshot:
    queue_id: str
    policy: QueuePolicy
    capacity: int | None
    entries: tuple[tuple[str, object, int, int, float], ...]
    statistics: QueueStatistics


@dataclass(frozen=True, slots=True)
class RuntimeSnapshot:
    version: str
    simulation_time: float
    event_counter: int
    entities: tuple[SimulationEntity, ...]
    entity_batches: tuple[EntityBatch, ...]
    resources: tuple[Resource, ...]
    queues: tuple[QueueSnapshot, ...]
    scheduler: tuple[BaseEvent, ...]
    metrics: dict[str, object]
    scenario: ScenarioRuntime
    runtime_statistics: RuntimeStatistics
    runtime_metadata: dict[str, Any]
    random_state: dict[str, object] | None = None


class SnapshotRuntime:
    """Creates and restores runtime snapshots."""

    SNAPSHOT_VERSION = "runtime-snapshot-v1"

    def create_snapshot(self, state: SimulationState, *, random_state: dict[str, object] | None = None) -> RuntimeSnapshot:
        state.statistics.snapshots_created += 1
        state.metrics.increment("snapshot_count")
        return RuntimeSnapshot(
            version=self.SNAPSHOT_VERSION,
            simulation_time=state.clock.current_time,
            event_counter=state.clock.event_counter,
            entities=state.entities.entities(),
            entity_batches=state.entities.batches(),
            resources=state.resources.resources(),
            queues=self._snapshot_queues(state.queues),
            scheduler=state.scheduler.pending_events(),
            metrics=state.metrics.snapshot(),
            scenario=state.scenario,
            runtime_statistics=replace(state.statistics),
            runtime_metadata=dict(state.runtime_metadata),
            random_state=random_state,
        )

    def restore_snapshot(self, state: SimulationState, snapshot: RuntimeSnapshot) -> None:
        if snapshot.version != self.SNAPSHOT_VERSION:
            raise ValueError(f"unsupported snapshot version: {snapshot.version}")
        state.clock.reset()
        state.clock.advance_to(snapshot.simulation_time)
        state.clock.event_counter = snapshot.event_counter
        state.scheduler.reset()
        state.entities.clear()
        state.resources.clear()
        state.queues.clear()
        for entity in snapshot.entities:
            state.entities.register_entity(entity)
        for batch in snapshot.entity_batches:
            state.entities.register_batch(batch)
        for resource in snapshot.resources:
            state.resources.register(resource)
        for queue_snapshot in snapshot.queues:
            queue: SimulationQueue[object] = SimulationQueue(
                queue_snapshot.queue_id,
                policy=queue_snapshot.policy,
                capacity=queue_snapshot.capacity,
            )
            for item_id, item, priority, _sequence_id, enqueued_time in queue_snapshot.entries:
                queue.restore_entry(QueueEntry(item_id, item, priority, _sequence_id, enqueued_time))
            queue.statistics = replace(queue_snapshot.statistics)
            state.queues.register(queue)
        for event in sorted(snapshot.scheduler, key=lambda item: item.sequence_id):
            state.scheduler.schedule(event, current_time=snapshot.simulation_time)
        state.metrics.restore(snapshot.metrics)
        state.statistics = replace(snapshot.runtime_statistics)

    def _snapshot_queues(self, queues: QueueRegistry) -> tuple[QueueSnapshot, ...]:
        snapshots: list[QueueSnapshot] = []
        for queue in queues.queues():
            entries = tuple(
                (entry.item_id, entry.item, entry.priority, entry.sequence_id, entry.enqueued_time)
                for entry in queue.entries()
            )
            snapshots.append(
                QueueSnapshot(
                    queue.queue_id,
                    queue.policy,
                    queue.capacity,
                    entries,
                    replace(queue.statistics),
                )
            )
        return tuple(snapshots)
