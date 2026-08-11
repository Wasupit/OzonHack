"""Factories for warehouse configuration, entities and resources."""

from __future__ import annotations

from runtime import Resource, SimulationRuntime
from runtime.resources import ResourceRegistry
from warehouse.configuration import WarehouseConfiguration
from warehouse.entities import (
    Buffer,
    Conveyor,
    DamagedKTY,
    Destination,
    DestinationGroup,
    ExceptionStation,
    Item,
    ItemBatch,
    KTY,
    NewKTY,
    Operator,
    OutboundGate,
    OutboundPallet,
    Pallet,
    ReusableKTY,
    Robot,
    Route,
    Sorter,
    SorterInput,
    SorterOutput,
    Truck,
    WasteBuffer,
)
from warehouse.lifecycle import ItemState, KTYState, PalletState, TruckState
from warehouse.resources import (
    BoxCloserResource,
    BoxFormerResource,
    BoxOpenerResource,
    ConveyorResource,
    ExceptionStationResource,
    GateResource,
    OperatorResource,
    RobotResource,
    SorterResource,
    WarehouseResourceWrapper,
    WasteRemovalResource,
)
from warehouse.state import WarehouseState


class WarehouseFactory:
    """Creates the domain aggregate around an existing SimulationRuntime."""

    def create_configuration(self, overrides: dict[str, object] | None = None) -> WarehouseConfiguration:
        return WarehouseConfiguration.from_overrides(overrides or {}) if overrides else WarehouseConfiguration.baseline()


class WarehouseEntityFactory:
    """Constructs domain entities only."""

    def __init__(self, configuration: WarehouseConfiguration) -> None:
        self.configuration = configuration
        self._counters: dict[str, int] = {}

    def create_item(self, current_time: float = 0.0) -> Item:
        return Item(self._id("item"), "item", current_time, state=ItemState.CREATED.value)

    def create_item_batch(self, quantity: int, current_time: float = 0.0, **attributes: object) -> ItemBatch:
        return ItemBatch(
            self._id("item-batch"),
            "item_batch",
            quantity,
            current_time,
            state=ItemState.CREATED.value,
            attributes=attributes,
        )

    def create_kty(self, current_time: float = 0.0, **attributes: object) -> KTY:
        attrs = {"item_count": self.configuration.items_per_kty, "fill_count": 0, **attributes}
        return KTY(self._id("kty"), "kty", current_time, state=KTYState.CREATED.value, attributes=attrs)

    def create_reusable_kty(self, current_time: float = 0.0, **attributes: object) -> ReusableKTY:
        return ReusableKTY(self._id("reusable-kty"), "reusable_kty", current_time, state=KTYState.EMPTY.value, attributes=attributes)

    def create_damaged_kty(self, current_time: float = 0.0, **attributes: object) -> DamagedKTY:
        return DamagedKTY(self._id("damaged-kty"), "damaged_kty", current_time, state=KTYState.COMPLETED.value, attributes=attributes)

    def create_new_kty(self, current_time: float = 0.0, **attributes: object) -> NewKTY:
        return NewKTY(self._id("new-kty"), "new_kty", current_time, state=KTYState.EMPTY.value, attributes=attributes)

    def create_pallet(self, current_time: float = 0.0, **attributes: object) -> Pallet:
        return Pallet(self._id("pallet"), "pallet", current_time, state=PalletState.CREATED.value, attributes=attributes)

    def create_outbound_pallet(self, current_time: float = 0.0, **attributes: object) -> OutboundPallet:
        return OutboundPallet(self._id("outbound-pallet"), "outbound_pallet", current_time, state=PalletState.LOADED.value, attributes=attributes)

    def create_destination(self, index: int, current_time: float = 0.0, group_id: str | None = None) -> Destination:
        return Destination(
            self._id("destination"),
            "destination",
            current_time,
            attributes={"index": index, "group_id": group_id},
        )

    def create_destination_group(self, name: str, current_time: float = 0.0) -> DestinationGroup:
        return DestinationGroup(self._id("destination-group"), "destination_group", current_time, attributes={"name": name})

    def create_route(self, name: str, current_time: float = 0.0, **attributes: object) -> Route:
        return Route(self._id("route"), "route", current_time, attributes={"name": name, **attributes})

    def create_truck(self, current_time: float = 0.0, **attributes: object) -> Truck:
        return Truck(self._id("truck"), "truck", current_time, state=TruckState.SCHEDULED.value, attributes=attributes)

    def create_outbound_gate(self, index: int, current_time: float = 0.0) -> OutboundGate:
        return OutboundGate(self._id("gate"), "outbound_gate", current_time, attributes={"index": index})

    def create_buffer(self, name: str, queue_id: str, current_time: float = 0.0, **attributes: object) -> Buffer:
        return Buffer(self._id("buffer"), "buffer", current_time, attributes={"name": name, "queue_id": queue_id, **attributes})

    def create_waste_buffer(self, queue_id: str, current_time: float = 0.0, **attributes: object) -> WasteBuffer:
        return WasteBuffer(self._id("waste-buffer"), "waste_buffer", current_time, attributes={"queue_id": queue_id, **attributes})

    def create_sorter(self, index: int, current_time: float = 0.0) -> Sorter:
        return Sorter(self._id("sorter"), "sorter", current_time, attributes={"index": index})

    def create_sorter_input(self, sorter_id: str, current_time: float = 0.0) -> SorterInput:
        return SorterInput(self._id("sorter-input"), "sorter_input", current_time, attributes={"sorter_id": sorter_id})

    def create_sorter_output(self, sorter_id: str, destination_id: str, current_time: float = 0.0) -> SorterOutput:
        return SorterOutput(self._id("sorter-output"), "sorter_output", current_time, attributes={"sorter_id": sorter_id, "destination_id": destination_id})

    def create_operator(self, index: int, current_time: float = 0.0) -> Operator:
        return Operator(self._id("operator"), "operator", current_time, attributes={"index": index})

    def create_robot(self, index: int, current_time: float = 0.0) -> Robot:
        return Robot(self._id("robot"), "robot", current_time, attributes={"index": index})

    def create_conveyor(self, index: int, current_time: float = 0.0) -> Conveyor:
        return Conveyor(self._id("conveyor"), "conveyor", current_time, attributes={"index": index})

    def create_exception_station(self, index: int, current_time: float = 0.0) -> ExceptionStation:
        return ExceptionStation(self._id("exception-station"), "exception_station", current_time, attributes={"index": index})

    def _id(self, prefix: str) -> str:
        value = self._counters.get(prefix, 0)
        self._counters[prefix] = value + 1
        return f"{prefix}-{value:012d}"


