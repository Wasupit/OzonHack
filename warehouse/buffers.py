"""Warehouse buffers backed by generic runtime queues."""

from __future__ import annotations

from enum import StrEnum

from runtime.queues import QueuePolicy, SimulationQueue
from warehouse.configuration import WarehouseConfiguration
from warehouse.entities import Buffer
from warehouse.factories import WarehouseEntityFactory
from warehouse.state import WarehouseState


class WarehouseBufferName(StrEnum):
    INBOUND = "inbound"
    OPENING = "opening"
    SORTER_INPUT = "sorter_input"
    SORTER_OUTPUT = "sorter_output"
    EMPTY_KTY = "empty_kty"
    FULL_KTY = "full_kty"
    OUTBOUND = "outbound"
    WASTE = "waste"
    EXCEPTION = "exception"


class WarehouseBufferRuntime:
    """Owns every warehouse buffer while using runtime queues."""

    def __init__(
        self,
        configuration: WarehouseConfiguration,
        state: WarehouseState,
        entity_factory: WarehouseEntityFactory,
    ) -> None:
        self.configuration = configuration
        self.state = state
        self.entity_factory = entity_factory
        self._buffer_by_name: dict[str, str] = {}

    def create_buffer(self, name: WarehouseBufferName, *, capacity: int | None = None) -> Buffer:
        queue_id = f"warehouse-buffer-{name.value}"
        queue: SimulationQueue[object] = SimulationQueue(queue_id, policy=QueuePolicy.FIFO, capacity=capacity)
        self.state.runtime.queues.register(queue)
        if name == WarehouseBufferName.WASTE:
            buffer = self.entity_factory.create_waste_buffer(queue_id, capacity=capacity)
        else:
            buffer = self.entity_factory.create_buffer(name.value, queue_id, capacity=capacity)
        self.state.add_entity(buffer)
        self._buffer_by_name[name.value] = buffer.entity_id
        return buffer

    def create_default_buffers(self) -> tuple[Buffer, ...]:
        return tuple(
            self.create_buffer(name, capacity=self._default_capacity(name))
            for name in WarehouseBufferName
            if name.value not in self._buffer_by_name
        )

    def get_buffer(self, name: WarehouseBufferName) -> Buffer:
        buffer_id = self._buffer_by_name[name.value]
        return self.state.buffers[buffer_id]

    def enqueue(self, name: WarehouseBufferName, item_id: str, item: object, *, current_time: float = 0.0) -> None:
        buffer = self.get_buffer(name)
        queue_id = str(buffer.attributes["queue_id"])
        self.state.runtime.queues.get(queue_id).enqueue(item_id, item, current_time=current_time)

    def dequeue(self, name: WarehouseBufferName, *, current_time: float = 0.0) -> object:
        buffer = self.get_buffer(name)
        queue_id = str(buffer.attributes["queue_id"])
        return self.state.runtime.queues.get(queue_id).dequeue(current_time=current_time).item

    def occupancy(self, name: WarehouseBufferName) -> int:
        buffer = self.get_buffer(name)
        queue_id = str(buffer.attributes["queue_id"])
        return self.state.runtime.queues.get(queue_id).size

    def _default_capacity(self, name: WarehouseBufferName) -> int | None:
        if name == WarehouseBufferName.INBOUND:
            return self.configuration.inbound_buffer_capacity
        if name == WarehouseBufferName.OPENING:
            return self.configuration.opening_buffer_capacity
        if name == WarehouseBufferName.SORTER_INPUT:
            return self.configuration.sorter_input_buffer_capacity
        if name == WarehouseBufferName.SORTER_OUTPUT:
            return self.configuration.sorter_output_buffer_capacity
        if name == WarehouseBufferName.EMPTY_KTY:
            return self.configuration.empty_kty_buffer_capacity
        if name == WarehouseBufferName.FULL_KTY:
            return self.configuration.full_kty_buffer_capacity
        if name == WarehouseBufferName.WASTE:
            return self.configuration.waste_buffer_capacity
        if name == WarehouseBufferName.OUTBOUND:
            return self.configuration.outbound_buffer_capacity
        if name == WarehouseBufferName.EXCEPTION:
            return self.configuration.exception_buffer_capacity
        return self.configuration.default_buffer_capacity
