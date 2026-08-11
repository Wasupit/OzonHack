"""Top-level owner for deterministic simulation runtime state."""

from __future__ import annotations

from typing import Callable
import sys

from runtime.clock import SimulationClock
from runtime.dispatcher import EventDispatcher
from runtime.entities import EntityRegistry
from runtime.events import BaseEvent, EventRegistry, RuntimeEventBus
from runtime.logging import RuntimeLogger
from runtime.metrics import MetricsRuntime
from runtime.queues import QueueRegistry
from runtime.random import SimulationRandom
from runtime.replay import ReplayRuntime
from runtime.resources import ReservationRuntime, ResourceRegistry
from runtime.scenario import ScenarioRuntime
from runtime.scheduler import SimulationScheduler
from runtime.snapshots import RuntimeSnapshot, SnapshotRuntime
from runtime.state import RuntimeStatistics, SimulationState
from runtime.validation import ValidationRuntime


class SimulationRuntime:
    """Single top-level owner for simulation runtime components."""

    def __init__(self, *, seed: int = 0, scenario: ScenarioRuntime | None = None) -> None:
        self.clock = SimulationClock()
        self.scheduler = SimulationScheduler()
        self.event_registry = EventRegistry()
        self.entities = EntityRegistry()
        self.resources = ResourceRegistry()
        self.queues = QueueRegistry()
        self.metrics = MetricsRuntime()
        self.event_bus = RuntimeEventBus()
        self.random = SimulationRandom(seed)
        self.validation = ValidationRuntime()
        self.logger = RuntimeLogger()
        self.scenario = scenario or ScenarioRuntime(seed=seed)
        self.reservations = ReservationRuntime(self.resources)
        self.state = SimulationState(
            clock=self.clock,
            scheduler=self.scheduler,
            entities=self.entities,
            resources=self.resources,
            queues=self.queues,
            metrics=self.metrics,
            scenario=self.scenario,
            statistics=RuntimeStatistics(),
            runtime_metadata={"runtime": "custom-python-des", "layer": "P3"},
        )
        self.snapshot_runtime = SnapshotRuntime()
        self.replay_runtime = ReplayRuntime()
        self.dispatcher = EventDispatcher(
            clock=self.clock,
            scheduler=self.scheduler,
            event_registry=self.event_registry,
            event_bus=self.event_bus,
            reservation_runtime=self.reservations,
            validation_runtime=self.validation,
            entity_registry=self.entities,
            resource_registry=self.resources,
        )
        self.event_bus.subscribe("*", self.logger.handle_signal)
        self.event_bus.subscribe("*", self.metrics.handle_signal)

    def register_event_handler(self, event_type: str, handler: Callable[[BaseEvent, object], object]) -> None:
        self.event_registry.register(event_type, handler)

    def schedule_event(self, event: BaseEvent) -> BaseEvent:
        scheduled = self.scheduler.schedule(event, current_time=self.clock.current_time)
        self.metrics.increment("events_scheduled")
        self.state.statistics.events_scheduled += 1
        return scheduled

    def cancel_event(self, event_id: str) -> BaseEvent:
        event = self.scheduler.cancel(event_id)
        self.metrics.increment("events_cancelled")
        self.state.statistics.events_cancelled += 1
        return event

    def run(self) -> tuple[BaseEvent, ...]:
        self.clock.run()
        return self._run_loop()

    def run_until(self, target_time: float) -> tuple[BaseEvent, ...]:
        self.clock.run_until(target_time)
        return self._run_loop()

    def run_duration(self, duration: float) -> tuple[BaseEvent, ...]:
        self.clock.run_duration(duration)
        return self._run_loop()

    def run_event_limit(self, event_limit: int) -> tuple[BaseEvent, ...]:
        self.clock.run_event_limit(event_limit)
        return self._run_loop()

    def step(self) -> tuple[BaseEvent, ...]:
        self.clock.step()
        return self._run_loop()

    def create_snapshot(self) -> RuntimeSnapshot:
        self.validation.validate_snapshot_time(self.clock.current_time)
        return self.snapshot_runtime.create_snapshot(self.state, random_state=self.random.get_state())

    def restore_snapshot(self, snapshot: RuntimeSnapshot) -> None:
        self.snapshot_runtime.restore_snapshot(self.state, snapshot)
        if snapshot.random_state is not None:
            self.random.set_state(snapshot.random_state)
        self.reservations = ReservationRuntime(self.resources)
        self.dispatcher.reservation_runtime = self.reservations
        self.validation.reset(current_time=snapshot.simulation_time)
        self.validation.validate_snapshot_time(snapshot.simulation_time)

    def replay(self, snapshot: RuntimeSnapshot, *, event_limit: int | None = None) -> object:
        return self.replay_runtime.replay(self, snapshot, event_limit=event_limit)

    def _run_loop(self) -> tuple[BaseEvent, ...]:
        executed: list[BaseEvent] = []
        try:
            while True:
                event = self.dispatcher.execute_next(self)
                if event is None:
                    break
                executed.append(event)
                self.state.statistics.events_executed += 1
                self.validation.validate_scheduler(self.scheduler)
                self.validation.validate_queues(self.queues)
                self.validation.validate_reservations(self.reservations)
        finally:
            self.state.statistics.validation_failures = self.validation.validation_failures
            self._record_runtime_gauges()
            self.clock.stop()
        return tuple(executed)

    def _record_runtime_gauges(self) -> None:
        event_count = self.clock.event_counter
        current_time = self.clock.current_time
        self.metrics.observe("entity_count", self.entities.entity_count(), current_time)
        self.metrics.observe("batch_count", self.entities.batch_count(), current_time)
        self.metrics.observe("pending_events", self.scheduler.pending_count(), current_time)
        self.metrics.observe("event_throughput", event_count / current_time if current_time > 0 else float(event_count), current_time)
        self.metrics.observe("simulation_speed", float(event_count), current_time, unit="events")
        self.metrics.observe("memory_estimate", self._memory_estimate(), current_time, unit="bytes")

    def _memory_estimate(self) -> float:
        return float(
            sys.getsizeof(self.entities.entities())
            + sys.getsizeof(self.entities.batches())
            + sys.getsizeof(self.resources.resources())
            + sys.getsizeof(self.scheduler.pending_events())
        )
