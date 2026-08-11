"""Reusable KTY process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import ReusableKTYAccepted
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class ReusableKTYProcess(WarehouseProcess):
    """Moves quality-accepted reusable KTY into empty KTY buffer."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(ReusableKTYAccepted.EVENT_TYPE, self.handle_reusable_kty)
        self.domain.operational.register_handler(OperationType.REUSABLE_KTY_VALIDATION, self._complete_reusable_kty)

    def handle_reusable_kty(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.REUSABLE_KTY_VALIDATION, event)

    def _complete_reusable_kty(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty_id = str(event.payload["kty_id"])
        kty = self.domain.state.ktys[kty_id]
        self.domain.flow.move_to_buffer(WarehouseBufferName.EMPTY_KTY, kty_id, kty, current_time=self._now())
        return EventExecutionResult()
