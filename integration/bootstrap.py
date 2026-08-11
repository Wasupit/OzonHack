"""Single bootstrap for the executable P4.5 digital twin baseline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

from analytics import EngineeringAnalyticsRuntime
from runtime import BaseEvent, EventExecutionResult, SimulationRuntime
from warehouse.configuration import WarehouseConfiguration
from warehouse.domain import WarehouseDomain
from warehouse.events import InboundBatchArrived, PalletOpened

from integration.deadlock import DeadlockDetector
from integration.engine import SimulationEngine
from integration.health import SimulationHealthMonitor
from integration.livelock import LivelockDetector
from integration.timeline import TimelineRuntime
from integration.validation import ExecutionValidation
from integration.warmup import WarmupRuntime


@dataclass(frozen=True, slots=True)
class SimulationBootstrap:
    """Builds exactly one integrated runtime/domain execution baseline."""

    seed: int = 20260707
    scenario_name: str = "Baseline_100k"
    inbound_pallets: int = 2
    configuration_overrides: Mapping[str, object] | None = None

    def build(self) -> SimulationEngine:
        runtime = SimulationRuntime(seed=self.seed)
        configuration = (
            WarehouseConfiguration.from_overrides(self.configuration_overrides)
            if self.configuration_overrides
            else WarehouseConfiguration.baseline()
        )
        domain = WarehouseDomain(runtime, configuration)
        domain.initialize_static_domain()
        self._initialize_outbound_gates(domain)
        domain.register_mandatory_processes()
        self._register_passive_handlers(runtime)

        validation = ExecutionValidation()
        validation.validate_bootstrap(runtime, domain)
        first_event = InboundBatchArrived(
            0.0,
            payload={"pallet_count": self.inbound_pallets, "scenario": self.scenario_name},
            metadata={"scenario": self.scenario_name},
        )
        runtime.schedule_event(first_event)

        return SimulationEngine(
            runtime=runtime,
            warehouse_domain=domain,
            timeline=TimelineRuntime(),
            validation=validation,
            health_monitor=SimulationHealthMonitor(),
            deadlock_detector=DeadlockDetector(),
            livelock_detector=LivelockDetector(),
            warmup_runtime=WarmupRuntime(configuration),
            analytics_runtime=EngineeringAnalyticsRuntime(),
            scenario_name=self.scenario_name,
            inbound_pallets=self.inbound_pallets,
            reset_factory=self.build,
        )

    def run_smoke(self, *, max_events: int = 10000) -> object:
        return self.build().run(max_events=max_events)

    def _register_passive_handlers(self, runtime: SimulationRuntime) -> None:
        if not runtime.event_registry.has(PalletOpened.EVENT_TYPE):
            runtime.register_event_handler(PalletOpened.EVENT_TYPE, self._handle_passive_event)

    def _handle_passive_event(self, event: BaseEvent, runtime: object) -> EventExecutionResult:
        return EventExecutionResult()

    def _initialize_outbound_gates(self, domain: WarehouseDomain) -> None:
        if domain.state.outbound_gates:
            return
        for index in range(domain.configuration.outbound_gate_count):
            domain.state.add_entity(domain.entity_factory.create_outbound_gate(index))
