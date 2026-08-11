"""Pallet opening process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import InboundPalletArrived, KTYOpened, PalletOpened
from warehouse.lifecycle import PalletState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class PalletOpeningProcess(WarehouseProcess):
    """Unwraps inbound pallets and creates KTY entities."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(InboundPalletArrived.EVENT_TYPE, self.handle_inbound_pallet)
        self.domain.operational.register_handler(OperationType.PALLET_OPENING, self._complete_inbound_pallet)

    def handle_inbound_pallet(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.PALLET_OPENING, event)

    def _complete_inbound_pallet(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        pallet_id = str(event.payload["pallet_id"])
        self.domain.flow.transition_pallet(pallet_id, PalletState.RECEIVING)
        self.domain.flow.transition_pallet(pallet_id, PalletState.OPENED)
        child_events: list[BaseEvent] = [PalletOpened(self._now(), parent_event=self._parent(event), entity_refs=(pallet_id,), payload={"pallet_id": pallet_id})]

        for _ in range(self.domain.configuration.kty_per_pallet):
            kty = self.domain.state.add_entity(self.domain.entity_factory.create_kty(self._now(), pallet_id=pallet_id))
            self.domain.flow.move_to_buffer(WarehouseBufferName.OPENING, kty.entity_id, kty, current_time=self._now())
            child_events.append(KTYOpened(self._now(), parent_event=self._parent(event), entity_refs=(kty.entity_id,), payload={"kty_id": kty.entity_id}))

        return EventExecutionResult(tuple(child_events))
