"""Warehouse configuration sourced from P2 analytical parameters."""

from __future__ import annotations

from dataclasses import dataclass, replace
from types import MappingProxyType
from typing import Any, Mapping


@dataclass(frozen=True, slots=True)
class WarehouseConfiguration:
    """All warehouse constants and scenario overrides live here."""

    items_per_hour: float = 100000.0
    items_per_kty: int = 27
    kty_per_pallet: int = 20
    destination_count: int = 400
    outbound_gate_count: int = 24
    kty_pallets_per_truck: int = 16
    kty_reuse_ratio: float = 0.80
    kty_damage_ratio: float = 0.20
    truck_cycle_hours: float = 2.0
    pallets_per_hour: float = 185.2
    kty_per_hour: float = 3703.7
    kty_max_weight_kg: float = 30.0
    item_max_weight_kg: float = 10.0
    item_sortable_side_mm: float = 320.0
    kty_length_mm: int = 600
    kty_width_mm: int = 400
    kty_height_mm: int = 400
    gate_buffer_trucks_min: float = 1.5
    gate_buffer_trucks_max: float = 2.0
    fill_threshold_items: int = 27
    output_kty_fill_timeout_hours: float = 0.5
    allow_timeout_output_kty: bool = True
    allow_partial_output_kty: bool = True
    output_kty_closure_policy: str = "full_or_timeout_with_end_of_run_partial"
    allow_partial_outbound_pallet: bool = True
    sorter_count: int = 18
    sorter_capacity_items_per_hour: float = 10000.0
    operator_count: int = 139
    robot_count: int = 0
    conveyor_count: int = 1
    box_opener_count: int = 15
    box_closer_count: int = 12
    box_former_count: int = 6
    exception_station_count: int = 4
    waste_removal_count: int = 6
    process_delay_hours: float = 0.0
    kty_opening_delay_hours: float = 0.0
    sorting_delay_hours: float = 0.0
    closing_delay_hours: float = 0.0
    palletization_delay_hours: float = 0.0
    nonsort_probability: float = 0.0
    barcode_failure_probability: float = 0.0
    damaged_goods_probability: float = 0.0
    exception_return_probability: float = 0.0
    inbound_buffer_capacity: int = 10000
    opening_buffer_capacity: int = 5000
    sorter_input_buffer_capacity: int = 5000
    sorter_output_buffer_capacity: int = 5000
    empty_kty_buffer_capacity: int = 5000
    full_kty_buffer_capacity: int = 5000
    outbound_buffer_capacity: int = 2000
    waste_buffer_capacity: int = 1000
    exception_buffer_capacity: int = 1000
    default_buffer_capacity: int = 5000
    operational_enabled: bool = True
    operation_queue_capacity: int = 10000
    operation_queue_policy: str = "fifo"
    operational_retry_delay_hours: float = 0.001
    retry_policy: str = "fixed_delay"
    blocking_policy: str = "retry"
    reservation_policy: str = "first_available"
    release_policy: str = "release_on_completion"
    failure_policy: str = "deterministic_hook"
    recovery_policy: str = "repair_then_idle"
    sorter_resource_capacity: int = 1
    operator_resource_capacity: int = 1
    robot_resource_capacity: int = 1
    conveyor_resource_capacity: int = 1
    gate_resource_capacity: int = 1
    box_opener_resource_capacity: int = 1
    box_closer_resource_capacity: int = 1
    box_former_resource_capacity: int = 1
    waste_removal_resource_capacity: int = 1
    exception_station_resource_capacity: int = 1
    service_time_distribution: str = "constant"
    travel_time_distribution: str = "constant"
    service_time_min_hours: float = 0.00001
    service_time_max_hours: float = 0.05
    travel_time_min_hours: float = 0.0
    travel_time_max_hours: float = 0.02
    inbound_service_time_hours: float = 0.001
    pallet_opening_service_time_hours: float = 0.006
    kty_opening_service_time_hours: float = 0.003
    extraction_service_time_hours: float = 0.001
    identification_service_time_hours: float = 0.001
    sorting_service_time_hours: float = 0.002
    packing_service_time_hours: float = 0.003
    compaction_service_time_hours: float = 0.001
    closing_service_time_hours: float = 0.002
    palletization_service_time_hours: float = 0.002
    truck_loading_service_time_hours: float = 0.01
    waste_removal_service_time_hours: float = 0.004
    new_kty_forming_service_time_hours: float = 0.004
    reusable_kty_validation_service_time_hours: float = 0.001
    exception_handling_service_time_hours: float = 0.003
    conveyor_travel_time_hours: float = 0.001
    robot_travel_time_hours: float = 0.002
    manual_transport_time_hours: float = 0.003
    operation_service_time_overrides: Mapping[str, Any] = MappingProxyType({})
    operation_travel_time_overrides: Mapping[str, Any] = MappingProxyType({})
    warmup_enabled: bool = False
    warmup_duration_hours: float = 0.0
    warmup_event_count: int = 0
    repair_time_hours: float = 0.05
    failure_retry_delay_hours: float = 0.001
    repair_queue_capacity: int = 100
    scenario_overrides: Mapping[str, Any] = MappingProxyType({})

    def __post_init__(self) -> None:
        if self.items_per_hour <= 0:
            raise ValueError("items_per_hour must be positive")
        if self.items_per_kty <= 0:
            raise ValueError("items_per_kty must be positive")
        if self.kty_per_pallet <= 0:
            raise ValueError("kty_per_pallet must be positive")
        if self.destination_count <= 0:
            raise ValueError("destination_count must be positive")
        if self.outbound_gate_count <= 0:
            raise ValueError("outbound_gate_count must be positive")
        if self.kty_pallets_per_truck <= 0:
            raise ValueError("kty_pallets_per_truck must be positive")
        for capacity in (
            self.inbound_buffer_capacity,
            self.opening_buffer_capacity,
            self.sorter_input_buffer_capacity,
            self.sorter_output_buffer_capacity,
            self.empty_kty_buffer_capacity,
            self.full_kty_buffer_capacity,
            self.outbound_buffer_capacity,
            self.waste_buffer_capacity,
            self.exception_buffer_capacity,
            self.default_buffer_capacity,
            self.operation_queue_capacity,
            self.repair_queue_capacity,
            self.sorter_resource_capacity,
            self.operator_resource_capacity,
            self.robot_resource_capacity,
            self.conveyor_resource_capacity,
            self.gate_resource_capacity,
            self.box_opener_resource_capacity,
            self.box_closer_resource_capacity,
            self.box_former_resource_capacity,
            self.waste_removal_resource_capacity,
            self.exception_station_resource_capacity,
        ):
            if capacity <= 0:
                raise ValueError("warehouse capacities must be positive")
        if round(self.kty_reuse_ratio + self.kty_damage_ratio, 6) != 1.0:
            raise ValueError("kty reuse and damage ratios must sum to 1")
        for probability in (
            self.nonsort_probability,
            self.barcode_failure_probability,
            self.damaged_goods_probability,
            self.exception_return_probability,
        ):
            if not 0 <= probability <= 1:
                raise ValueError("exception probabilities must be between 0 and 1")
        object.__setattr__(self, "scenario_overrides", MappingProxyType(dict(self.scenario_overrides)))
        object.__setattr__(
            self,
            "operation_service_time_overrides",
            MappingProxyType(dict(self.operation_service_time_overrides)),
        )
        object.__setattr__(
            self,
            "operation_travel_time_overrides",
            MappingProxyType(dict(self.operation_travel_time_overrides)),
        )
        for duration in (
            self.operational_retry_delay_hours,
            self.service_time_min_hours,
            self.service_time_max_hours,
            self.travel_time_min_hours,
            self.travel_time_max_hours,
            self.inbound_service_time_hours,
            self.pallet_opening_service_time_hours,
            self.kty_opening_service_time_hours,
            self.extraction_service_time_hours,
            self.identification_service_time_hours,
            self.sorting_service_time_hours,
            self.packing_service_time_hours,
            self.compaction_service_time_hours,
            self.closing_service_time_hours,
            self.palletization_service_time_hours,
            self.truck_loading_service_time_hours,
            self.waste_removal_service_time_hours,
            self.new_kty_forming_service_time_hours,
            self.reusable_kty_validation_service_time_hours,
            self.exception_handling_service_time_hours,
            self.conveyor_travel_time_hours,
            self.robot_travel_time_hours,
            self.manual_transport_time_hours,
            self.warmup_duration_hours,
            self.repair_time_hours,
            self.failure_retry_delay_hours,
            self.output_kty_fill_timeout_hours,
        ):
            if duration < 0:
                raise ValueError("operational durations must be non-negative")
        if self.output_kty_closure_policy != "full_or_timeout_with_end_of_run_partial":
            raise ValueError("unsupported output KTY closure policy")
        if self.warmup_event_count < 0:
            raise ValueError("warmup_event_count must be non-negative")
        if self.service_time_max_hours < self.service_time_min_hours:
            raise ValueError("service_time_max_hours must be >= service_time_min_hours")
        if self.travel_time_max_hours < self.travel_time_min_hours:
            raise ValueError("travel_time_max_hours must be >= travel_time_min_hours")

    @classmethod
    def baseline(cls) -> "WarehouseConfiguration":
        return cls()

    @classmethod
    def from_overrides(cls, overrides: Mapping[str, Any]) -> "WarehouseConfiguration":
        config = cls()
        unknown = set(overrides) - set(cls.__dataclass_fields__)
        if unknown:
            raise ValueError(f"unknown warehouse configuration fields: {sorted(unknown)}")
        return replace(config, **dict(overrides), scenario_overrides=dict(overrides))

    @property
    def kty_per_truck(self) -> int:
        return self.kty_pallets_per_truck * self.kty_per_pallet

    @property
    def items_per_truck(self) -> int:
        return self.kty_per_truck * self.items_per_kty

    @property
    def outbound_capacity_items_per_hour(self) -> float:
        return self.outbound_gate_count * (1.0 / self.truck_cycle_hours) * self.items_per_truck
