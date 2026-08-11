"""Operational execution runtime built on top of SimulationRuntime."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import Callable, TYPE_CHECKING

from runtime import BaseEvent, EventExecutionResult, SimulationRuntime
from runtime.contracts import InvariantViolation
from runtime.queues import QueuePolicy, SimulationQueue
from warehouse.operational.context import (
    OperationExecutionContext,
    OperationState,
    OperationTimelineRecord,
)
from warehouse.operational.contracts import OperationServiceContract, OperationType
from warehouse.operational.diagnostics import OperationalDiagnostics
from warehouse.operational.events import OperationalCompleteEvent, OperationalStartEvent
from warehouse.operational.failure import FailureRuntime
from warehouse.operational.service_time import ServiceTimeRuntime
from warehouse.operational.snapshot import OperationalRuntimeSnapshot
from warehouse.operational.travel import TravelRuntime

if TYPE_CHECKING:
    from warehouse.domain import WarehouseDomain

OperationHandler = Callable[[BaseEvent, SimulationRuntime], EventExecutionResult]


@dataclass(slots=True)
class OperationalResourceStatistics:
    resource_id: str
    busy_time: float = 0.0
    reservation_count: int = 0
    release_count: int = 0
    execution_count: int = 0
    last_reserved_time: float | None = None

    def idle_time(self, current_time: float) -> float:
        return max(0.0, current_time - self.busy_time)


class OperationalExecutionRuntime:
    """Executes warehouse operations with queues, reservations and virtual time."""

    def __init__(self, domain: WarehouseDomain) -> None:
        self.domain = domain
        self.runtime = domain.runtime
        self.service_time = ServiceTimeRuntime(self.runtime.random)
        self.travel = TravelRuntime(self.service_time)
        self.diagnostics = OperationalDiagnostics()
        self.contracts: dict[str, OperationServiceContract] = {}
        self.handlers: dict[str, OperationHandler] = {}
        self.contexts: dict[str, OperationExecutionContext] = {}
        self.resource_statistics: dict[str, OperationalResourceStatistics] = {}
        self._timeline_records: list[OperationTimelineRecord] = []
        self._next_operation_id = 0
        self._initialized = False
        self.starvation_count = 0
        self.failure_runtime = FailureRuntime(self)

    def initialize(self) -> None:
        if self._initialized:
            return
        self.runtime.register_event_handler(OperationalStartEvent.EVENT_TYPE, self.handle_start)
        self.runtime.register_event_handler(OperationalCompleteEvent.EVENT_TYPE, self.handle_complete)
        self.failure_runtime.initialize()
        for contract in self._default_contracts():
            self.register_contract(contract)
        self._initialized = True

    def register_contract(self, contract: OperationServiceContract) -> None:
        self.contracts[contract.operation_type.value] = contract
        if not self.runtime.queues.exists(contract.queue_id):
            self.runtime.queues.register(
                SimulationQueue(
                    contract.queue_id,
                    policy=self._queue_policy(contract.queue_policy),
                    capacity=contract.queue_capacity,
                )
            )

    def register_handler(self, operation_type: OperationType | str, handler: OperationHandler) -> None:
        self.handlers[str(operation_type)] = handler

    def request(self, operation_type: OperationType | str, event: BaseEvent) -> EventExecutionResult:
        if not self.domain.configuration.operational_enabled:
            handler = self.handlers[str(operation_type)]
            return handler(event, self.runtime)
        operation_id = self._operation_id()
        contract = self._contract(operation_type)
        context = OperationExecutionContext(
            operation_id=operation_id,
            operation_type=contract.operation_type.value,
            state=OperationState.CREATED,
            source_event=event,
            entity_refs=event.entity_refs,
            batch_refs=tuple(ref for ref in event.entity_refs if ref.startswith("item-batch")),
            resource_reservations=(),
            queue_id=contract.queue_id,
            created_time=self.runtime.clock.current_time,
            parent_event=event.event_id,
            random_stream="event",
            configuration_snapshot={
                "service_distribution": self.domain.configuration.service_time_distribution,
                "travel_distribution": self.domain.configuration.travel_time_distribution,
            },
            metrics_context={"event_type": event.event_type},
        )
        self.contexts[operation_id] = context
        event_refs = event.entity_refs
        return EventExecutionResult(
            (
                OperationalStartEvent(
                    self.runtime.clock.current_time,
                    parent_event=event.event_id,
                    entity_refs=event_refs,
                    payload={"operation_id": operation_id},
                ),
            )
        )

    def handle_start(self, event: BaseEvent, runtime: SimulationRuntime) -> EventExecutionResult:
        operation_id = str(event.payload["operation_id"])
        context = self.contexts[operation_id]
        contract = self._contract(context.operation_type)
        queue = runtime.queues.get(contract.queue_id)
        now = runtime.clock.current_time
        if not queue.contains(operation_id):
            try:
                queue.enqueue(operation_id, operation_id, current_time=now)
            except InvariantViolation:
                self._update_context(context, state=OperationState.BLOCKED)
                self._record(context, "blocking_started", now, queue_id=contract.queue_id, result="blocked")
                runtime.metrics.increment("operation_retries")
                runtime.metrics.observe("blocked_time", self.domain.configuration.operational_retry_delay_hours, now)
                runtime.metrics.observe("blocking_time", self.domain.configuration.operational_retry_delay_hours, now)
                return self._retry(context, event)
            if context.state == OperationState.BLOCKED:
                self._record(
                    context,
                    "blocking_finished",
                    now,
                    queue_id=contract.queue_id,
                    waiting_duration=max(0.0, now - context.created_time),
                )
            context = self._update_context(context, state=OperationState.WAITING_QUEUE, queue_enter_time=now)
            self._record(context, "queue_enter", now, queue_id=contract.queue_id)
            runtime.metrics.increment("queue_operations")
            runtime.metrics.observe("queue_utilization", self._queue_utilization(queue), now, tags={"queue_id": queue.queue_id})

        head = queue.peek()
        if head is None:
            context = self._update_context(context, state=OperationState.STARVED)
            self.starvation_count += 1
            self._record(context, "starved", now, queue_id=contract.queue_id, result="starved")
            runtime.metrics.increment("operation_starvation")
            runtime.metrics.observe("starved_time", self.domain.configuration.operational_retry_delay_hours, now)
            runtime.metrics.observe("starvation_time", self.domain.configuration.operational_retry_delay_hours, now)
            return EventExecutionResult()
        if head.item_id != operation_id:
            runtime.metrics.observe("queue_wait_time", self.domain.configuration.operational_retry_delay_hours, now)
            return self._retry(context, event)

        resources = self._available_resources(contract.resource_types)
        if len(resources) != len(contract.resource_types):
            context = self._update_context(
                context,
                state=OperationState.WAITING_RESOURCE,
                resource_wait_start_time=context.resource_wait_start_time if context.resource_wait_start_time is not None else now,
            )
            self._record(context, "waiting_resource", now, queue_id=contract.queue_id, result="waiting_resource")
            runtime.metrics.observe("resource_wait_time", self.domain.configuration.operational_retry_delay_hours, now)
            return self._retry(context, event)

        queue.dequeue(current_time=now)
        reservations: list[str] = []
        for resource_id in resources:
            reservation = runtime.reservations.request(
                resource_id,
                owner_event_id=event.event_id,
                entity_refs=context.entity_refs,
                current_time=now,
            )
            busy = runtime.reservations.start(reservation.reservation_id)
            reservations.append(busy.reservation_id)
            stats = self.resource_statistics.setdefault(resource_id, OperationalResourceStatistics(resource_id))
            stats.reservation_count += 1
            stats.execution_count += 1
            stats.last_reserved_time = now

        travel_duration = self.travel.sample(contract.travel_time)
        service_duration = self._service_duration(contract, context.source_event, travel_duration)
        completion_time = now + service_duration + travel_duration
        queue_wait = now - context.queue_enter_time if context.queue_enter_time is not None else 0.0
        resource_wait = now - context.resource_wait_start_time if context.resource_wait_start_time is not None else 0.0
        context = self._update_context(
            context,
            state=OperationState.EXECUTING,
            resource_reservations=tuple(reservations),
            queue_exit_time=now,
            resource_reserved_time=now,
            execution_start_time=now,
            service_time=service_duration,
            travel_time=travel_duration,
            completion_time=completion_time,
        )
        self._record(context, "queue_exit", now, queue_id=contract.queue_id, waiting_duration=queue_wait)
        self._record(context, "resource_reserved", now, resource_ids=resources, waiting_duration=resource_wait)
        self._record(context, "execution_started", now, resource_ids=resources)
        runtime.metrics.observe("queue_wait_time", queue_wait, now)
        runtime.metrics.observe("service_time", service_duration, now)
        runtime.metrics.observe("execution_time", service_duration, now)
        runtime.metrics.observe("travel_time", travel_duration, now)
        runtime.metrics.observe("operation_duration", service_duration + travel_duration, now)
        runtime.metrics.observe("queue_utilization", self._queue_utilization(queue), now, tags={"queue_id": queue.queue_id})
        self.diagnostics.observe(self)
        return EventExecutionResult(
            (
                OperationalCompleteEvent(
                    completion_time,
                    parent_event=event.event_id,
                    entity_refs=context.entity_refs,
                    payload={"operation_id": operation_id},
                ),
            )
        )

    def handle_complete(self, event: BaseEvent, runtime: SimulationRuntime) -> EventExecutionResult:
        operation_id = str(event.payload["operation_id"])
        context = self.contexts[operation_id]
        if context.state == OperationState.FAILED:
            self._record(context, "operation_cancelled_after_failure", self.runtime.clock.current_time, result="failed")
            self.runtime.metrics.increment("operation_failures")
            return EventExecutionResult()
        now = runtime.clock.current_time
        resource_ids: list[str] = []
        for reservation_id in context.resource_reservations:
            reservation = runtime.reservations.get(reservation_id)
            resource_ids.append(reservation.resource_id)
            runtime.reservations.release(reservation_id)
            stats = self.resource_statistics.setdefault(reservation.resource_id, OperationalResourceStatistics(reservation.resource_id))
            stats.release_count += 1
            if stats.last_reserved_time is not None:
                stats.busy_time += max(0.0, now - stats.last_reserved_time)
                stats.last_reserved_time = None
            runtime.metrics.observe("resource_busy_time", context.service_time + context.travel_time, now, tags={"resource_id": reservation.resource_id})
            runtime.metrics.observe("resource_idle_time", stats.idle_time(now), now, tags={"resource_id": reservation.resource_id})
            runtime.metrics.observe("resource_utilization", stats.busy_time / now if now > 0 else 0.0, now, tags={"resource_id": reservation.resource_id})

        context = self._update_context(context, state=OperationState.COMPLETED)
        execution_start_time = context.execution_start_time if context.execution_start_time is not None else now
        execution_finish_time = execution_start_time + context.service_time
        self._record(
            context,
            "execution_finished",
            execution_finish_time,
            resource_ids=tuple(resource_ids),
            service_duration=context.service_time,
        )
        if context.travel_time > 0:
            self._record(context, "travel_started", execution_finish_time, resource_ids=tuple(resource_ids))
            self._record(context, "travel_finished", now, resource_ids=tuple(resource_ids), travel_duration=context.travel_time)
        self._record(context, "resource_released", now, resource_ids=tuple(resource_ids))
        handler = self.handlers[context.operation_type]
        result = handler(context.source_event, runtime)
        normalized = result if isinstance(result, EventExecutionResult) else EventExecutionResult()
        context = self._update_context(context, child_events=normalized.child_events)
        self._record(context, "operation_completed", now, child_event_count=len(normalized.child_events))
        runtime.metrics.increment("operation_count")
        runtime.metrics.observe("operation_count", runtime.metrics.counters["operation_count"], now)
        self.diagnostics.observe(self)
        return normalized

    def has_active_operations(self) -> bool:
        return any(context.state in {OperationState.EXECUTING, OperationState.WAITING_RESOURCE, OperationState.BLOCKED} for context in self.contexts.values())

    def active_operation_count(self) -> int:
        terminal = {OperationState.COMPLETED, OperationState.FAILED, OperationState.CANCELLED}
        return sum(1 for context in self.contexts.values() if context.state not in terminal)

    def record_starvation(self, operation_type: OperationType | str, *, simulation_time: float | None = None) -> None:
        now = self.runtime.clock.current_time if simulation_time is None else simulation_time
        operation_value = operation_type.value if isinstance(operation_type, OperationType) else str(operation_type)
        self.starvation_count += 1
        self.runtime.metrics.increment("operation_starvation")
        self.runtime.metrics.observe("starved_time", 0.0, now, tags={"operation_type": operation_value})
        self.runtime.metrics.observe("starvation_time", 0.0, now, tags={"operation_type": operation_value})
        self._timeline_records.append(
            OperationTimelineRecord(
                simulation_time=now,
                operation_id=f"starvation-{self.starvation_count:012d}",
                operation_type=operation_value,
                phase="starved",
                result="starved",
            )
        )

    def drain_timeline_records(self) -> tuple[OperationTimelineRecord, ...]:
        records = tuple(self._timeline_records)
        self._timeline_records.clear()
        return records

    def statistics_snapshot(self) -> dict[str, dict[str, float | int]]:
        now = self.runtime.clock.current_time
        return {
            resource_id: {
                "busy_time": stats.busy_time,
                "idle_time": stats.idle_time(now),
                "reservation_count": stats.reservation_count,
                "release_count": stats.release_count,
                "execution_count": stats.execution_count,
            }
            for resource_id, stats in self.resource_statistics.items()
        }

    def diagnostics_snapshot(self) -> dict[str, object]:
        return self.diagnostics.snapshot(self).to_dict()

    def create_snapshot(self) -> OperationalRuntimeSnapshot:
        return OperationalRuntimeSnapshot(
            contexts=tuple(self.contexts.values()),
            resource_statistics=tuple(self.resource_statistics.values()),
            timeline_records=tuple(self._timeline_records),
            next_operation_id=self._next_operation_id,
            starvation_count=self.starvation_count,
        )

    def restore_snapshot(self, snapshot: OperationalRuntimeSnapshot) -> None:
        self.contexts = {context.operation_id: context for context in snapshot.contexts}
        self.resource_statistics = {stats.resource_id: stats for stats in snapshot.resource_statistics}
        self._timeline_records = list(snapshot.timeline_records)
        self._next_operation_id = snapshot.next_operation_id
        self.starvation_count = snapshot.starvation_count

    def _retry(self, context: OperationExecutionContext, event: BaseEvent) -> EventExecutionResult:
        return EventExecutionResult(
            (
                OperationalStartEvent(
                    self.runtime.clock.current_time + self.domain.configuration.operational_retry_delay_hours,
                    parent_event=event.event_id,
                    entity_refs=context.entity_refs,
                    payload={"operation_id": context.operation_id},
                ),
            )
        )

    def _available_resources(self, resource_types: tuple[str, ...]) -> tuple[str, ...]:
        selected: list[str] = []
        for resource_type in resource_types:
            found = None
            for resource in self.runtime.resources.resources():
                if resource.resource_type == resource_type and resource.resource_id not in selected and resource.available_capacity > 0:
                    found = resource.resource_id
                    break
            if found is None:
                return tuple(selected)
            selected.append(found)
        return tuple(selected)

    def _update_context(self, context: OperationExecutionContext, **changes: object) -> OperationExecutionContext:
        updated = replace(context, **changes)
        self.contexts[context.operation_id] = updated
        return updated

    def _record(
        self,
        context: OperationExecutionContext,
        phase: str,
        simulation_time: float,
        *,
        queue_id: str | None = None,
        resource_ids: tuple[str, ...] = (),
        waiting_duration: float = 0.0,
        service_duration: float = 0.0,
        travel_duration: float = 0.0,
        result: str = "ok",
        child_event_count: int = 0,
    ) -> None:
        self._timeline_records.append(
            OperationTimelineRecord(
                simulation_time=simulation_time,
                operation_id=context.operation_id,
                operation_type=context.operation_type,
                phase=phase,
                queue_id=queue_id,
                resource_ids=resource_ids,
                waiting_duration=waiting_duration,
                service_duration=service_duration,
                travel_duration=travel_duration,
                result=result,
                child_event_count=child_event_count,
            )
        )

    def _operation_id(self) -> str:
        operation_id = f"operation-{self._next_operation_id:012d}"
        self._next_operation_id += 1
        return operation_id

    def _service_duration(
        self,
        contract: OperationServiceContract,
        source_event: BaseEvent,
        travel_duration: float,
    ) -> float:
        if contract.operation_type == OperationType.SORTING:
            quantity = float(source_event.payload.get("quantity", 1))
            return quantity / self.domain.configuration.sorter_capacity_items_per_hour
        if contract.operation_type == OperationType.TRUCK_LOADING:
            return max(0.0, self.domain.configuration.truck_cycle_hours - travel_duration)
        return self.service_time.sample(contract.service_time)

    def _contract(self, operation_type: OperationType | str) -> OperationServiceContract:
        key = operation_type.value if isinstance(operation_type, OperationType) else str(operation_type)
        try:
            return self.contracts[key]
        except KeyError as exc:
            raise InvariantViolation(f"operational contract not registered: {key}") from exc

    def _default_contracts(self) -> tuple[OperationServiceContract, ...]:
        config = self.domain.configuration
        return (
            self._contract_for(OperationType.INBOUND, ("operator",), "inbound_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.PALLET_OPENING, ("operator",), "pallet_opening_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.KTY_OPENING, ("box_opener",), "kty_opening_service_time_hours", "conveyor_travel_time_hours"),
            self._contract_for(OperationType.EXTRACTION, ("operator",), "extraction_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.IDENTIFICATION, ("operator",), "identification_service_time_hours", "conveyor_travel_time_hours"),
            self._contract_for(OperationType.SORTING, ("sorter",), "sorting_service_time_hours", "conveyor_travel_time_hours"),
            self._contract_for(OperationType.PACKING, ("operator",), "packing_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.COMPACTION, ("operator",), "compaction_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.CLOSING, ("box_closer",), "closing_service_time_hours", "conveyor_travel_time_hours"),
            self._contract_for(OperationType.PALLETIZATION, ("operator",), "palletization_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.TRUCK_LOADING, ("outbound_gate",), "truck_loading_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.WASTE_REMOVAL, ("waste_removal",), "waste_removal_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.NEW_KTY_FORMING, ("box_former",), "new_kty_forming_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.REUSABLE_KTY_VALIDATION, ("operator",), "reusable_kty_validation_service_time_hours", "manual_transport_time_hours"),
            self._contract_for(OperationType.EXCEPTION_HANDLING, ("exception_station",), "exception_handling_service_time_hours", "manual_transport_time_hours"),
        )

    def _contract_for(
        self,
        operation_type: OperationType,
        resource_types: tuple[str, ...],
        service_field: str,
        travel_field: str,
    ) -> OperationServiceContract:
        config = self.domain.configuration
        service = self.service_time.from_config(config, operation_type.value, service_field)
        travel = self.travel.from_config(config, operation_type.value, travel_field)
        return OperationServiceContract(
            operation_type=operation_type,
            resource_types=resource_types,
            queue_id=f"operation-queue-{operation_type.value}",
            service_time=service,
            travel_time=travel,
            minimum_time=service.minimum + travel.minimum,
            maximum_time=service.maximum + travel.maximum,
            sampling_policy=f"{service.model.value}+{travel.model.value}",
            queue_capacity=config.operation_queue_capacity,
            queue_policy=config.operation_queue_policy,
            retry_policy=config.retry_policy,
            blocking_policy=config.blocking_policy,
            reservation_policy=config.reservation_policy,
            release_policy=config.release_policy,
            failure_policy=config.failure_policy,
            recovery_policy=config.recovery_policy,
            failure_hooks=(
                "resource_failure",
                "operator_absence",
                "robot_failure",
                "conveyor_jam",
                "truck_delay",
                "barcode_degradation",
                "nonsort_burst",
            ),
        )

    def _queue_policy(self, value: str) -> QueuePolicy:
        if value == "priority":
            return QueuePolicy.PRIORITY
        if value == "batch":
            return QueuePolicy.BATCH
        return QueuePolicy.FIFO

    def _queue_utilization(self, queue: SimulationQueue[object]) -> float:
        if queue.capacity is None or queue.capacity == 0:
            return 0.0
        return queue.size / queue.capacity
