"""Operational state snapshots for integrated replay and restore."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from warehouse.operational.context import OperationExecutionContext, OperationTimelineRecord


@dataclass(frozen=True, slots=True)
class OperationalRuntimeSnapshot:
    contexts: tuple[OperationExecutionContext, ...]
    resource_statistics: tuple[Any, ...]
    timeline_records: tuple[OperationTimelineRecord, ...]
    next_operation_id: int
    starvation_count: int
