"""SimulationEngine executes the integrated runtime baseline."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from analytics import EngineeringAnalyticsRuntime
from runtime import RuntimeSnapshot, SimulationRuntime
from runtime.contracts import InvariantViolation
from warehouse.domain import WarehouseDomain

from integration.deadlock import DeadlockDetector
from integration.debug import DebugRuntime
from integration.health import SimulationHealthMonitor
from integration.livelock import LivelockDetector
from integration.report import SimulationIntegrityReport
from integration.timeline import TimelineRuntime
from integration.validation import ExecutionValidation
from integration.warmup import WarmupRuntime


@dataclass(frozen=True, slots=True)
class SimulationRunResult:
    completed: bool
    report: SimulationIntegrityReport
    timeline_signatures: tuple[tuple[object, ...], ...]


class SimulationEngine:
    """Owns execution commands while SimulationRuntime owns state."""

    def __init__(
        self,
        *,
        runtime: SimulationRuntime,
        warehouse_domain: WarehouseDomain,
        timeline: TimelineRuntime,
        validation: ExecutionValidation,
        health_monitor: SimulationHealthMonitor,
        deadlock_detector: DeadlockDetector,
        livelock_detector: LivelockDetector,
        warmup_runtime: WarmupRuntime,
        scenario_name: str,
        inbound_pallets: int,
        analytics_runtime: EngineeringAnalyticsRuntime | None = None,
        reset_factory: Callable[[], "SimulationEngine"] | None = None,
    ) -> None:
        self.runtime = runtime
        self.warehouse_domain = warehouse_domain
        self.timeline = timeline
        self.validation = validation
        self.health_monitor = health_monitor
        self.deadlock_detector = deadlock_detector
        self.livelock_detector = livelock_detector
        self.warmup_runtime = warmup_runtime
        self.analytics_runtime = analytics_runtime or EngineeringAnalyticsRuntime()
        self.scenario_name = scenario_name
        self.inbound_pallets = inbound_pallets
        self.debug = DebugRuntime(runtime, warehouse_domain)
        self._reset_factory = reset_factory
        self._initial_snapshot: RuntimeSnapshot | None = runtime.create_snapshot()
        self._started = False
        self._last_result: SimulationRunResult | None = None

    def start(self) -> None:
        self.validation.validate_bootstrap(self.runtime, self.warehouse_domain)
        self._started = True

    def step(self, *, max_events: int = 10000) -> tuple[object, ...]:
        if not self._started:
            self.start()
        completion_reached = self._completion_reached()
        self.deadlock_detector.check_before_step(self.runtime, self.warehouse_domain, completion_reached=completion_reached)
        if self.runtime.scheduler.pending_count() == 0:
            return ()
        previous_digest = self.validation.capture_state(self.runtime, self.warehouse_domain)
        executed_events = self.runtime.step()
        for event in executed_events:
            new_digest = self.validation.capture_state(self.runtime, self.warehouse_domain)
            self.timeline.record(event, self.runtime, self.warehouse_domain, previous_digest, new_digest)
            for operation_record in self.warehouse_domain.operational.drain_timeline_records():
                self.timeline.record_operation(operation_record)
            self.health_monitor.sample(self.runtime, self.warehouse_domain)
            self.warmup_runtime.observe(self.runtime)
            self.validation.validate_after_event(self.runtime, self.warehouse_domain, self.timeline)
            self.deadlock_detector.check_after_step(self.runtime, self.warehouse_domain)
            self.livelock_detector.check(self.runtime, self.warehouse_domain, max_events=max_events, event=event)
        return tuple(executed_events)

    def run(self, *, max_events: int = 10000) -> SimulationRunResult:
        if not self._started:
            self.start()
        while True:
            while self.runtime.scheduler.pending_count() > 0:
                if self.runtime.clock.event_counter >= max_events:
                    raise InvariantViolation("maximum event limit reached before simulation completion")
                self.step(max_events=max_events)
            if self.warehouse_domain.process_registry.finalize_pending() == 0:
                break
        return self._finish()

    def run_until(self, target_time: float, *, max_events: int = 10000) -> SimulationRunResult:
        if target_time < self.runtime.clock.current_time:
            raise InvariantViolation("run_until target cannot be earlier than current time")
        if not self._started:
            self.start()
        while self.runtime.scheduler.pending_count() > 0:
            next_event = self.runtime.scheduler.peek_next()
            if next_event is None or next_event.scheduled_time > target_time:
                break
            if self.runtime.clock.event_counter >= max_events:
                raise InvariantViolation("maximum event limit reached before run_until target")
            self.step(max_events=max_events)
        return self._finish(require_completion=False)

    def run_for(self, duration: float, *, max_events: int = 10000) -> SimulationRunResult:
        return self.run_until(self.runtime.clock.current_time + duration, max_events=max_events)

    def runUntil(self, target_time: float, *, max_events: int = 10000) -> SimulationRunResult:
        return self.run_until(target_time, max_events=max_events)

    def runFor(self, duration: float, *, max_events: int = 10000) -> SimulationRunResult:
        return self.run_for(duration, max_events=max_events)

    def reset(self) -> "SimulationEngine":
        if self._reset_factory is None:
            if self._initial_snapshot is None:
                raise InvariantViolation("engine has no initial snapshot for reset")
            self.runtime.restore_snapshot(self._initial_snapshot)
            self.timeline.clear()
            self.health_monitor.reset()
            self.livelock_detector.reset()
            self._started = False
            self._last_result = None
            return self
        fresh = self._reset_factory()
        self.__dict__.update(fresh.__dict__)
        return self

    @property
    def last_result(self) -> SimulationRunResult | None:
        return self._last_result

    def _finish(self, *, require_completion: bool = True) -> SimulationRunResult:
        flow = {}
        validation_status = "passed"
        completed = self._completion_reached() and self.runtime.scheduler.pending_count() == 0
        if require_completion:
            flow = self.validation.validate_completion(
                self.runtime,
                self.warehouse_domain,
                self.timeline,
                expected_inbound_pallets=self.inbound_pallets,
            )
            completed = True
        else:
            self.timeline.validate(event_counter=self.runtime.clock.event_counter)
        completed_entities = sum(1 for entity in self.runtime.entities.entities() if entity.state == "completed")
        analytics = self.analytics_runtime.analyze(self.runtime, self.warehouse_domain, self.timeline)
        report = SimulationIntegrityReport(
            execution_completed=completed,
            simulation_duration=self.runtime.clock.current_time,
            virtual_time=self.runtime.clock.current_time,
            events_executed=self.runtime.clock.event_counter,
            entities_created=self.runtime.entities.entity_count(),
            batches_created=self.runtime.entities.batch_count(),
            entities_completed=completed_entities,
            reservations_created=len(self.runtime.reservations.all_reservations()),
            queues_used=len(self.runtime.queues.queues()),
            validation_status=validation_status,
            health={
                **self.health_monitor.summary(),
                "warmup": self.warmup_runtime.snapshot().to_dict(),
                "active_metric_counters": self.warmup_runtime.filtered_counters(self.runtime),
            },
            flow={
                **flow,
                "operational_resources": self.warehouse_domain.operational.statistics_snapshot(),
                "operational_diagnostics": self.warehouse_domain.operational.diagnostics_snapshot(),
            },
            analytics=analytics.to_dict(),
        )
        result = SimulationRunResult(completed, report, self.timeline.signatures())
        self._last_result = result
        return result

    def _completion_reached(self) -> bool:
        if self.runtime.scheduler.pending_count() != 0:
            return False
        batches = tuple(self.warehouse_domain.state.item_batches.values())
        if batches and not all(batch.state == "completed" for batch in batches):
            return False
        return all(truck.state == "completed" for truck in self.warehouse_domain.state.trucks.values())
