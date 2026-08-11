"""New KTY forming process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import NewKTYCreated, SortingCompleted
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class NewKTYProcess(WarehouseProcess):
    """Produces new KTY through BoxFormer resource."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(NewKTYCreated.EVENT_TYPE, self.handle_new_kty_created)
        self.domain.operational.register_handler(OperationType.NEW_KTY_FORMING, self._complete_new_kty_created)

    def handle_new_kty_created(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.NEW_KTY_FORMING, event)

    def _complete_new_kty_created(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty = self.domain.state.add_entity(self.domain.entity_factory.create_new_kty(self._now()))
        self.domain.flow.move_to_buffer(WarehouseBufferName.EMPTY_KTY, kty.entity_id, kty, current_time=self._now())
        batch_id = event.payload.get("batch_id")
        if batch_id is None:
            return EventExecutionResult()
        return EventExecutionResult(
            (
                SortingCompleted(
                    self._now(),
                    parent_event=self._parent(event),
                    entity_refs=(str(batch_id),),
                    payload=dict(event.payload),
                ),
            )
        )
