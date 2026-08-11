"""KTY opening process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import ItemsExtracted, KTYOpened, ReusableKTYAccepted, WasteGenerated
from warehouse.lifecycle import KTYState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class KTYOpeningProcess(WarehouseProcess):
    """Opens KTY, produces item batch and routes tare reuse/damage."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(KTYOpened.EVENT_TYPE, self.handle_kty_opened)
        self.domain.operational.register_handler(OperationType.KTY_OPENING, self._complete_kty_opened)

    def handle_kty_opened(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.KTY_OPENING, event)

    def _complete_kty_opened(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty_id = str(event.payload["kty_id"])
        kty = self.domain.state.ktys[kty_id]
        if self.domain.buffers.occupancy(WarehouseBufferName.OPENING) > 0:
            self.domain.flow.remove_from_buffer(WarehouseBufferName.OPENING, current_time=self._now())
        self.domain.flow.transition_kty(kty_id, KTYState.OPENED)
        batch_size = int(kty.attributes.get("item_count", self.domain.configuration.items_per_kty))
        batch = self.domain.state.add_batch(self.domain.entity_factory.create_item_batch(batch_size, self._now(), source_kty_id=kty_id))
        self.domain.flow.transition_kty(kty_id, KTYState.EMPTY)
        self.domain.flow.transition_kty(kty_id, KTYState.COMPLETED)
        child_events: list[BaseEvent] = [
            ItemsExtracted(self._now(), parent_event=self._parent(event), entity_refs=(batch.batch_id,), payload={"batch_id": batch.batch_id, "quantity": batch.quantity})
        ]

        damage_draw = self.domain.runtime.random.random("entity")
        if damage_draw < self.domain.configuration.kty_damage_ratio:
            damaged = self.domain.state.add_entity(self.domain.entity_factory.create_damaged_kty(self._now(), source_kty_id=kty_id))
            self.domain.metrics.kty_damage(1, self._now())
            child_events.append(WasteGenerated(self._now(), parent_event=self._parent(event), entity_refs=(damaged.entity_id,), payload={"kty_id": damaged.entity_id}))
        else:
            reusable = self.domain.state.add_entity(self.domain.entity_factory.create_reusable_kty(self._now(), source_kty_id=kty_id))
            self.domain.metrics.kty_reuse(1, self._now())
            child_events.append(ReusableKTYAccepted(self._now(), parent_event=self._parent(event), entity_refs=(reusable.entity_id,), payload={"kty_id": reusable.entity_id}))
        return EventExecutionResult(tuple(child_events))
