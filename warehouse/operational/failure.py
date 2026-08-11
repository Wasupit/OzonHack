"""Deterministic failure and repair runtime hooks."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any, Mapping

from runtime import BaseEvent, EventExecutionResult
from runtime.queues import QueuePolicy, SimulationQueue
from runtime.resources import ResourceState
from warehouse.operational.context import OperationState, OperationTimelineRecord
from warehouse.operational.events import OperationalEvent


class FailureType(StrEnum):
    SORTER_FAILURE = "sorter_failure"
    ROBOT_FAILURE = "robot_failure"
    CONVEYOR_FAILURE = "conveyor_failure"
    BOX_OPENER_FAILURE = "box_opener_failure"
    BOX_CLOSER_FAILURE = "box_closer_failure"
    WASTE_REMOVAL_FAILURE = "waste_removal_failure"
    OUTBOUND_GATE_FAILURE = "outbound_gate_failure"
    TRUCK_DELAY = "truck_delay"
    OPERATOR_ABSENCE = "operator_absence"
    EXCEPTION_STATION_FAILURE = "exception_station_failure"


class ResourceFailureStarted(OperationalEvent):
    EVENT_TYPE = "ResourceFailureStarted"


class ResourceRepairStarted(OperationalEvent):
    EVENT_TYPE = "ResourceRepairStarted"


class ResourceRepairCompleted(OperationalEvent):
    EVENT_TYPE = "ResourceRepairCompleted"


@dataclass(frozen=True, slots=True)
class FailureRecord:
    failure_id: str
    resource_id: str
    failure_type: FailureType
    failed_time: float
    repair_started_time: float | None = None
    repair_completed_time: float | None = None
    interrupted_operations: tuple[str, ...] = ()


class FailureRuntime:
    """Owns deterministic failure and repair event execution."""

    def __init__(self, operational_runtime: object) -> None:
        self.operational = operational_runtime
        self.runtime = operational_runtime.runtime
        self.records: dict[str, FailureRecord] = {}
        self._next_failure_id = 0
        self._initialized = False

    def initialize(self) -> None:
        if self._initialized:
            return
        if not self.runtime.queues.exists("operation-queue-repair"):
            self.runtime.queues.register(
                SimulationQueue(
                    "operation-queue-repair",
                    policy=QueuePolicy.FIFO,
                    capacity=self.operational.domain.configuration.repair_queue_capacity,
                )
            )
        self.runtime.register_event_handler(ResourceFailureStarted.EVENT_TYPE, self.handle_failure_started)
        self.runtime.register_event_handler(ResourceRepairStarted.EVENT_TYPE, self.handle_repair_started)
        self.runtime.register_event_handler(ResourceRepairCompleted.EVENT_TYPE, self.handle_repair_completed)
        self._initialized = True

    def schedule_failure(
        self,
        resource_id: str,
        failure_type: FailureType,
        *,
        scheduled_time: float | None = None,
        repair_time: float | None = None,
    ) -> str:
        failure_id = f"failure-{self._next_failure_id:012d}"
        self._next_failure_id += 1
        now = self.runtime.clock.current_time if scheduled_time is None else scheduled_time
        self.runtime.schedule_event(
            ResourceFailureStarted(
                now,
                payload={
                    "failure_id": failure_id,
                    "resource_id": resource_id,
                    "failure_type": failure_type.value,
                    "repair_time": repair_time,
                },
            )
        )
        return failure_id

    def handle_failure_started(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        failure_id = str(event.payload["failure_id"])
        resource_id = str(event.payload["resource_id"])
        failure_type = FailureType(str(event.payload["failure_type"]))
        now = self.runtime.clock.current_time
        interrupted: list[str] = []
        for context in tuple(self.operational.contexts.values()):
            for reservation_id in context.resource_reservations:
                reservation = self.runtime.reservations.get(reservation_id)
                if reservation.resource_id == resource_id:
                    self.runtime.reservations.release(reservation_id)
                    self.operational.contexts[context.operation_id] = self.operational._update_context(
                        context,
                        state=OperationState.FAILED,
                        resource_reservations=(),
                    )
                    interrupted.append(context.operation_id)
        resource = self.runtime.resources.get(resource_id)
        if resource.state != ResourceState.FAILED:
            if resource.state not in {ResourceState.IDLE, ResourceState.BLOCKED}:
                self.runtime.resources.transition(resource_id, ResourceState.IDLE)
            self.runtime.resources.transition(resource_id, ResourceState.FAILED)
        record = FailureRecord(failure_id, resource_id, failure_type, now, interrupted_operations=tuple(interrupted))
        self.records[failure_id] = record
        repair_queue = self.runtime.queues.get("operation-queue-repair")
        repair_queue.enqueue(failure_id, failure_id, current_time=now)
        self.runtime.metrics.increment("resource_failures")
        self.operational._timeline_records.append(
            OperationTimelineRecord(
                simulation_time=now,
                operation_id=failure_id,
                operation_type=failure_type.value,
                phase="failure_started",
                resource_ids=(resource_id,),
                result="failed",
                child_event_count=len(interrupted),
            )
        )
        repair_time = event.payload.get("repair_time")
        if repair_time is None:
            repair_time = self.operational.domain.configuration.repair_time_hours
        return EventExecutionResult(
            (
                ResourceRepairStarted(
                    now + self.operational.domain.configuration.failure_retry_delay_hours,
                    parent_event=event.event_id,
                    payload={"failure_id": failure_id, "repair_time": float(repair_time)},
                ),
            )
        )

    def handle_repair_started(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        failure_id = str(event.payload["failure_id"])
        record = self.records[failure_id]
        now = self.runtime.clock.current_time
        repair_queue = self.runtime.queues.get("operation-queue-repair")
        if repair_queue.contains(failure_id):
            repair_queue.remove(failure_id)
        self.runtime.resources.transition(record.resource_id, ResourceState.REPAIR)
        self.records[failure_id] = FailureRecord(
            record.failure_id,
            record.resource_id,
            record.failure_type,
            record.failed_time,
            repair_started_time=now,
            repair_completed_time=record.repair_completed_time,
            interrupted_operations=record.interrupted_operations,
        )
        self.operational._timeline_records.append(
            OperationTimelineRecord(
                simulation_time=now,
                operation_id=failure_id,
                operation_type=record.failure_type.value,
                phase="repair_started",
                resource_ids=(record.resource_id,),
            )
        )
        return EventExecutionResult(
            (
                ResourceRepairCompleted(
                    now + float(event.payload["repair_time"]),
                    parent_event=event.event_id,
                    payload={"failure_id": failure_id},
                ),
            )
        )

    def handle_repair_completed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        failure_id = str(event.payload["failure_id"])
        record = self.records[failure_id]
        now = self.runtime.clock.current_time
        self.runtime.resources.transition(record.resource_id, ResourceState.IDLE)
        self.records[failure_id] = FailureRecord(
            record.failure_id,
            record.resource_id,
            record.failure_type,
            record.failed_time,
            repair_started_time=record.repair_started_time,
            repair_completed_time=now,
            interrupted_operations=record.interrupted_operations,
        )
        self.runtime.metrics.increment("resource_repairs")
        self.operational._timeline_records.append(
            OperationTimelineRecord(
                simulation_time=now,
                operation_id=failure_id,
                operation_type=record.failure_type.value,
                phase="repair_completed",
                resource_ids=(record.resource_id,),
            )
        )
        return EventExecutionResult()
