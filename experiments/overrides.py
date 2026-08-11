"""Configuration override runtime for experiment scenarios."""

from __future__ import annotations

from dataclasses import fields, replace
from typing import Any, Mapping

from warehouse import WarehouseConfiguration


class ParameterOverrideRuntime:
    """Applies scenario overrides without mutating source configuration."""

    BUFFER_FIELDS = (
        "inbound_buffer_capacity",
        "opening_buffer_capacity",
        "sorter_input_buffer_capacity",
        "sorter_output_buffer_capacity",
        "empty_kty_buffer_capacity",
        "full_kty_buffer_capacity",
        "outbound_buffer_capacity",
        "waste_buffer_capacity",
        "exception_buffer_capacity",
        "default_buffer_capacity",
    )
    SERVICE_FIELDS = (
        "inbound_service_time_hours",
        "pallet_opening_service_time_hours",
        "kty_opening_service_time_hours",
        "extraction_service_time_hours",
        "identification_service_time_hours",
        "sorting_service_time_hours",
        "packing_service_time_hours",
        "compaction_service_time_hours",
        "closing_service_time_hours",
        "palletization_service_time_hours",
        "truck_loading_service_time_hours",
        "waste_removal_service_time_hours",
        "new_kty_forming_service_time_hours",
        "reusable_kty_validation_service_time_hours",
        "exception_handling_service_time_hours",
    )
    TRAVEL_FIELDS = ("conveyor_travel_time_hours", "robot_travel_time_hours", "manual_transport_time_hours")
    ALIASES = {
        "sorter_capacity": "sorter_capacity_items_per_hour",
        "outbound_gates": "outbound_gate_count",
        "gate_count": "outbound_gate_count",
        "truck_cycle": "truck_cycle_hours",
        "truck_loading_service_time": "truck_loading_service_time_hours",
        "barcode_failure": "barcode_failure_probability",
        "nonsort": "nonsort_probability",
        "kty_reuse": "kty_reuse_ratio",
        "kty_damage": "kty_damage_ratio",
        "warmup": "warmup_enabled",
    }

    def __init__(self) -> None:
        self.configuration_fields = {field.name for field in fields(WarehouseConfiguration)}

    def apply(
        self,
        base: WarehouseConfiguration | None = None,
        overrides: Mapping[str, Any] | None = None,
    ) -> WarehouseConfiguration:
        base_config = base or WarehouseConfiguration.baseline()
        expanded = self.expand(overrides or {})
        return replace(
            base_config,
            **expanded,
            scenario_overrides={**dict(base_config.scenario_overrides), **expanded},
        )

    def expand(self, overrides: Mapping[str, Any], *, validate: bool = True) -> dict[str, Any]:
        expanded: dict[str, Any] = {}
        for key, value in overrides.items():
            canonical = self.ALIASES.get(key, key)
            if canonical == "buffer_capacity":
                expanded.update({field_name: value for field_name in self.BUFFER_FIELDS})
            elif canonical == "queue_capacity":
                expanded["operation_queue_capacity"] = value
            elif canonical == "travel_time":
                expanded.update({field_name: value for field_name in self.TRAVEL_FIELDS})
            elif canonical == "service_time":
                expanded.update({field_name: value for field_name in self.SERVICE_FIELDS})
            elif canonical == "packing_time":
                expanded["packing_service_time_hours"] = value
            elif canonical == "closing_time":
                expanded["closing_service_time_hours"] = value
            elif canonical == "opening_time":
                expanded["kty_opening_service_time_hours"] = value
            elif canonical == "truck_count":
                expanded["outbound_gate_count"] = value
            elif canonical == "exception_probability":
                expanded["barcode_failure_probability"] = value
            else:
                expanded[canonical] = value
        if "kty_reuse_ratio" in expanded and "kty_damage_ratio" not in expanded:
            expanded["kty_damage_ratio"] = 1.0 - float(expanded["kty_reuse_ratio"])
        if "kty_damage_ratio" in expanded and "kty_reuse_ratio" not in expanded:
            expanded["kty_reuse_ratio"] = 1.0 - float(expanded["kty_damage_ratio"])
        if validate:
            self.validate(expanded)
        return expanded

    def validate(self, overrides: Mapping[str, Any]) -> None:
        unknown = set(overrides) - self.configuration_fields
        if unknown:
            raise ValueError(f"unknown experiment override fields: {sorted(unknown)}")
        WarehouseConfiguration.from_overrides(overrides)

    def snapshot(self, configuration: WarehouseConfiguration) -> dict[str, Any]:
        snapshot: dict[str, Any] = {}
        for field in fields(WarehouseConfiguration):
            value = getattr(configuration, field.name)
            if isinstance(value, Mapping):
                snapshot[field.name] = dict(value)
            else:
                snapshot[field.name] = value
        return snapshot
