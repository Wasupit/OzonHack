"""Sorting process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.events import ItemAssigned, SorterReserved, SortingCompleted
from warehouse.lifecycle import ItemState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class SortingProcess(WarehouseProcess):
    """Logical sorter resource process, no sorter physics."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(ItemAssigned.EVENT_TYPE, self.handle_item_assigned)
        runtime.register_event_handler(SorterReserved.EVENT_TYPE, self.handle_sorter_reserved)
        self.domain.operational.register_handler(OperationType.SORTING, self._complete_sorting)

    def handle_item_assigned(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.SORTING, event)

    def handle_sorter_reserved(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.SORTING, event)

    def _complete_sorting(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        batch_id = str(event.payload["batch_id"])
        batch = self.domain.state.get_batch(batch_id)
        quantity = int(event.payload.get("quantity", batch.quantity))
        sorted_quantity = int(batch.attributes.get("sorted_quantity", 0)) + quantity
        if sorted_quantity > batch.quantity:
            raise RuntimeError(f"sorted quantity exceeds batch quantity: {batch_id}")
        self.domain.state.update_batch_attributes(batch_id, sorted_quantity=sorted_quantity)
        if sorted_quantity == batch.quantity:
            self.domain.flow.transition_item_batch(batch_id, ItemState.SORTED)
        return EventExecutionResult((SortingCompleted(self._now(), parent_event=self._parent(event), entity_refs=(batch_id,), payload=dict(event.payload)),))
