"""Warehouse resource wrappers around generic runtime resources."""

from __future__ import annotations

from dataclasses import dataclass

from runtime import Resource


@dataclass(frozen=True, slots=True)
class WarehouseResourceWrapper:
    """Domain wrapper that delegates lifecycle to runtime Resource."""

    resource: Resource

    @property
    def resource_id(self) -> str:
        return self.resource.resource_id

    @property
    def resource_type(self) -> str:
        return self.resource.resource_type


class SorterResource(WarehouseResourceWrapper):
    pass


class OperatorResource(WarehouseResourceWrapper):
    pass


class RobotResource(WarehouseResourceWrapper):
    pass


class ConveyorResource(WarehouseResourceWrapper):
    pass


class GateResource(WarehouseResourceWrapper):
    pass


class ExceptionStationResource(WarehouseResourceWrapper):
    pass


class BoxFormerResource(WarehouseResourceWrapper):
    pass


class BoxCloserResource(WarehouseResourceWrapper):
    pass


class BoxOpenerResource(WarehouseResourceWrapper):
    pass


class WasteRemovalResource(WarehouseResourceWrapper):
    pass
