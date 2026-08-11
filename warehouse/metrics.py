"""Warehouse domain metrics integration."""

from __future__ import annotations

from runtime import SimulationRuntime


class WarehouseMetricsRuntime:
    """Translates domain events into MetricsRuntime samples."""

    def __init__(self, runtime: SimulationRuntime) -> None:
        self.runtime = runtime

    def processed_items(self, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.increment("warehouse_processed_items", quantity)
        self.runtime.metrics.observe("processed_items", quantity, simulation_time, unit="items")

    def processed_kty(self, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.increment("warehouse_processed_kty", quantity)
        self.runtime.metrics.observe("processed_kty", quantity, simulation_time, unit="kty")

    def processed_pallets(self, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.increment("warehouse_processed_pallets", quantity)
        self.runtime.metrics.observe("processed_pallets", quantity, simulation_time, unit="pallets")

    def processed_trucks(self, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.increment("warehouse_processed_trucks", quantity)
        self.runtime.metrics.observe("processed_trucks", quantity, simulation_time, unit="trucks")

    def destination_load(self, destination_id: str, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.observe(
            "destination_load",
            quantity,
            simulation_time,
            unit="items",
            tags={"destination_id": destination_id},
        )

    def kty_reuse(self, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.increment("warehouse_kty_reuse", quantity)
        self.runtime.metrics.observe("kty_reuse", quantity, simulation_time, unit="kty")

    def kty_damage(self, quantity: int, simulation_time: float) -> None:
        self.runtime.metrics.increment("warehouse_kty_damage", quantity)
        self.runtime.metrics.observe("kty_damage", quantity, simulation_time, unit="kty")

    def buffer_occupancy(self, buffer_name: str, occupancy: int, simulation_time: float) -> None:
        self.runtime.metrics.observe(
            "buffer_occupancy",
            occupancy,
            simulation_time,
            unit="entities",
            tags={"buffer": buffer_name},
        )

    def resource_utilization(self, resource_id: str, utilization: float, simulation_time: float) -> None:
        self.runtime.metrics.observe(
            "resource_utilization",
            utilization,
            simulation_time,
            unit="ratio",
            tags={"resource_id": resource_id},
        )
