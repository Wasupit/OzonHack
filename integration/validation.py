"""Automatic execution validation for P4.5 integration runs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from runtime.contracts import InvariantViolation
from runtime import SimulationRuntime
from warehouse.configuration import WarehouseConfiguration
from warehouse.domain import WarehouseDomain
from warehouse.buffers import WarehouseBufferName
from warehouse.events import (
    BarcodeFailed,
    BarcodeRead,
    InboundBatchArrived,
    InboundPalletArrived,
    ItemAssigned,
    ItemsExtracted,
    KTYCompleted,
    KTYFilled,
    KTYFillTimeout,
    KTYOpened,
    KTYSealed,
    NewKTYCreated,
    NonsortDetected,
    PalletCreated,
    PalletOpened,
    ReusableKTYAccepted,
    SorterReserved,
    SortingCompleted,
    TruckAssigned,
    TruckDeparted,
    TruckLoaded,
    WasteGenerated,
    WasteRemoved,
)
from warehouse.lifecycle import ItemState, KTYState, PalletState, TruckState
from warehouse.operational.events import OperationalCompleteEvent, OperationalStartEvent


WAREHOUSE_EVENT_TYPES = (
    InboundBatchArrived.EVENT_TYPE,
    InboundPalletArrived.EVENT_TYPE,
    PalletOpened.EVENT_TYPE,
    KTYOpened.EVENT_TYPE,
    ItemsExtracted.EVENT_TYPE,
    BarcodeRead.EVENT_TYPE,
    BarcodeFailed.EVENT_TYPE,
    NonsortDetected.EVENT_TYPE,
    SorterReserved.EVENT_TYPE,
    SortingCompleted.EVENT_TYPE,
    ItemAssigned.EVENT_TYPE,
    KTYFilled.EVENT_TYPE,
    KTYFillTimeout.EVENT_TYPE,
    KTYCompleted.EVENT_TYPE,
    KTYSealed.EVENT_TYPE,
    PalletCreated.EVENT_TYPE,
    TruckAssigned.EVENT_TYPE,
    TruckLoaded.EVENT_TYPE,
    TruckDeparted.EVENT_TYPE,
    WasteGenerated.EVENT_TYPE,
    WasteRemoved.EVENT_TYPE,
    NewKTYCreated.EVENT_TYPE,
    ReusableKTYAccepted.EVENT_TYPE,
    OperationalStartEvent.EVENT_TYPE,
    OperationalCompleteEvent.EVENT_TYPE,
)


@dataclass(frozen=True, slots=True)
class FlowConservationSnapshot:
    items_created: int
    items_completed: int
    items_active: int
    kty_created: int
    kty_completed: int
    kty_active: int
    pallets_created: int
    pallets_completed: int
    pallets_active: int


class ExecutionValidation:
    """Validates runtime, warehouse and trace invariants after every event."""

    def __init__(self) -> None:
        self.validation_failures = 0
        self._last_clock_time = 0.0
        self._active_operational_runtime = None

    def validate_baseline_configuration(self, configuration: WarehouseConfiguration) -> None:
        baseline = WarehouseConfiguration.baseline()
        official_fields = (
            "items_per_hour",
            "items_per_kty",
            "kty_per_pallet",
            "destination_count",
            "outbound_gate_count",
            "kty_pallets_per_truck",
            "kty_reuse_ratio",
            "kty_damage_ratio",
            "truck_cycle_hours",
            "pallets_per_hour",
            "kty_per_hour",
        )
        for field_name in official_fields:
            if field_name in configuration.scenario_overrides:
                continue
            current = getattr(configuration, field_name)
            expected = getattr(baseline, field_name)
            if isinstance(expected, float):
                if abs(float(current) - expected) > 0.000001:
                    self._fail(f"baseline configuration mismatch: {field_name}={current}, expected {expected}")
            elif current != expected:
                self._fail(f"baseline configuration mismatch: {field_name}={current}, expected {expected}")

    def validate_bootstrap(self, runtime: SimulationRuntime, domain: WarehouseDomain) -> None:
        self.validate_baseline_configuration(domain.configuration)
        if len(domain.state.destinations) != domain.configuration.destination_count:
            self._fail("destination initialization count mismatch")
        if len(domain.state.outbound_gates) != domain.configuration.outbound_gate_count:
            self._fail("outbound gate initialization count mismatch")
        if len(domain.process_registry.processes) == 0:
            self._fail("warehouse processes are not registered")
        for event_type in WAREHOUSE_EVENT_TYPES:
            if not runtime.event_registry.has(event_type):
                self._fail(f"missing warehouse event handler: {event_type}")
        required_queues = {
            "warehouse-buffer-inbound",
            "warehouse-buffer-opening",
            "warehouse-buffer-sorter_input",
            "warehouse-buffer-sorter_output",
            "warehouse-buffer-empty_kty",
            "warehouse-buffer-full_kty",
            "warehouse-buffer-outbound",
            "warehouse-buffer-waste",
            "warehouse-buffer-exception",
        }
        registered = {queue.queue_id for queue in runtime.queues.queues()}
        if not required_queues.issubset(registered):
            self._fail("not all required warehouse queues are registered")

    def validate_after_event(self, runtime: SimulationRuntime, domain: WarehouseDomain, timeline: object) -> None:
        self._active_operational_runtime = domain.operational
        if runtime.clock.current_time < self._last_clock_time:
            self._fail("clock moved backwards during integrated execution")
        self._last_clock_time = runtime.clock.current_time
        self._validate_scheduler(runtime)
        self._validate_reservations(runtime)
        self._validate_runtime_domain_sync(runtime, domain)
        self._validate_batches(domain)
        self._validate_queues(runtime)
        self._validate_metrics(runtime, timeline)
        self._validate_operational(domain, timeline)
        self.flow_conservation(domain)

    def validate_completion(
        self,
        runtime: SimulationRuntime,
        domain: WarehouseDomain,
        timeline: object,
        *,
        expected_inbound_pallets: int,
    ) -> dict[str, Any]:
        if runtime.scheduler.pending_count() != 0:
            self._fail("simulation ended with pending events")
        self._active_operational_runtime = None
        self._validate_reservations(runtime)
        self._validate_runtime_domain_sync(runtime, domain)
        timeline.validate(event_counter=runtime.clock.event_counter)
        completed_batches = [batch for batch in domain.state.item_batches.values() if batch.state == ItemState.COMPLETED.value]
        if len(completed_batches) != len(domain.state.item_batches):
            self._fail("not all item batches reached completed state")
        completed_trucks = [truck for truck in domain.state.trucks.values() if truck.state == TruckState.COMPLETED.value]
        sortable_batches = [
            batch
            for batch in domain.state.item_batches.values()
            if "exception_decision" not in batch.attributes or batch.attributes.get("exception_recovered")
        ]
        if sortable_batches and not completed_trucks:
            self._fail("no truck reached completed state for sortable output")
        completed_outbound_pallets = [
            pallet for pallet in domain.state.outbound_pallets.values() if pallet.state == PalletState.COMPLETED.value
        ]
        if sortable_batches and not completed_outbound_pallets:
            self._fail("no outbound pallet reached completed state for sortable output")
        if domain.buffers.occupancy(WarehouseBufferName.OUTBOUND) != 0:
            self._fail("outbound buffer not empty after truck loading")
        inbound_pallets = [
            pallet
            for pallet in domain.state.pallets.values()
            if pallet.entity_type == "pallet" and pallet.state in {PalletState.OPENED.value, PalletState.COMPLETED.value}
        ]
        if len(inbound_pallets) < expected_inbound_pallets:
            self._fail("not all inbound pallets were opened")
        for resource in runtime.resources.resources():
            if resource.occupied_capacity != 0:
                self._fail(f"resource has occupied capacity after completion: {resource.resource_id}")
        flow = self.flow_conservation(domain)
        destination_flow = self._validate_destination_flow(domain, sortable_batches)
        return {
            "validation_status": "passed",
            "items_created": flow.items_created,
            "items_completed": flow.items_completed,
            "kty_created": flow.kty_created,
            "kty_completed": flow.kty_completed,
            "pallets_created": flow.pallets_created,
            "pallets_completed": flow.pallets_completed,
            "trucks_completed": len(completed_trucks),
            **destination_flow,
        }

    def validate_replay_trace(self, left: tuple[tuple[object, ...], ...], right: tuple[tuple[object, ...], ...]) -> None:
        if left != right:
            self._fail("deterministic replay trace mismatch")

    def capture_state(self, runtime: SimulationRuntime, domain: WarehouseDomain) -> dict[str, object]:
        entities = {
            entity.entity_id: {
                "entity_type": entity.entity_type,
                "state": entity.state,
                "attributes": tuple(sorted(dict(entity.attributes).items())),
            }
            for entity in runtime.entities.entities()
        }
        batches = {
            batch.batch_id: {
                "entity_type": batch.entity_type,
                "state": batch.state,
                "quantity": batch.quantity,
                "attributes": tuple(sorted(dict(batch.attributes).items())),
            }
            for batch in runtime.entities.batches()
        }
        return {
            "time": runtime.clock.current_time,
            "event_counter": runtime.clock.event_counter,
            "pending_events": runtime.scheduler.pending_count(),
            "scheduler_sequence_ids": tuple(event.sequence_id for event in runtime.scheduler.pending_events()),
            "entities": entities,
            "batches": batches,
            "resources": {
                resource.resource_id: (resource.state.value, resource.occupied_capacity)
                for resource in runtime.resources.resources()
            },
            "queues": {queue.queue_id: queue.size for queue in runtime.queues.queues()},
            "metrics": dict(runtime.metrics.counters),
            "warehouse_counts": {
                "items": len(domain.state.items),
                "item_batches": len(domain.state.item_batches),
                "ktys": len(domain.state.ktys),
                "pallets": len(domain.state.pallets),
                "trucks": len(domain.state.trucks),
            },
        }

    def flow_conservation(self, domain: WarehouseDomain) -> FlowConservationSnapshot:
        items_created = sum(batch.quantity for batch in domain.state.item_batches.values())
        items_completed = sum(
            batch.quantity for batch in domain.state.item_batches.values() if batch.state == ItemState.COMPLETED.value
        )
        items_active = sum(
            batch.quantity for batch in domain.state.item_batches.values() if batch.state != ItemState.COMPLETED.value
        )
        if items_created != items_completed + items_active:
            self._fail("item flow conservation violated")
        kty_created = len(domain.state.ktys)
        kty_completed = sum(1 for kty in domain.state.ktys.values() if kty.state == KTYState.COMPLETED.value)
        kty_active = kty_created - kty_completed
        if kty_active < 0:
            self._fail("negative KTY active count")
        pallets_created = len(domain.state.pallets)
        pallets_completed = sum(1 for pallet in domain.state.pallets.values() if pallet.state == PalletState.COMPLETED.value)
        pallets_active = pallets_created - pallets_completed
        if pallets_active < 0:
            self._fail("negative pallet active count")
        return FlowConservationSnapshot(
            items_created,
            items_completed,
            items_active,
            kty_created,
            kty_completed,
            kty_active,
            pallets_created,
            pallets_completed,
            pallets_active,
        )

    def _validate_scheduler(self, runtime: SimulationRuntime) -> None:
        pending = runtime.scheduler.pending_events()
        sequence_ids = [event.sequence_id for event in pending]
        if len(sequence_ids) != len(set(sequence_ids)):
            self._fail("duplicate pending scheduler sequence ids")
        if list(pending) != sorted(pending, key=lambda event: (event.scheduled_time, event.priority, event.sequence_id)):
            self._fail("scheduler pending order is not deterministic")

    def _validate_reservations(self, runtime: SimulationRuntime) -> None:
        active = runtime.reservations.active_reservations()
        if active and not (
            self._active_operational_runtime is not None
            and self._active_operational_runtime.has_active_operations()
        ):
            self._fail(f"active reservation leak detected: {active[0].reservation_id}")

    def _validate_runtime_domain_sync(self, runtime: SimulationRuntime, domain: WarehouseDomain) -> None:
        for store in domain.state._entity_stores():
            for entity_id, entity in store.items():
                if runtime.entities.get_entity(entity_id) != entity:
                    self._fail(f"runtime/domain entity sync mismatch: {entity_id}")
        for batch_id, batch in domain.state.item_batches.items():
            if runtime.entities.get_batch(batch_id) != batch:
                self._fail(f"runtime/domain batch sync mismatch: {batch_id}")

    def _validate_batches(self, domain: WarehouseDomain) -> None:
        ids = list(domain.state.item_batches)
        if len(ids) != len(set(ids)):
            self._fail("duplicate item batch ids")
        for batch in domain.state.item_batches.values():
            if batch.quantity <= 0:
                self._fail("non-positive batch quantity")

    def _validate_queues(self, runtime: SimulationRuntime) -> None:
        for queue in runtime.queues.queues():
            if queue.capacity is not None and queue.size > queue.capacity:
                self._fail(f"queue capacity exceeded: {queue.queue_id}")

    def _validate_metrics(self, runtime: SimulationRuntime, timeline: object) -> None:
        if runtime.metrics.counters.get("events_executed", 0) < len(timeline.entries):
            self._fail("runtime metrics lag timeline execution")

    def _validate_operational(self, domain: WarehouseDomain, timeline: object) -> None:
        for context in domain.operational.contexts.values():
            if context.service_time < 0 or context.travel_time < 0:
                self._fail(f"negative operational duration: {context.operation_id}")
            if context.state.value == "completed" and context.completion_time is None:
                self._fail(f"completed operation without completion time: {context.operation_id}")
        if (
            len(timeline.operational_entries) == 0
            and any(context.state.value != "created" for context in domain.operational.contexts.values())
        ):
            self._fail("operational context exists without timeline records")

    def _validate_destination_flow(
        self,
        domain: WarehouseDomain,
        sortable_batches: list[object],
    ) -> dict[str, object]:
        assigned_items = 0
        for batch in sortable_batches:
            allocations = tuple(batch.attributes.get("destination_allocations", ()))
            allocation_quantity = sum(int(quantity) for _destination_id, _route_id, quantity in allocations)
            if allocation_quantity != batch.quantity:
                self._fail(f"destination allocation conservation failed: {batch.batch_id}")
            if int(batch.attributes.get("packed_quantity", -1)) != batch.quantity:
                self._fail(f"packed quantity conservation failed: {batch.batch_id}")
            if int(batch.attributes.get("sealed_quantity", -1)) != batch.quantity:
                self._fail(f"sealed quantity conservation failed: {batch.batch_id}")
            assigned_items += allocation_quantity

        output_kty = tuple(
            kty for kty in domain.state.ktys.values() if "closure_reason" in kty.attributes
        )
        output_items = 0
        valid_reasons = {"full", "timeout_partial", "end_of_run_partial"}
        for kty in output_kty:
            fill_count = int(kty.attributes.get("fill_count", 0))
            contributions = tuple(kty.attributes.get("contributions", ()))
            if sum(int(quantity) for _batch_id, quantity in contributions) != fill_count:
                self._fail(f"output KTY contribution conservation failed: {kty.entity_id}")
            if kty.attributes.get("closure_reason") not in valid_reasons:
                self._fail(f"output KTY closure reason missing or invalid: {kty.entity_id}")
            route = domain.state.routes[str(kty.attributes["route_id"])]
            if route.attributes.get("destination_id") != kty.attributes.get("destination_id"):
                self._fail(f"output KTY destination purity failed: {kty.entity_id}")
            output_items += fill_count
        if assigned_items != output_items:
            self._fail("assigned item quantity does not equal output KTY quantity")
        return {
            "destination_items_assigned": assigned_items,
            "destination_output_items": output_items,
            "destination_output_kty": len(output_kty),
            "destination_flow_status": "passed",
        }

    def _fail(self, message: str) -> None:
        self.validation_failures += 1
        raise InvariantViolation(message)
