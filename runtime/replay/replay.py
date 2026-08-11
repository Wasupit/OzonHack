"""Replay helpers for deterministic runtime validation."""

from __future__ import annotations

from dataclasses import dataclass

from runtime.snapshots import RuntimeSnapshot


@dataclass(frozen=True, slots=True)
class ReplayTrace:
    events: tuple[tuple[float, str, str, int], ...]


class ReplayRuntime:
    """Owns event replay and trace comparison."""

    def __init__(self) -> None:
        self.replay_count = 0

    def replay(self, runtime: object, snapshot: RuntimeSnapshot, *, event_limit: int | None = None) -> ReplayTrace:
        runtime.restore_snapshot(snapshot)
        events = runtime.run_event_limit(event_limit) if event_limit is not None else runtime.run()
        self.replay_count += 1
        runtime.state.statistics.replays_executed += 1
        runtime.metrics.increment("replay_count")
        return ReplayTrace(tuple((event.scheduled_time, event.event_id, event.event_type, event.sequence_id) for event in events))

    def compare(self, left: ReplayTrace, right: ReplayTrace) -> bool:
        return left == right
