"""KTY closing process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.events import KTYCompleted, KTYSealed
from warehouse.lifecycle import ItemState, KTYState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class ClosingProcess(WarehouseProcess):
    """Seals full KTY with BoxCloser resource."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(KTYCompleted.EVENT_TYPE, self.handle_kty_completed)
        self.domain.operational.register_handler(OperationType.CLOSING, self._complete_kty_completed)

    def handle_kty_completed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.CLOSING, event)

    def _complete_kty_completed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty_id = str(event.payload["kty_id"])
        self.domain.flow.transition_kty(kty_id, KTYState.SEALED)
        contributions = tuple(event.payload.get("contributions", ()))
        for batch_id_value, contribution_quantity_value in contributions:
            batch_id = str(batch_id_value)
            contribution_quantity = int(contribution_quantity_value)
            batch = self.domain.state.get_batch(batch_id)
            sealed_quantity = int(batch.attributes.get("sealed_quantity", 0)) + contribution_quantity
            if sealed_quantity > batch.quantity:
                raise RuntimeError(f"sealed quantity exceeds batch quantity: {batch_id}")
            self.domain.state.update_batch_attributes(batch_id, sealed_quantity=sealed_quantity)
            if sealed_quantity == batch.quantity:
                self.domain.flow.transition_item_batch(batch_id, ItemState.COMPLETED)
            self.domain.metrics.processed_items(contribution_quantity, self._now())
        self.domain.metrics.processed_kty(1, self._now())
        return EventExecutionResult((KTYSealed(self._now(), parent_event=self._parent(event), entity_refs=(kty_id,), payload=dict(event.payload)),))