class WarehouseResourceFactory:
    """Constructs runtime resources for warehouse resource wrappers."""

    def __init__(self, configuration: WarehouseConfiguration, runtime_resources: ResourceRegistry) -> None:
        self.configuration = configuration
        self.runtime_resources = runtime_resources

    def register_resource(
        self,
        resource_id: str,
        resource_type: str,
        capacity: int = 1,
        *,
        queue_id: str | None = None,
    ) -> Resource:
        resource = Resource(resource_id, resource_type, capacity=capacity, queue_id=queue_id)
        self.runtime_resources.register(resource)
        return resource

    def create_default_resources(self) -> tuple[Resource, ...]:
        resources: list[Resource] = []
        for index in range(self.configuration.sorter_count):
            resources.append(self.register_resource(f"sorter-{index:03d}", "sorter", self.configuration.sorter_resource_capacity))
        for index in range(self.configuration.operator_count):
            resources.append(self.register_resource(f"operator-{index:03d}", "operator", self.configuration.operator_resource_capacity))
        for index in range(self.configuration.robot_count):
            resources.append(self.register_resource(f"robot-{index:03d}", "robot", self.configuration.robot_resource_capacity))
        for index in range(self.configuration.conveyor_count):
            resources.append(self.register_resource(f"conveyor-{index:03d}", "conveyor", self.configuration.conveyor_resource_capacity))
        for index in range(self.configuration.box_opener_count):
            resources.append(self.register_resource(f"box-opener-{index:03d}", "box_opener", self.configuration.box_opener_resource_capacity))
        for index in range(self.configuration.box_closer_count):
            resources.append(self.register_resource(f"box-closer-{index:03d}", "box_closer", self.configuration.box_closer_resource_capacity))
        for index in range(self.configuration.box_former_count):
            resources.append(self.register_resource(f"box-former-{index:03d}", "box_former", self.configuration.box_former_resource_capacity))
        for index in range(self.configuration.waste_removal_count):
            resources.append(self.register_resource(f"waste-removal-{index:03d}", "waste_removal", self.configuration.waste_removal_resource_capacity))
        for index in range(self.configuration.exception_station_count):
            resources.append(self.register_resource(f"exception-station-{index:03d}", "exception_station", self.configuration.exception_station_resource_capacity))
        for index in range(self.configuration.outbound_gate_count):
            resources.append(self.register_resource(f"gate-{index:03d}", "outbound_gate", self.configuration.gate_resource_capacity))
        return tuple(resources)

    def create_default_resource_wrappers(self) -> tuple[WarehouseResourceWrapper, ...]:
        resources = self.create_default_resources()
        wrappers: list[WarehouseResourceWrapper] = []
        for resource in resources:
            if resource.resource_type == "sorter":
                wrappers.append(SorterResource(resource))
            elif resource.resource_type == "operator":
                wrappers.append(OperatorResource(resource))
            elif resource.resource_type == "robot":
                wrappers.append(RobotResource(resource))
            elif resource.resource_type == "conveyor":
                wrappers.append(ConveyorResource(resource))
            elif resource.resource_type == "box_opener":
                wrappers.append(BoxOpenerResource(resource))
            elif resource.resource_type == "box_closer":
                wrappers.append(BoxCloserResource(resource))
            elif resource.resource_type == "box_former":
                wrappers.append(BoxFormerResource(resource))
            elif resource.resource_type == "waste_removal":
                wrappers.append(WasteRemovalResource(resource))
            elif resource.resource_type == "exception_station":
                wrappers.append(ExceptionStationResource(resource))
            elif resource.resource_type == "outbound_gate":
                wrappers.append(GateResource(resource))
        return tuple(wrappers)


def build_state(runtime: SimulationRuntime, configuration: WarehouseConfiguration) -> WarehouseState:
    state = WarehouseState(runtime)
    entity_factory = WarehouseEntityFactory(configuration)
    for index in range(configuration.outbound_gate_count):
        state.add_entity(entity_factory.create_outbound_gate(index))
    return state
