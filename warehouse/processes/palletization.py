"""Outbound palletization process."""

from runtime import BaseEvent
from runtime.dispatcher import EventExecutionResult
from warehouse.events import KTYSealed, PalletCreated
from warehouse.operational import OperationType
from warehouse.process_registry import WarehouseProcess


class PalletizationProcess(WarehouseProcess):
    """Groups sealed KTY by route/truck/destination group."""

    def __init__(self, domain: object) -> None:
        super().__init__(domain)
        self._pending: list[tuple[str, str]] = []

    def register(self, runtime: object) -> None:
        runtime.register_event_handler(KTYSealed.EVENT_TYPE, self.handle_kty_sealed)
        self.domain.operational.register_handler(OperationType.PALLETIZATION, self._complete_kty_sealed)

    def handle_kty_sealed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return self.domain.operational.request(OperationType.PALLETIZATION, event)

    def _complete_kty_sealed(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        kty_id = str(event.payload["kty_id"])
        route_id = str(event.payload.get("route_id") or "unassigned_route")
        self._pending.append((kty_id, route_id))
        if len(self._pending) >= self.domain.configuration.kty_per_pallet:
            return EventExecutionResult((self._create_pallet(parent_event=self._parent(event), partial=False),))
        return EventExecutionResult()

    def finalize_pending(self) -> tuple[BaseEvent, ...]:
        if not self._pending or not self.domain.configuration.allow_partial_outbound_pallet:
            return ()
        return (self._create_pallet(parent_event=None, partial=True),)

    def _create_pallet(self, *, parent_event: str | None, partial: bool) -> PalletCreated:
        entries = self._pending[: self.domain.configuration.kty_per_pallet]
        del self._pending[: self.domain.configuration.kty_per_pallet]
        kty_ids = tuple(kty_id for kty_id, _route_id in entries)
        route_ids = tuple(dict.fromkeys(route_id for _kty_id, route_id in entries))
        route_group_id = route_ids[0] if len(route_ids) == 1 else "mixed-route-wave"
        pallet = self.domain.state.add_entity(
            self.domain.entity_factory.create_outbound_pallet(
                self._now(),
                kty_ids=kty_ids,
                route_id=route_group_id,
                route_ids=route_ids,
                partial=partial,
                fill_count=len(kty_ids),
            )
        )
        self.domain.metrics.processed_pallets(1, self._now())
        return PalletCreated(
            self._now(),
            parent_event=parent_event,
            entity_refs=(pallet.entity_id,),
            payload={
                "pallet_id": pallet.entity_id,
                "route_id": route_group_id,
                "route_ids": route_ids,
                "kty_ids": kty_ids,
                "partial": partial,
            },
        )
