"""Structured log entries generated from runtime signals."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Mapping

from runtime.contracts.types import Time
from runtime.events import RuntimeSignal


@dataclass(frozen=True, slots=True)
class StructuredLogEntry:
    simulation_time: Time
    action: str
    event_id: str | None = None
    event_type: str | None = None
    entity: str | None = None
    resource: str | None = None
    queue: str | None = None
    result: str = "ok"
    duration: float = 0.0
    metadata: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        object.__setattr__(self, "metadata", MappingProxyType(dict(self.metadata)))


class RuntimeLogger:
    """In-memory structured logger with deterministic ordering."""

    def __init__(self) -> None:
        self.entries: list[StructuredLogEntry] = []

    def log(self, entry: StructuredLogEntry) -> None:
        self.entries.append(entry)

    def handle_signal(self, signal: RuntimeSignal) -> None:
        self.log(
            StructuredLogEntry(
                simulation_time=signal.simulation_time,
                action=signal.signal_type,
                event_id=signal.payload.get("event_id"),
                event_type=signal.payload.get("event_type"),
                result="failed" if signal.signal_type == "event_failed" else "ok",
                metadata=signal.payload,
            )
        )
