"""Inbound boundary process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.events import BarcodeRead, InboundBatchArrived, InboundPalletArrived, KTYOpened
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class InboundProcess(WarehouseProcess):
    """Accepts batches, KTY or pallets at the modeled boundary."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(InboundBatchArrived.EVENT_TYPE, self.handle_batch_arrival)
        self.domain.operational.register_handler(OperationType.INBOUND, self._complete_batch_arrival)

    def handle_batch_arrival(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.INBOUND, event)

    def _complete_batch_arrival(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        quantity = int(event.payload.get("quantity", self.domain.configuration.items_per_kty))
        pallet_count = int(event.payload.get("pallet_count", 0))
        kty_count = int(event.payload.get("kty_count", 0))
        child_events: list[BaseEvent] = []

        if pallet_count:
            interval = (
                self.domain.configuration.kty_per_pallet
                * self.domain.configuration.items_per_kty
                / self.domain.configuration.items_per_hour
            )
            for index in range(pallet_count):
                pallet = self.domain.state.add_entity(self.domain.entity_factory.create_pallet(self._now()))
                child_events.append(InboundPalletArrived(self._now() + index * interval, parent_event=self._parent(event), entity_refs=(pallet.entity_id,), payload={"pallet_id": pallet.entity_id}))
        elif kty_count:
            interval = self.domain.configuration.items_per_kty / self.domain.configuration.items_per_hour
            for index in range(kty_count):
                kty = self.domain.state.add_entity(self.domain.entity_factory.create_kty(self._now()))
                child_events.append(KTYOpened(self._now() + index * interval, parent_event=self._parent(event), entity_refs=(kty.entity_id,), payload={"kty_id": kty.entity_id}))
        else:
            batch = self.domain.state.add_batch(self.domain.entity_factory.create_item_batch(quantity, self._now()))
            child_events.append(BarcodeRead(self._now(), parent_event=self._parent(event), entity_refs=(batch.batch_id,), payload={"batch_id": batch.batch_id}))

        return EventExecutionResult(tuple(child_events))
