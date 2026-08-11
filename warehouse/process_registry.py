"""Warehouse process registration."""

from __future__ import annotations

from typing import TYPE_CHECKING

from runtime import BaseEvent, SimulationRuntime

if TYPE_CHECKING:
    from warehouse.domain import WarehouseDomain


class WarehouseProcessRegistry:
    """Registers independent warehouse process handlers."""

    def __init__(self, domain: WarehouseDomain) -> None:
        self.domain = domain
        self._processes: list[object] = []

    def add(self, process: object) -> None:
        self._processes.append(process)
        process.register(self.domain.runtime)

    def register_handler(self, event_type: str, handler: object) -> None:
        self.domain.runtime.register_event_handler(event_type, handler)

    @property
    def processes(self) -> tuple[object, ...]:
        return tuple(self._processes)

    def finalize_pending(self) -> int:
        """Schedule deterministic end-of-horizon output from process-owned accumulators."""

        events: list[BaseEvent] = []
        for process in self._processes:
            finalize = getattr(process, "finalize_pending", None)
            if callable(finalize):
                events.extend(finalize())
        for event in events:
            self.domain.runtime.schedule_event(event)
        return len(events)


class WarehouseProcess:
    """Base class for independent warehouse processes."""

    def __init__(self, domain: WarehouseDomain) -> None:
        self.domain = domain

    def register(self, runtime: SimulationRuntime) -> None:
        raise NotImplementedError

    def _now(self) -> float:
        return self.domain.runtime.clock.current_time

    def _resource_ref(self, resource_type: str) -> tuple[str, ...]:
        for resource in self.domain.runtime.resources.resources():
            if resource.resource_type == resource_type:
                return (resource.resource_id,)
        return ()

    def _parent(self, event: BaseEvent) -> str:
        return event.event_id
