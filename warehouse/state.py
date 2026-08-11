"""WarehouseState owns all warehouse business state."""

from __future__ import annotations

from dataclasses import replace
from typing import TypeVar

from runtime import SimulationRuntime
from runtime.entities import EntityBatch as RuntimeEntityBatch
from runtime.entities import SimulationEntity
from warehouse.entities import (
    Buffer,
    Conveyor,
    Destination,
    DestinationGroup,
    ExceptionStation,
    Item,
    ItemBatch,
    KTY,
    Operator,
    OutboundGate,
    OutboundPallet,
    Pallet,
    Robot,
    Route,
    Sorter,
    SorterInput,
    SorterOutput,
    Truck,
    WasteBuffer,
)

TEntity = TypeVar("TEntity", bound=SimulationEntity)
TBatch = TypeVar("TBatch", bound=RuntimeEntityBatch)


class WarehouseState:
    """Single owner of warehouse concepts and domain state."""

    def __init__(self, runtime: SimulationRuntime) -> None:
        self.runtime = runtime
        self.items: dict[str, Item] = {}
        self.item_batches: dict[str, ItemBatch] = {}
        self.ktys: dict[str, KTY] = {}
        self.pallets: dict[str, Pallet] = {}
        self.outbound_pallets: dict[str, OutboundPallet] = {}
        self.buffers: dict[str, Buffer] = {}
        self.destinations: dict[str, Destination] = {}
        self.destination_groups: dict[str, DestinationGroup] = {}
        self.routes: dict[str, Route] = {}
        self.truck_waves: dict[str, tuple[str, ...]] = {}
        self.robots: dict[str, Robot] = {}
        self.operators: dict[str, Operator] = {}
        self.sorters: dict[str, Sorter] = {}
        self.conveyors: dict[str, Conveyor] = {}
        self.truck_queue: list[str] = []
        self.trucks: dict[str, Truck] = {}
        self.outbound_gates: dict[str, OutboundGate] = {}
        self.sorter_outputs: dict[str, SorterOutput] = {}
        self.sorter_inputs: dict[str, SorterInput] = {}
        self.exception_stations: dict[str, ExceptionStation] = {}
        self.waste_buffers: dict[str, WasteBuffer] = {}

    def add_entity(self, entity: TEntity) -> TEntity:
        self._store_entity(entity)
        self.runtime.entities.register_entity(entity)
        return entity

    def add_batch(self, batch: TBatch) -> TBatch:
        if isinstance(batch, ItemBatch):
            self.item_batches[batch.batch_id] = batch
        self.runtime.entities.register_batch(batch)
        return batch

    def update_entity_state(self, entity_id: str, state: str) -> SimulationEntity:
        entity = self.get_entity(entity_id)
        updated = replace(entity, state=state)
        self._replace_entity(updated)
        self.runtime.entities.replace_entity(updated)
        return updated

    def update_batch_state(self, batch_id: str, state: str) -> RuntimeEntityBatch:
        batch = self.get_batch(batch_id)
        updated = replace(batch, state=state)
        if isinstance(updated, ItemBatch):
            self.item_batches[batch_id] = updated
        self.runtime.entities.replace_batch(updated)
        return updated

    def update_entity_attributes(self, entity_id: str, **attributes: object) -> SimulationEntity:
        entity = self.get_entity(entity_id)
        updated = replace(entity, attributes={**dict(entity.attributes), **attributes})
        self._replace_entity(updated)
        self.runtime.entities.replace_entity(updated)
        return updated

    def update_batch_attributes(self, batch_id: str, **attributes: object) -> RuntimeEntityBatch:
        batch = self.get_batch(batch_id)
        updated = replace(batch, attributes={**dict(batch.attributes), **attributes})
        if isinstance(updated, ItemBatch):
            self.item_batches[batch_id] = updated
        self.runtime.entities.replace_batch(updated)
        return updated

    def get_entity(self, entity_id: str) -> SimulationEntity:
        for store in self._entity_stores():
            if entity_id in store:
                return store[entity_id]
        raise KeyError(f"warehouse entity not found: {entity_id}")

    def get_batch(self, batch_id: str) -> RuntimeEntityBatch:
        try:
            return self.item_batches[batch_id]
        except KeyError as exc:
            raise KeyError(f"warehouse batch not found: {batch_id}") from exc

    def _replace_entity(self, entity: SimulationEntity) -> None:
        self._store_entity(entity)

    def _store_entity(self, entity: SimulationEntity) -> None:
        if isinstance(entity, WasteBuffer):
            self.waste_buffers[entity.entity_id] = entity
            self.buffers[entity.entity_id] = entity
        elif isinstance(entity, Buffer):
            self.buffers[entity.entity_id] = entity
        elif isinstance(entity, OutboundPallet):
            self.outbound_pallets[entity.entity_id] = entity
            self.pallets[entity.entity_id] = entity
        elif isinstance(entity, Pallet):
            self.pallets[entity.entity_id] = entity
        elif isinstance(entity, Item):
            self.items[entity.entity_id] = entity
        elif isinstance(entity, KTY):
            self.ktys[entity.entity_id] = entity
        elif isinstance(entity, Destination):
            self.destinations[entity.entity_id] = entity
        elif isinstance(entity, DestinationGroup):
            self.destination_groups[entity.entity_id] = entity
        elif isinstance(entity, Route):
            self.routes[entity.entity_id] = entity
        elif isinstance(entity, Truck):
            self.trucks[entity.entity_id] = entity
        elif isinstance(entity, OutboundGate):
            self.outbound_gates[entity.entity_id] = entity
        elif isinstance(entity, SorterOutput):
            self.sorter_outputs[entity.entity_id] = entity
        elif isinstance(entity, SorterInput):
            self.sorter_inputs[entity.entity_id] = entity
        elif isinstance(entity, Sorter):
            self.sorters[entity.entity_id] = entity
        elif isinstance(entity, Operator):
            self.operators[entity.entity_id] = entity
        elif isinstance(entity, Robot):
            self.robots[entity.entity_id] = entity
        elif isinstance(entity, Conveyor):
            self.conveyors[entity.entity_id] = entity
        elif isinstance(entity, ExceptionStation):
            self.exception_stations[entity.entity_id] = entity

    def _entity_stores(self) -> tuple[dict[str, SimulationEntity], ...]:
        return (
            self.items,
            self.ktys,
            self.pallets,
            self.outbound_pallets,
            self.buffers,
            self.destinations,
            self.destination_groups,
            self.routes,
            self.trucks,
            self.outbound_gates,
            self.sorters,
            self.sorter_outputs,
            self.sorter_inputs,
            self.operators,
            self.robots,
            self.conveyors,
            self.exception_stations,
            self.waste_buffers,
        )
