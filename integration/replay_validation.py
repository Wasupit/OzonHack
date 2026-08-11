"""Deterministic replay validation for the integrated baseline."""

from __future__ import annotations

from dataclasses import dataclass

from integration.bootstrap import SimulationBootstrap
from integration.engine import SimulationRunResult
from integration.validation import ExecutionValidation


@dataclass(frozen=True, slots=True)
class ReplayValidationResult:
    matching: bool
    left: SimulationRunResult
    right: SimulationRunResult


class ReplayValidationRuntime:
    """Validates that the same snapshot and seed produce the same timeline."""

    def __init__(self, bootstrap: SimulationBootstrap | None = None) -> None:
        self.bootstrap = bootstrap or SimulationBootstrap()
        self.validation = ExecutionValidation()

    def validate(self, *, max_events: int = 10000) -> ReplayValidationResult:
        left_engine = self.bootstrap.build()
        snapshot = left_engine.runtime.create_snapshot()
        left = left_engine.run(max_events=max_events)

        right_engine = self.bootstrap.build()
        right_engine.runtime.restore_snapshot(snapshot)
        right_engine.timeline.clear()
        right_engine.health_monitor.reset()
        right_engine.livelock_detector.reset()
        right = right_engine.run(max_events=max_events)

        self.validation.validate_replay_trace(left.timeline_signatures, right.timeline_signatures)
        return ReplayValidationResult(True, left, right)
