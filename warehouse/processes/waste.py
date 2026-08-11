"""Waste process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import WasteGenerated, WasteRemoved
from warehouse.lifecycle import ItemState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class WasteProcess(WarehouseProcess):
    """Handles damaged KTY and waste removal accumulation."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(WasteGenerated.EVENT_TYPE, self.handle_waste_generated)
        runtime.register_event_handler(WasteRemoved.EVENT_TYPE, self.handle_waste_removed)
        self.domain.operational.register_handler(OperationType.WASTE_REMOVAL, self._complete_waste_generated)

    def handle_waste_generated(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.WASTE_REMOVAL, event)

    def _complete_waste_generated(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        waste_id = str(event.payload.get("kty_id") or event.payload.get("batch_id"))
        self.domain.flow.move_to_buffer(WarehouseBufferName.WASTE, waste_id, waste_id, current_time=self._now())
        self.domain.metrics.buffer_occupancy(WarehouseBufferName.WASTE.value, self.domain.buffers.occupancy(WarehouseBufferName.WASTE), self._now())
        payload = {"waste_id": waste_id}
        if "batch_id" in event.payload:
            payload["batch_id"] = str(event.payload["batch_id"])
        return EventExecutionResult((WasteRemoved(self._now(), parent_event=self._parent(event), entity_refs=(waste_id,), payload=payload),))

    def handle_waste_removed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        if self.domain.buffers.occupancy(WarehouseBufferName.WASTE) > 0:
            self.domain.flow.remove_from_buffer(WarehouseBufferName.WASTE, current_time=self._now())
        batch_id = event.payload.get("batch_id")
        if batch_id is not None:
            self.domain.flow.transition_item_batch(str(batch_id), ItemState.COMPLETED)
        return EventExecutionResult()
