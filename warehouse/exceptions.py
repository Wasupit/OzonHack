"""Warehouse exception runtime."""

from __future__ import annotations

from enum import StrEnum

from runtime import SimulationRuntime
from warehouse.configuration import WarehouseConfiguration


class ExceptionDecision(StrEnum):
    SORTABLE = "sortable"
    BARCODE_FAILURE = "barcode_failure"
    NONSORT = "nonsort"
    DAMAGED = "damaged"


class WarehouseExceptionRuntime:
    """Owns barcode, nonsort, damaged and manual exception state."""

    def __init__(self, configuration: WarehouseConfiguration, runtime: SimulationRuntime) -> None:
        self.configuration = configuration
        self.runtime = runtime
        self.exceptions: list[tuple[str, ExceptionDecision]] = []

    def classify_batch(self, batch_id: str) -> ExceptionDecision:
        stream = "event"
        if self.runtime.random.random(stream) < self.configuration.barcode_failure_probability:
            return self._record(batch_id, ExceptionDecision.BARCODE_FAILURE)
        if self.runtime.random.random(stream) < self.configuration.nonsort_probability:
            return self._record(batch_id, ExceptionDecision.NONSORT)
        if self.runtime.random.random(stream) < self.configuration.damaged_goods_probability:
            return self._record(batch_id, ExceptionDecision.DAMAGED)
        return ExceptionDecision.SORTABLE

    def _record(self, batch_id: str, decision: ExceptionDecision) -> ExceptionDecision:
        self.exceptions.append((batch_id, decision))
        return decision
