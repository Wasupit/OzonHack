"""Destination-aware output KTY packing process."""

from runtime import BaseEvent
from runtime.contracts import InvariantViolation
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import KTYCompleted, KTYFilled, KTYFillTimeout, NewKTYCreated, SortingCompleted
from warehouse.lifecycle import ItemState, KTYState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class PackingProcess(WarehouseProcess):
    """Accumulates sorted item fragments into one output KTY per destination."""

    def __init__(self, domain: object) -> None:
        super().__init__(domain)
        self._open_by_route: dict[str, str] = {}

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(SortingCompleted.EVENT_TYPE, self.handle_sorting_completed)
        runtime.register_event_handler(KTYFilled.EVENT_TYPE, self.handle_kty_filled)
        runtime.register_event_handler(KTYFillTimeout.EVENT_TYPE, self.handle_kty_fill_timeout)
        self.domain.operational.register_handler(OperationType.PACKING, self._complete_sorting_completed)
        self.domain.operational.register_handler(OperationType.COMPACTION, self._complete_kty_filled)

    def handle_sorting_completed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.PACKING, event)

    def _complete_sorting_completed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        batch_id = str(event.payload["batch_id"])
        route_id = str(event.payload["route_id"])
        destination_id = str(event.payload["destination_id"])
        remaining = int(event.payload.get("quantity", 0))
        if remaining <= 0:
            raise RuntimeError("packing fragment quantity must be positive")

        child_events: list[BaseEvent] = []
        kty_id = self._open_by_route.get(route_id)
        if kty_id is None:
            try:
                kty = self.domain.flow.remove_from_buffer(WarehouseBufferName.EMPTY_KTY, current_time=self._now())
            except InvariantViolation:
                return EventExecutionResult(
                    (
                        NewKTYCreated(
                            self._now(),
                            parent_event=self._parent(event),
                            entity_refs=(batch_id,),
                            payload=dict(event.payload),
                        ),
                    )
                )
            kty_id = str(kty.entity_id)
            self._open_by_route[route_id] = kty_id
            self.domain.flow.transition_kty(kty_id, KTYState.FILLING)
            self.domain.state.update_entity_attributes(
                kty_id,
                fill_count=0,
                route_id=route_id,
                destination_id=destination_id,
                opened_at=self._now(),
                contributions=(),
                closure_policy=self.domain.configuration.output_kty_closure_policy,
                closure_requested=False,
            )
            if self.domain.configuration.allow_timeout_output_kty:
                child_events.append(
                    KTYFillTimeout(
                        self._now() + self.domain.configuration.output_kty_fill_timeout_hours,
                        parent_event=self._parent(event),
                        entity_refs=(kty_id,),
                        payload={"kty_id": kty_id, "route_id": route_id, "destination_id": destination_id},
                    )
                )

        kty = self.domain.state.ktys[kty_id]
        fill_count = int(kty.attributes.get("fill_count", 0))
        available = self.domain.configuration.fill_threshold_items - fill_count
        deposited = min(remaining, available)
        updated_fill = fill_count + deposited
        contributions = self._add_contribution(kty.attributes.get("contributions", ()), batch_id, deposited)
        self.domain.state.update_entity_attributes(
            kty_id,
            fill_count=updated_fill,
            contributions=contributions,
        )
        self._record_batch_packed(batch_id, deposited)

        if updated_fill >= self.domain.configuration.fill_threshold_items:
            child_events.extend(self._request_close(kty_id, "full", self._parent(event)))

        remaining -= deposited
        if remaining > 0:
            retry_payload = dict(event.payload)
            retry_payload["quantity"] = remaining
            child_events.append(
                SortingCompleted(
                    self._now(),
                    parent_event=self._parent(event),
                    entity_refs=(batch_id,),
                    payload=retry_payload,
                )
            )
        return EventExecutionResult(tuple(child_events))

    def handle_kty_fill_timeout(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty_id = str(event.payload["kty_id"])
        kty = self.domain.state.ktys[kty_id]
        if kty.state != KTYState.FILLING.value or bool(kty.attributes.get("closure_requested")):
            return EventExecutionResult()
        if not self.domain.configuration.allow_partial_output_kty:
            return EventExecutionResult()
        return EventExecutionResult(self._request_close(kty_id, "timeout_partial", self._parent(event)))

    def finalize_pending(self) -> tuple[BaseEvent, ...]:
        events: list[BaseEvent] = []
        for kty_id in tuple(self._open_by_route.values()):
            kty = self.domain.state.ktys[kty_id]
            if kty.state != KTYState.FILLING.value or bool(kty.attributes.get("closure_requested")):
                continue
            if self.domain.configuration.allow_partial_output_kty:
                events.extend(self._request_close(kty_id, "end_of_run_partial", None))
        return tuple(events)

    def handle_kty_filled(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.COMPACTION, event)

    def _complete_kty_filled(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty_id = str(event.payload["kty_id"])
        fill_count = int(event.payload["fill_count"])
        target = (
            KTYState.FULL
            if fill_count >= self.domain.configuration.fill_threshold_items
            else KTYState.PARTIAL
        )
        self.domain.flow.transition_kty(kty_id, target)
        return EventExecutionResult(
            (
                KTYCompleted(
                    self._now(),
                    parent_event=self._parent(event),
                    entity_refs=(kty_id,),
                    payload=dict(event.payload),
                ),
            )
        )

    def _request_close(
        self,
        kty_id: str,
        closure_reason: str,
        parent_event: str | None,
    ) -> tuple[BaseEvent, ...]:
        kty = self.domain.state.ktys[kty_id]
        if bool(kty.attributes.get("closure_requested")):
            return ()
        fill_count = int(kty.attributes.get("fill_count", 0))
        if fill_count <= 0:
            return ()
        route_id = str(kty.attributes["route_id"])
        destination_id = str(kty.attributes["destination_id"])
        contributions = tuple(kty.attributes.get("contributions", ()))
        self.domain.state.update_entity_attributes(
            kty_id,
            closure_requested=True,
            closure_reason=closure_reason,
            partial=fill_count < self.domain.configuration.fill_threshold_items,
            closed_at=self._now(),
        )
        if self._open_by_route.get(route_id) == kty_id:
            del self._open_by_route[route_id]
        return (
            KTYFilled(
                self._now(),
                parent_event=parent_event,
                entity_refs=(kty_id, *(batch_id for batch_id, _quantity in contributions)),
                payload={
                    "kty_id": kty_id,
                    "fill_count": fill_count,
                    "route_id": route_id,
                    "destination_id": destination_id,
                    "contributions": contributions,
                    "closure_reason": closure_reason,
                    "partial": fill_count < self.domain.configuration.fill_threshold_items,
                    "closure_policy": self.domain.configuration.output_kty_closure_policy,
                },
            ),
        )

    def _record_batch_packed(self, batch_id: str, quantity: int) -> None:
        batch = self.domain.state.get_batch(batch_id)
        packed_quantity = int(batch.attributes.get("packed_quantity", 0)) + quantity
        if packed_quantity > batch.quantity:
            raise RuntimeError(f"packed quantity exceeds batch quantity: {batch_id}")
        self.domain.state.update_batch_attributes(batch_id, packed_quantity=packed_quantity)
        if packed_quantity == batch.quantity:
            if self.domain.state.get_batch(batch_id).state != ItemState.SORTED.value:
                raise RuntimeError(f"batch packed before sorting completed: {batch_id}")
            self.domain.flow.transition_item_batch(batch_id, ItemState.PACKED)

    def _add_contribution(
        self,
        contributions: object,
        batch_id: str,
        quantity: int,
    ) -> tuple[tuple[str, int], ...]:
        values = [(str(current_batch_id), int(current_quantity)) for current_batch_id, current_quantity in contributions]
        for index, (current_batch_id, current_quantity) in enumerate(values):
            if current_batch_id == batch_id:
                values[index] = (current_batch_id, current_quantity + quantity)
                break
        else:
            values.append((batch_id, quantity))
        return tuple(values)
