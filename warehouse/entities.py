"""Concrete warehouse domain entities built from generic runtime entities."""

from runtime.entities import EntityBatch as RuntimeEntityBatch
from runtime.entities import SimulationEntity


class WarehouseEntity(SimulationEntity):
    """Base class for concrete warehouse entities."""


class Item(WarehouseEntity):
    pass


class ItemBatch(RuntimeEntityBatch):
    pass


class KTY(WarehouseEntity):
    pass


class ReusableKTY(KTY):
    pass


class DamagedKTY(KTY):
    pass


class NewKTY(KTY):
    pass


class Pallet(WarehouseEntity):
    pass


class OutboundPallet(Pallet):
    pass


class Destination(WarehouseEntity):
    pass


class DestinationGroup(WarehouseEntity):
    pass


class Route(WarehouseEntity):
    pass


class Truck(WarehouseEntity):
    pass


class OutboundGate(WarehouseEntity):
    pass


class Buffer(WarehouseEntity):
    pass


class WasteBuffer(Buffer):
    pass


class Sorter(WarehouseEntity):
    pass


class SorterOutput(WarehouseEntity):
    pass


class SorterInput(WarehouseEntity):
    pass


class Operator(WarehouseEntity):
    pass


class Robot(WarehouseEntity):
    pass


class Conveyor(WarehouseEntity):
    pass


class ExceptionStation(WarehouseEntity):
    pass
