"""Identification process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.events import BarcodeFailed, BarcodeRead, ItemAssigned, NonsortDetected, WasteGenerated
from warehouse.exceptions import ExceptionDecision
from warehouse.lifecycle import ItemState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class IdentificationProcess(WarehouseProcess):
    """Scans batches and routes sortable or exception flows."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(BarcodeRead.EVENT_TYPE, self.handle_barcode_read)
        self.domain.operational.register_handler(OperationType.IDENTIFICATION, self._complete_barcode_read)

    def handle_barcode_read(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.IDENTIFICATION, event)

    def _complete_barcode_read(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        batch_id = str(event.payload["batch_id"])
        recovered = bool(event.payload.get("recovered", False))
        decision = ExceptionDecision.SORTABLE if recovered else self.domain.exceptions.classify_batch(batch_id)
        if decision == ExceptionDecision.BARCODE_FAILURE:
            self._mark_exception(batch_id, decision)
            return EventExecutionResult((BarcodeFailed(self._now(), parent_event=self._parent(event), entity_refs=(batch_id,), payload={"batch_id": batch_id}),))
        if decision == ExceptionDecision.NONSORT:
            self._mark_exception(batch_id, decision)
            return EventExecutionResult((NonsortDetected(self._now(), parent_event=self._parent(event), entity_refs=(batch_id,), payload={"batch_id": batch_id}),))
        if decision == ExceptionDecision.DAMAGED:
            self._mark_exception(batch_id, decision)
            return EventExecutionResult((WasteGenerated(self._now(), parent_event=self._parent(event), entity_refs=(batch_id,), payload={"batch_id": batch_id}),))

        self.domain.flow.transition_item_batch(batch_id, ItemState.SORTABLE)
        batch = self.domain.state.get_batch(batch_id)
        allocations = self.domain.routing.assign_item_destinations(batch_id, batch.quantity)
        self.domain.state.update_batch_attributes(
            batch_id,
            sorted_quantity=0,
            packed_quantity=0,
            sealed_quantity=0,
        )
        self.domain.flow.transition_item_batch(batch_id, ItemState.ASSIGNED)
        events: list[ItemAssigned] = []
        for fragment_index, (destination, route, quantity) in enumerate(allocations):
            self.domain.metrics.destination_load(destination.entity_id, quantity, self._now())
            events.append(
                ItemAssigned(
                    self._now(),
                    parent_event=self._parent(event),
                    entity_refs=(batch_id,),
                    payload={
                        "batch_id": batch_id,
                        "destination_id": destination.entity_id,
                        "route_id": route.entity_id,
                        "quantity": quantity,
                        "fragment_id": f"{batch_id}:{fragment_index:04d}",
                    },
                )
            )
        return EventExecutionResult(tuple(events))

    def _mark_exception(self, batch_id: str, decision: ExceptionDecision) -> None:
        self.domain.state.update_batch_attributes(batch_id, exception_decision=decision.value)
        self.domain.flow.transition_item_batch(batch_id, ItemState.EXCEPTION)
