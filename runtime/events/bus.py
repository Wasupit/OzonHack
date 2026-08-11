"""Internal runtime event bus for observers."""

from __future__ import annotations

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Any, Callable, Mapping

from runtime.contracts.types import Time


@dataclass(frozen=True, slots=True)
class RuntimeSignal:
    signal_type: str
    simulation_time: Time
    payload: Mapping[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.signal_type:
            raise ValueError("signal_type is required")
        object.__setattr__(self, "payload", MappingProxyType(dict(self.payload)))


RuntimeObserver = Callable[[RuntimeSignal], None]


class RuntimeEventBus:
    """Synchronous deterministic observer bus."""

    def __init__(self) -> None:
        self._observers: dict[str, list[RuntimeObserver]] = {}

    def subscribe(self, signal_type: str, observer: RuntimeObserver) -> None:
        self._observers.setdefault(signal_type, []).append(observer)

    def publish(self, signal: RuntimeSignal) -> None:
        for observer in self._observers.get(signal.signal_type, ()):
            observer(signal)
        for observer in self._observers.get("*", ()):
            observer(signal)
