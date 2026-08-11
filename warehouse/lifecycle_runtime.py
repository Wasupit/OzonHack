"""Warehouse lifecycle transitions."""

from __future__ import annotations

from enum import StrEnum

from runtime.contracts import InvariantViolation
from warehouse.lifecycle import ItemState, KTYState, PalletState, TruckState
from warehouse.state import WarehouseState


class WarehouseLifecycleRuntime:
    """Owns domain lifecycle transition rules."""

    _ITEM: dict[ItemState, set[ItemState]] = {
        ItemState.CREATED: {ItemState.SCANNED},
        ItemState.SCANNED: {ItemState.SORTABLE, ItemState.EXCEPTION},
        ItemState.SORTABLE: {ItemState.ASSIGNED},
        ItemState.ASSIGNED: {ItemState.SORTED},
        ItemState.SORTED: {ItemState.PACKED},
        ItemState.PACKED: {ItemState.COMPLETED},
        ItemState.EXCEPTION: {ItemState.SCANNED, ItemState.COMPLETED},
        ItemState.COMPLETED: set(),
    }
    _KTY: dict[KTYState, set[KTYState]] = {
        KTYState.CREATED: {KTYState.OPENED},
        KTYState.OPENED: {KTYState.EMPTY},
        KTYState.EMPTY: {KTYState.FILLING, KTYState.COMPLETED},
        KTYState.FILLING: {KTYState.FULL, KTYState.PARTIAL},
        KTYState.FULL: {KTYState.SEALED},
        KTYState.PARTIAL: {KTYState.SEALED},
        KTYState.SEALED: {KTYState.LOADED},
        KTYState.LOADED: {KTYState.COMPLETED},
        KTYState.COMPLETED: set(),
    }
    _PALLET: dict[PalletState, set[PalletState]] = {
        PalletState.CREATED: {PalletState.RECEIVING},
        PalletState.RECEIVING: {PalletState.OPENED},
        PalletState.OPENED: {PalletState.EMPTY},
        PalletState.EMPTY: {PalletState.LOADED},
        PalletState.LOADED: {PalletState.TRUCK},
        PalletState.TRUCK: {PalletState.COMPLETED},
        PalletState.COMPLETED: set(),
    }
    _TRUCK: dict[TruckState, set[TruckState]] = {
        TruckState.SCHEDULED: {TruckState.ARRIVED},
        TruckState.ARRIVED: {TruckState.LOADING},
        TruckState.LOADING: {TruckState.LOADED},
        TruckState.LOADED: {TruckState.DEPARTED},
        TruckState.DEPARTED: {TruckState.COMPLETED},
        TruckState.COMPLETED: set(),
    }

    def __init__(self, state: WarehouseState) -> None:
        self.state = state

    def transition_item_batch(self, batch_id: str, target: ItemState) -> None:
        current = ItemState(self.state.get_batch(batch_id).state)
        self._validate(current, target, self._ITEM)
        self.state.update_batch_state(batch_id, target.value)

    def transition_kty(self, kty_id: str, target: KTYState) -> None:
        current = KTYState(self.state.ktys[kty_id].state)
        self._validate(current, target, self._KTY)
        self.state.update_entity_state(kty_id, target.value)

    def transition_pallet(self, pallet_id: str, target: PalletState) -> None:
        current = PalletState(self.state.pallets[pallet_id].state)
        self._validate(current, target, self._PALLET)
        self.state.update_entity_state(pallet_id, target.value)

    def transition_truck(self, truck_id: str, target: TruckState) -> None:
        current = TruckState(self.state.trucks[truck_id].state)
        self._validate(current, target, self._TRUCK)
        self.state.update_entity_state(truck_id, target.value)

    def _validate(self, current: StrEnum, target: StrEnum, graph: dict[StrEnum, set[StrEnum]]) -> None:
        if target not in graph[current]:
            raise InvariantViolation(f"invalid warehouse lifecycle transition: {current} -> {target}")
