"""Warehouse domain validation rules."""

from __future__ import annotations

from runtime.contracts import InvariantViolation
from warehouse.configuration import WarehouseConfiguration
from warehouse.entities import Destination, KTY, Route, Truck
from warehouse.state import WarehouseState


class WarehouseValidation:
    """Domain validation only, separate from runtime invariants."""

    def __init__(self, configuration: WarehouseConfiguration, state: WarehouseState) -> None:
        self.configuration = configuration
        self.state = state

    def validate_kty_weight(self, weight_kg: float) -> None:
        if weight_kg > self.configuration.kty_max_weight_kg:
            raise InvariantViolation("KTY weight exceeds configured maximum")

    def validate_item_size(self, side_mm: float) -> None:
        if side_mm > self.configuration.item_sortable_side_mm:
            raise InvariantViolation("item exceeds sortable side limit")

    def validate_destination_exists(self, destination_id: str) -> Destination:
        entity = self.state.get_entity(destination_id)
        if not isinstance(entity, Destination):
            raise InvariantViolation(f"destination does not exist: {destination_id}")
        return entity

    def validate_route_exists(self, route_id: str) -> Route:
        entity = self.state.get_entity(route_id)
        if not isinstance(entity, Route):
            raise InvariantViolation(f"route does not exist: {route_id}")
        return entity

    def validate_truck_exists(self, truck_id: str) -> Truck:
        entity = self.state.get_entity(truck_id)
        if not isinstance(entity, Truck):
            raise InvariantViolation(f"truck does not exist: {truck_id}")
        return entity

    def validate_kty_exists(self, kty_id: str) -> KTY:
        entity = self.state.get_entity(kty_id)
        if not isinstance(entity, KTY):
            raise InvariantViolation(f"KTY does not exist: {kty_id}")
        return entity
