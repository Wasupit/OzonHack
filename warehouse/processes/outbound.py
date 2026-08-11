"""Outbound process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.buffers import WarehouseBufferName
from warehouse.events import PalletCreated, TruckAssigned, TruckDeparted, TruckLoaded
from warehouse.lifecycle import KTYState, PalletState, TruckState
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class OutboundProcess(WarehouseProcess):
    """Assigns pallets to gates/trucks and completes outbound flow."""

    def __init__(self, domain: object) -> None:
        super().__init__(domain)
        self._truck_id: str | None = None
        self._gate_id: str | None = None
        self._pending_pallet_ids: list[str] = []
        self._pending_kty_ids: list[str] = []

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(PalletCreated.EVENT_TYPE, self.handle_pallet_created)
        runtime.register_event_handler(TruckAssigned.EVENT_TYPE, self.handle_truck_assigned)
        runtime.register_event_handler(TruckLoaded.EVENT_TYPE, self.handle_truck_loaded)
        runtime.register_event_handler(TruckDeparted.EVENT_TYPE, self.handle_truck_departed)
        self.domain.operational.register_handler(OperationType.TRUCK_LOADING, self._complete_truck_assigned)

    def handle_pallet_created(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self._complete_pallet_created(event, runtime)

    def _complete_pallet_created(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        pallet_id = str(event.payload["pallet_id"])
        if self._truck_id is None:
            truck = self.domain.routing.assign_truck()
            self._truck_id = truck.entity_id
            self._gate_id = self.domain.routing.assign_gate()
        self.domain.state.update_entity_attributes(pallet_id, truck_id=self._truck_id, gate_id=self._gate_id)
        self.domain.flow.move_to_buffer(WarehouseBufferName.OUTBOUND, pallet_id, self.domain.state.outbound_pallets[pallet_id], current_time=self._now())
        self._pending_pallet_ids.append(pallet_id)
        self._pending_kty_ids.extend(str(kty_id) for kty_id in event.payload.get("kty_ids", ()))
        if len(self._pending_pallet_ids) >= self.domain.configuration.kty_pallets_per_truck:
            return EventExecutionResult((self._create_truck_assigned(parent_event=self._parent(event), partial=False),))
        return EventExecutionResult()

    def finalize_pending(self) -> tuple[BaseEvent, ...]:
        if not self._pending_pallet_ids:
            return ()
        return (self._create_truck_assigned(parent_event=None, partial=True),)

    def _create_truck_assigned(self, *, parent_event: str | None, partial: bool) -> TruckAssigned:
        if self._truck_id is None or self._gate_id is None:
            raise RuntimeError("pending outbound load has no truck or gate")
        truck_id = self._truck_id
        gate_id = self._gate_id
        pallet_ids = tuple(self._pending_pallet_ids)
        kty_ids = tuple(self._pending_kty_ids)
        self.domain.state.update_entity_attributes(
            truck_id,
            assigned_pallet_count=len(pallet_ids),
            pallet_ids=pallet_ids,
            gate_id=gate_id,
            partial=partial,
        )
        self._truck_id = None
        self._gate_id = None
        self._pending_pallet_ids.clear()
        self._pending_kty_ids.clear()
        return TruckAssigned(
            self._now(),
            parent_event=parent_event,
            entity_refs=(truck_id, *pallet_ids),
            payload={
                "truck_id": truck_id,
                "pallet_ids": pallet_ids,
                "gate_id": gate_id,
                "kty_ids": kty_ids,
                "partial": partial,
            },
        )

    def handle_truck_assigned(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        truck_id = str(event.payload["truck_id"])
        self.domain.flow.transition_truck(truck_id, TruckState.ARRIVED)
        self.domain.flow.transition_truck(truck_id, TruckState.LOADING)
        return self.domain.operational.request(OperationType.TRUCK_LOADING, event)

    def _complete_truck_assigned(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return EventExecutionResult((TruckLoaded(self._now(), parent_event=self._parent(event), entity_refs=event.entity_refs, payload=dict(event.payload)),))

    def handle_truck_loaded(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        truck_id = str(event.payload["truck_id"])
        pallet_ids = self._pallet_ids(event)
        kty_ids = tuple(str(kty_id) for kty_id in event.payload.get("kty_ids", ()))
        for pallet_id in pallet_ids:
            queued = self.domain.flow.remove_from_buffer(WarehouseBufferName.OUTBOUND, current_time=self._now())
            if getattr(queued, "entity_id", None) != pallet_id:
                raise RuntimeError(f"outbound FIFO mismatch: expected {pallet_id}")
            self.domain.flow.transition_pallet(pallet_id, PalletState.TRUCK)
        for kty_id in kty_ids:
            self.domain.flow.transition_kty(kty_id, KTYState.LOADED)
        self.domain.flow.transition_truck(truck_id, TruckState.LOADED)
        return EventExecutionResult(
            (
                TruckDeparted(
                    self._now(),
                    parent_event=self._parent(event),
                    entity_refs=(truck_id, *pallet_ids, *kty_ids),
                    payload={"truck_id": truck_id, "pallet_ids": pallet_ids, "kty_ids": kty_ids},
                ),
            )
        )

    def handle_truck_departed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        truck_id = str(event.payload["truck_id"])
        pallet_ids = self._pallet_ids(event)
        kty_ids = tuple(str(kty_id) for kty_id in event.payload.get("kty_ids", ()))
        self.domain.flow.transition_truck(truck_id, TruckState.DEPARTED)
        self.domain.flow.transition_truck(truck_id, TruckState.COMPLETED)
        for pallet_id in pallet_ids:
            self.domain.flow.transition_pallet(pallet_id, PalletState.COMPLETED)
        for kty_id in kty_ids:
            self.domain.flow.transition_kty(kty_id, KTYState.COMPLETED)
        self.domain.metrics.processed_trucks(1, self._now())
        return EventExecutionResult()

    def _pallet_ids(self, event: BaseEvent) -> tuple[str, ...]:
        values = event.payload.get("pallet_ids")
        if values:
            return tuple(str(value) for value in values)
        pallet_id = event.payload.get("pallet_id")
        return (str(pallet_id),) if pallet_id is not None else ()
