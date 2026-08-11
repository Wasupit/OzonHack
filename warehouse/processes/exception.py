"""Manual and boundary exception process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.exceptions import ExceptionDecision
from warehouse.events import BarcodeFailed, BarcodeRead, NonsortDetected
from warehouse.lifecycle import ItemState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class ExceptionProcess(WarehouseProcess):
    """Owns barcode failure and nonsort boundary state."""

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(BarcodeFailed.EVENT_TYPE, self.handle_barcode_failed)
        runtime.register_event_handler(NonsortDetected.EVENT_TYPE, self.handle_nonsort_detected)
        self.domain.operational.register_handler(OperationType.EXCEPTION_HANDLING, self._complete_exception)

    def handle_barcode_failed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.EXCEPTION_HANDLING, event)

    def _complete_exception(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        decision = ExceptionDecision.NONSORT if event.event_type == NonsortDetected.EVENT_TYPE else ExceptionDecision.BARCODE_FAILURE
        batch_id = str(event.payload["batch_id"])
        if (batch_id, decision) not in self.domain.exceptions.exceptions:
            self.domain.exceptions.exceptions.append((batch_id, decision))
        if (
            decision == ExceptionDecision.BARCODE_FAILURE
            and self.domain.runtime.random.random("event") < self.domain.configuration.exception_return_probability
        ):
            self.domain.state.update_batch_attributes(batch_id, exception_recovered=True)
            self.domain.flow.transition_item_batch(batch_id, ItemState.SCANNED)
            return EventExecutionResult(
                (
                    BarcodeRead(
                        self._now(),
                        parent_event=self._parent(event),
                        entity_refs=(batch_id,),
                        payload={"batch_id": batch_id, "recovered": True, "read_attempt": 2},
                    ),
                )
            )
        self.domain.flow.transition_item_batch(batch_id, ItemState.COMPLETED)
        return EventExecutionResult()

    def handle_nonsort_detected(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.EXCEPTION_HANDLING, event)
