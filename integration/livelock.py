"""Livelock detection for repeated zero-progress execution."""

from __future__ import annotations

from collections import deque
import hashlib

from runtime.contracts import InvariantViolation
from runtime import BaseEvent, SimulationRuntime
from warehouse.domain import WarehouseDomain


class LivelockDetector:
    """Detects repeated state signatures and infinite event chains."""

    def __init__(self, *, repeat_window: int = 200) -> None:
        self.repeat_window = repeat_window
        self._recent: deque[tuple[object, ...]] = deque(maxlen=repeat_window)

    def check(
        self,
        runtime: SimulationRuntime,
        domain: WarehouseDomain,
        *,
        max_events: int,
        event: BaseEvent | None = None,
    ) -> None:
        if runtime.clock.event_counter > max_events:
            raise InvariantViolation("livelock detected: maximum event limit exceeded")
        signature = (
            runtime.clock.current_time,
            runtime.scheduler.pending_count(),
            len(domain.state.item_batches),
            sum(batch.quantity for batch in domain.state.item_batches.values() if batch.state == "completed"),
            len(domain.state.ktys),
            sum(1 for kty in domain.state.ktys.values() if kty.state == "completed"),
            sum(1 for pallet in domain.state.pallets.values() if pallet.state == "completed"),
            sum(1 for truck in domain.state.trucks.values() if truck.state == "completed"),
            tuple((queue.queue_id, queue.size) for queue in runtime.queues.queues()),
            self._domain_digest(domain),
            (event.event_type, event.entity_refs, event.resource_refs) if event is not None else None,
        )
        self._recent.append(signature)
        if len(self._recent) == self.repeat_window and len(set(self._recent)) == 1:
            raise InvariantViolation("livelock detected: state signature repeated without progress")

    def reset(self) -> None:
        self._recent.clear()

    def _domain_digest(self, domain: WarehouseDomain) -> bytes:
        dynamic_entities = tuple(
            sorted(
                (
                    entity.entity_id,
                    entity.state,
                    repr(tuple(sorted(dict(entity.attributes).items()))),
                )
                for store in (
                    domain.state.ktys,
                    domain.state.pallets,
                    domain.state.trucks,
                    domain.state.outbound_gates,
                )
                for entity in store.values()
            )
        )
        batches = tuple(
            sorted(
                (
                    batch.batch_id,
                    batch.state,
                    repr(tuple(sorted(dict(batch.attributes).items()))),
                )
                for batch in domain.state.item_batches.values()
            )
        )
        operations = tuple(
            sorted(
                (
                    context.operation_id,
                    context.state.value,
                    context.queue_id,
                    context.resource_reservations,
                    context.completion_time,
                )
                for context in domain.operational.contexts.values()
            )
        )
        payload = repr((dynamic_entities, batches, operations)).encode("utf-8")
        return hashlib.sha256(payload).digest()
