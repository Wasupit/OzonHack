"""Extraction process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.events import BarcodeRead, ItemsExtracted
from warehouse.lifecycle import ItemState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class ExtractionProcess(WarehouseProcess):
    """Preserves item batch size and schedules identification."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(ItemsExtracted.EVENT_TYPE, self.handle_items_extracted)
        self.domain.operational.register_handler(OperationType.EXTRACTION, self._complete_items_extracted)

    def handle_items_extracted(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.EXTRACTION, event)

    def _complete_items_extracted(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        batch_id = str(event.payload["batch_id"])
        self.domain.flow.transition_item_batch(batch_id, ItemState.SCANNED)
        return EventExecutionResult((BarcodeRead(self._now(), parent_event=self._parent(event), entity_refs=(batch_id,), payload={"batch_id": batch_id}),))
