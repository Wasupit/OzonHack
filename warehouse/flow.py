"""Warehouse flow runtime owns object movement and flow transitions."""

from __future__ import annotations

from warehouse.buffers import WarehouseBufferName, WarehouseBufferRuntime
from warehouse.lifecycle import ItemState, KTYState, PalletState, TruckState
from warehouse.lifecycle_runtime import WarehouseLifecycleRuntime


class WarehouseFlowRuntime:
    """Moves domain objects only through domain-owned services."""

    def __init__(self, buffers: WarehouseBufferRuntime, lifecycle: WarehouseLifecycleRuntime) -> None:
        self.buffers = buffers
        self.lifecycle = lifecycle

    def move_to_buffer(
        self,
        buffer_name: WarehouseBufferName,
        item_id: str,
        item: object,
        *,
        current_time: float = 0.0,
    ) -> None:
        self.buffers.enqueue(buffer_name, item_id, item, current_time=current_time)

    def remove_from_buffer(self, buffer_name: WarehouseBufferName, *, current_time: float = 0.0) -> object:
        return self.buffers.dequeue(buffer_name, current_time=current_time)

    def transition_item_batch(self, batch_id: str, target: ItemState) -> None:
        self.lifecycle.transition_item_batch(batch_id, target)

    def transition_kty(self, kty_id: str, target: KTYState) -> None:
        self.lifecycle.transition_kty(kty_id, target)

    def transition_pallet(self, pallet_id: str, target: PalletState) -> None:
        self.lifecycle.transition_pallet(pallet_id, target)

    def transition_truck(self, truck_id: str, target: TruckState) -> None:
        self.lifecycle.transition_truck(truck_id, target)
