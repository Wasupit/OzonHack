"""Queue registry owned by the simulation state."""

from __future__ import annotations

from runtime.contracts.errors import InvariantViolation
from runtime.queues.simulation_queue import SimulationQueue


class QueueRegistry:
    """Single owner for reusable runtime queues."""

    def __init__(self) -> None:
        self._queues: dict[str, SimulationQueue[object]] = {}

    def register(self, queue: SimulationQueue[object]) -> None:
        if queue.queue_id in self._queues:
            raise InvariantViolation(f"duplicate queue id: {queue.queue_id}")
        self._queues[queue.queue_id] = queue

    def get(self, queue_id: str) -> SimulationQueue[object]:
        try:
            return self._queues[queue_id]
        except KeyError as exc:
            raise InvariantViolation(f"queue not found: {queue_id}") from exc

    def exists(self, queue_id: str) -> bool:
        return queue_id in self._queues

    def queues(self) -> tuple[SimulationQueue[object], ...]:
        return tuple(self._queues.values())

    def clear(self) -> None:
        self._queues.clear()
