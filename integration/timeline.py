"""Ordered execution timeline for future visualization and debugging."""

from __future__ import annotations

from runtime.contracts import InvariantViolation
from runtime.events import BaseEvent
from runtime.entities import EntityBatch, SimulationEntity
from runtime.resources import Resource
from warehouse.domain import WarehouseDomain
from warehouse.operational.context import OperationTimelineRecord
from runtime import SimulationRuntime

from integration.trace import SimulationTraceEntry


class TimelineRuntime:
    """Stores deterministic event history independently from runtime logs."""

    def __init__(self) -> None:
        self._entries: list[SimulationTraceEntry] = []
        self._operation_entries: list[OperationTimelineRecord] = []

    def record(
        self,
        event: BaseEvent,
        runtime: SimulationRuntime,
        domain: WarehouseDomain,
        previous_digest: dict[str, object],
        new_digest: dict[str, object],
        *,
        result: str = "ok",
    ) -> SimulationTraceEntry:
        entity_id = event.entity_refs[0] if event.entity_refs else None
        entity_type = self._entity_type(entity_id, runtime) if entity_id is not None else None
        resource_id = event.resource_refs[0] if event.resource_refs else None
        queue = self._changed_queues(previous_digest, new_digest)
        entry = SimulationTraceEntry(
            simulation_time=runtime.clock.current_time,
            sequence_id=event.sequence_id,
            event_id=event.event_id,
            event_type=event.event_type,
            entity_id=entity_id,
            entity_type=entity_type,
            resource_id=resource_id,
            queue=queue,
            previous_state=self._state_for(entity_id, previous_digest),
            new_state=self._state_for(entity_id, new_digest),
            duration=max(0.0, event.scheduled_time - event.creation_time),
            result=result,
        )
        self._entries.append(entry)
        return entry

    def record_operation(self, record: OperationTimelineRecord) -> None:
        key = self._operation_sort_key(record)
        if not self._operation_entries or key >= self._operation_sort_key(self._operation_entries[-1]):
            self._operation_entries.append(record)
            return

        low = 0
        high = len(self._operation_entries)
        while low < high:
            middle = (low + high) // 2
            if self._operation_sort_key(self._operation_entries[middle]) <= key:
                low = middle + 1
            else:
                high = middle
        self._operation_entries.insert(low, record)

    def validate(self, *, event_counter: int) -> None:
        if len(self._entries) != event_counter:
            raise InvariantViolation("timeline event count does not match runtime event counter")
        ordered = sorted(self._entries, key=lambda entry: (entry.simulation_time, entry.sequence_id))
        if self._entries != ordered:
            raise InvariantViolation("timeline is not strictly chronological")
        ids = [entry.event_id for entry in self._entries]
        if len(ids) != len(set(ids)):
            raise InvariantViolation("timeline contains duplicated events")
        if any(not entry.result for entry in self._entries):
            raise InvariantViolation("timeline entry has empty result")
        operation_times = [entry.simulation_time for entry in self._operation_entries]
        if operation_times != sorted(operation_times):
            raise InvariantViolation("operational timeline is not chronological")
        if any(
            record.service_duration < 0 or record.travel_duration < 0 or record.waiting_duration < 0
            for record in self._operation_entries
        ):
            raise InvariantViolation("operational timeline contains negative duration")

    def filter(
        self,
        *,
        entity_id: str | None = None,
        resource_id: str | None = None,
        queue_id: str | None = None,
        event_type: str | None = None,
    ) -> tuple[SimulationTraceEntry, ...]:
        entries = self._entries
        if entity_id is not None:
            entries = [entry for entry in entries if entry.entity_id == entity_id]
        if resource_id is not None:
            entries = [entry for entry in entries if entry.resource_id == resource_id]
        if queue_id is not None:
            entries = [entry for entry in entries if entry.queue and queue_id in entry.queue.split(",")]
        if event_type is not None:
            entries = [entry for entry in entries if entry.event_type == event_type]
        return tuple(entries)

    def entity_history(self, entity_id: str) -> tuple[SimulationTraceEntry, ...]:
        return self.filter(entity_id=entity_id)

    def resource_history(self, resource_id: str) -> tuple[SimulationTraceEntry, ...]:
        return self.filter(resource_id=resource_id)

    def queue_history(self, queue_id: str) -> tuple[SimulationTraceEntry, ...]:
        return self.filter(queue_id=queue_id)

    def event_history(self, event_type: str) -> tuple[SimulationTraceEntry, ...]:
        return self.filter(event_type=event_type)

    def signatures(self) -> tuple[tuple[object, ...], ...]:
        event_signatures = tuple(("event", *entry.signature()) for entry in self._entries)
        operation_signatures = tuple(("operation", *entry.signature()) for entry in self._operation_entries)
        return event_signatures + operation_signatures

    def to_dict(self) -> list[dict[str, object]]:
        return [entry.to_dict() for entry in self._entries]

    def operational_to_dict(self) -> list[dict[str, object]]:
        return [entry.to_dict() for entry in self._operation_entries]

    def clear(self) -> None:
        self._entries.clear()
        self._operation_entries.clear()

    @property
    def entries(self) -> tuple[SimulationTraceEntry, ...]:
        return tuple(self._entries)

    @property
    def operational_entries(self) -> tuple[OperationTimelineRecord, ...]:
        return tuple(self._operation_entries)

    def _entity_type(self, entity_id: str | None, runtime: SimulationRuntime) -> str | None:
        if entity_id is None:
            return None
        try:
            entity: SimulationEntity = runtime.entities.get_entity(entity_id)
            return entity.entity_type
        except InvariantViolation:
            try:
                batch: EntityBatch = runtime.entities.get_batch(entity_id)
                return batch.entity_type
            except InvariantViolation:
                return None

    def _operation_sort_key(self, entry: OperationTimelineRecord) -> tuple[float, str, str]:
        return (entry.simulation_time, entry.operation_id, entry.phase)

    def _changed_queues(self, previous_digest: dict[str, object], new_digest: dict[str, object]) -> str | None:
        previous = previous_digest.get("queues", {})
        new = new_digest.get("queues", {})
        if not isinstance(previous, dict) or not isinstance(new, dict):
            return None
        changed = tuple(queue_id for queue_id, size in new.items() if previous.get(queue_id) != size)
        return ",".join(changed) if changed else None

    def _state_for(self, entity_id: str | None, digest: dict[str, object]) -> dict[str, object]:
        if entity_id is None:
            return {
                "clock": digest.get("time"),
                "pending_events": digest.get("pending_events"),
            }
        entities = digest.get("entities", {})
        batches = digest.get("batches", {})
        if isinstance(entities, dict) and entity_id in entities:
            return dict(entities[entity_id])
        if isinstance(batches, dict) and entity_id in batches:
            return dict(batches[entity_id])
        return {"missing": entity_id}
