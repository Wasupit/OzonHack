"""Warehouse routing runtime."""

from __future__ import annotations

from warehouse.configuration import WarehouseConfiguration
from warehouse.entities import Destination, Route, Truck
from warehouse.factories import WarehouseEntityFactory
from warehouse.state import WarehouseState


class WarehouseRoutingRuntime:
    """Owns destination, route, wave, truck and gate assignments."""

    def __init__(
        self,
        configuration: WarehouseConfiguration,
        state: WarehouseState,
        entity_factory: WarehouseEntityFactory,
    ) -> None:
        self.configuration = configuration
        self.state = state
        self.entity_factory = entity_factory
        self._destination_cursor = 0
        self._hot_cursor = 0
        self._cold_cursor = 0
        self._truck_cursor = 0
        self._gate_cursor = 0

    def initialize_destinations(self) -> tuple[Destination, ...]:
        if self.state.destinations:
            return tuple(self.state.destinations.values())
        hot_group = self.state.add_entity(self.entity_factory.create_destination_group("hot"))
        cold_group = self.state.add_entity(self.entity_factory.create_destination_group("cold"))
        hot_count = int(self.configuration.destination_count * 0.20)
        destinations: list[Destination] = []
        for index in range(self.configuration.destination_count):
            group_id = hot_group.entity_id if index < hot_count else cold_group.entity_id
            destinations.append(self.state.add_entity(self.entity_factory.create_destination(index, group_id=group_id)))
        return tuple(destinations)

    def initialize_routes(self) -> tuple[Route, ...]:
        if self.state.routes:
            return tuple(self.state.routes.values())
        self.initialize_destinations()
        routes: list[Route] = []
        for destination in self.state.destinations.values():
            routes.append(
                self.state.add_entity(
                    self.entity_factory.create_route(
                        f"route-{destination.attributes['index']}",
                        destination_id=destination.entity_id,
                    )
                )
            )
        return tuple(routes)

    def assign_destination(self, batch_id: str) -> Destination:
        destination = self._next_destination()
        self.state.update_batch_attributes(batch_id, destination_id=destination.entity_id)
        return destination

    def assign_item_destinations(
        self,
        batch_id: str,
        quantity: int,
    ) -> tuple[tuple[Destination, Route, int], ...]:
        """Assign item quantities deterministically and aggregate them by destination."""

        if quantity <= 0:
            raise ValueError("item destination assignment quantity must be positive")
        if quantity == 1:
            destination = self._next_destination()
            allocations = ((destination, self.assign_route(destination.entity_id), 1),)
        else:
            self.initialize_destinations()
            destinations = tuple(self.state.destinations.values())
            hot_count = max(1, int(len(destinations) * 0.20))
            hot = destinations[:hot_count]
            cold = destinations[hot_count:] or hot
            hot_destination = hot[self._hot_cursor % len(hot)]
            cold_destination = cold[self._cold_cursor % len(cold)]
            self._hot_cursor += 1
            self._cold_cursor += 1
            # Preserve the existing four-hot/one-cold phase without consuming unassigned hot IDs.
            self._destination_cursor += 5
            cold_quantity = max(1, round(quantity * 0.20))
            hot_quantity = quantity - cold_quantity
            allocations = (
                (hot_destination, self.assign_route(hot_destination.entity_id), hot_quantity),
                (cold_destination, self.assign_route(cold_destination.entity_id), cold_quantity),
            )
        self.state.update_batch_attributes(
            batch_id,
            destination_allocations=tuple(
                (destination.entity_id, route.entity_id, allocation_quantity)
                for destination, route, allocation_quantity in allocations
            ),
            assigned_quantity=quantity,
        )
        return allocations

    def _next_destination(self) -> Destination:
        self.initialize_destinations()
        destinations = tuple(self.state.destinations.values())
        hot_count = max(1, int(len(destinations) * 0.20))
        hot = destinations[:hot_count]
        cold = destinations[hot_count:] or hot
        if self._destination_cursor % 5 < 4:
            destination = hot[self._hot_cursor % len(hot)]
            self._hot_cursor += 1
        else:
            destination = cold[self._cold_cursor % len(cold)]
            self._cold_cursor += 1
        self._destination_cursor += 1
        return destination

    def assign_route(self, destination_id: str) -> Route:
        self.initialize_routes()
        for route in self.state.routes.values():
            if route.attributes.get("destination_id") == destination_id:
                return route
        raise KeyError(f"route not found for destination: {destination_id}")

    def assign_truck(self) -> Truck:
        truck = self.state.add_entity(
            self.entity_factory.create_truck(
                assigned_pallet_count=0,
                capacity_pallets=self.configuration.kty_pallets_per_truck,
            )
        )
        self.state.truck_queue.append(truck.entity_id)
        return truck

    def assign_gate(self) -> str:
        if not self.state.outbound_gates:
            for index in range(self.configuration.outbound_gate_count):
                self.state.add_entity(self.entity_factory.create_outbound_gate(index))
        gates = tuple(self.state.outbound_gates.values())
        gate = gates[self._gate_cursor % len(gates)]
        self._gate_cursor += 1
        return gate.entity_id
