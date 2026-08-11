"""Warehouse domain aggregate."""

from __future__ import annotations

from runtime import SimulationRuntime
from warehouse.buffers import WarehouseBufferRuntime
from warehouse.configuration import WarehouseConfiguration
from warehouse.exceptions import WarehouseExceptionRuntime
from warehouse.factories import WarehouseEntityFactory, WarehouseFactory, WarehouseResourceFactory
from warehouse.flow import WarehouseFlowRuntime
from warehouse.lifecycle_runtime import WarehouseLifecycleRuntime
from warehouse.metrics import WarehouseMetricsRuntime
from warehouse.operational import OperationalExecutionRuntime
from warehouse.process_registry import WarehouseProcessRegistry
from warehouse.routing import WarehouseRoutingRuntime
from warehouse.state import WarehouseState
from warehouse.validation import WarehouseValidation


class WarehouseDomain:
    """Owns warehouse state, factories and future process registration."""

    def __init__(self, runtime: SimulationRuntime, configuration: WarehouseConfiguration | None = None) -> None:
        self.runtime = runtime
        self.configuration = configuration or WarehouseFactory().create_configuration()
        self.state = WarehouseState(runtime)
        self.entity_factory = WarehouseEntityFactory(self.configuration)
        self.resource_factory = WarehouseResourceFactory(self.configuration, runtime.resources)
        self.lifecycle = WarehouseLifecycleRuntime(self.state)
        self.buffers = WarehouseBufferRuntime(self.configuration, self.state, self.entity_factory)
        self.flow = WarehouseFlowRuntime(self.buffers, self.lifecycle)
        self.routing = WarehouseRoutingRuntime(self.configuration, self.state, self.entity_factory)
        self.exceptions = WarehouseExceptionRuntime(self.configuration, runtime)
        self.validation = WarehouseValidation(self.configuration, self.state)
        self.metrics = WarehouseMetricsRuntime(runtime)
        self.operational = OperationalExecutionRuntime(self)
        self.process_registry = WarehouseProcessRegistry(self)

    def initialize_static_domain(self) -> None:
        self.buffers.create_default_buffers()
        self.routing.initialize_destinations()
        self.routing.initialize_routes()
        self.resource_factory.create_default_resource_wrappers()
        self.operational.initialize()

    def register_mandatory_processes(self) -> None:
        from warehouse.processes import (
            ClosingProcess,
            ExceptionProcess,
            ExtractionProcess,
            IdentificationProcess,
            InboundProcess,
            KTYOpeningProcess,
            NewKTYProcess,
            OutboundProcess,
            PackingProcess,
            PalletOpeningProcess,
            PalletizationProcess,
            ReusableKTYProcess,
            SortingProcess,
            WasteProcess,
        )

        for process in (
            InboundProcess(self),
            PalletOpeningProcess(self),
            KTYOpeningProcess(self),
            ExtractionProcess(self),
            IdentificationProcess(self),
            SortingProcess(self),
            PackingProcess(self),
            ClosingProcess(self),
            PalletizationProcess(self),
            OutboundProcess(self),
            WasteProcess(self),
            ReusableKTYProcess(self),
            NewKTYProcess(self),
            ExceptionProcess(self),
        ):
            self.process_registry.add(process)

    @classmethod
    def create(cls, runtime: SimulationRuntime, overrides: dict[str, object] | None = None) -> "WarehouseDomain":
        configuration = WarehouseFactory().create_configuration(overrides)
        return cls(runtime, configuration)
