"""Deterministic virtual-time clock."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from runtime.contracts.errors import InvariantViolation
from runtime.contracts.types import Time


class ClockRunMode(StrEnum):
    IDLE = "idle"
    RUNNING = "running"
    PAUSED = "paused"


@dataclass(slots=True)
class SimulationClock:
    """Virtual clock advanced only by scheduled events."""

    current_time: Time = 0.0
    event_counter: int = 0
    _mode: ClockRunMode = ClockRunMode.IDLE
    _run_until_time: Time | None = None
    _event_limit: int | None = None

    def reset(self) -> None:
        self.current_time = 0.0
        self.event_counter = 0
        self._mode = ClockRunMode.IDLE
        self._run_until_time = None
        self._event_limit = None

    def pause(self) -> None:
        if self._mode == ClockRunMode.RUNNING:
            self._mode = ClockRunMode.PAUSED

    def resume(self) -> None:
        if self._mode == ClockRunMode.PAUSED:
            self._mode = ClockRunMode.RUNNING

    def step(self) -> None:
        self._mode = ClockRunMode.RUNNING
        self._event_limit = self.event_counter + 1

    def run(self) -> None:
        self._mode = ClockRunMode.RUNNING
        self._run_until_time = None
        self._event_limit = None

    def run_until(self, target_time: Time) -> None:
        if target_time < self.current_time:
            raise InvariantViolation("run_until target cannot be earlier than current_time")
        self._mode = ClockRunMode.RUNNING
        self._run_until_time = target_time
        self._event_limit = None

    def run_duration(self, duration: Time) -> None:
        if duration < 0:
            raise InvariantViolation("run_duration cannot be negative")
        self.run_until(self.current_time + duration)

    def run_event_limit(self, event_limit: int) -> None:
        if event_limit < 0:
            raise InvariantViolation("event_limit cannot be negative")
        self._mode = ClockRunMode.RUNNING
        self._event_limit = self.event_counter + event_limit
        self._run_until_time = None

    @property
    def is_running(self) -> bool:
        return self._mode == ClockRunMode.RUNNING

    @property
    def is_paused(self) -> bool:
        return self._mode == ClockRunMode.PAUSED

    def can_execute_next(self, next_time: Time | None) -> bool:
        if not self.is_running or next_time is None:
            return False
        if self._run_until_time is not None and next_time > self._run_until_time:
            return False
        if self._event_limit is not None and self.event_counter >= self._event_limit:
            return False
        return True

    def advance_to(self, next_time: Time) -> None:
        if next_time < self.current_time:
            raise InvariantViolation("clock cannot move backwards")
        self.current_time = next_time

    def record_event_executed(self) -> None:
        self.event_counter += 1

    def stop(self) -> None:
        self._mode = ClockRunMode.IDLE
        self._run_until_time = None
        self._event_limit = None
