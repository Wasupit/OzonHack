"""Reproducible random stream registry."""

from __future__ import annotations

import hashlib
import random
from typing import Any, Sequence


class SimulationRandom:
    """Owns every pseudo-random generator used by the runtime."""

    DEFAULT_STREAMS = ("global", "entity", "resource", "event", "scenario", "optimization")

    def __init__(self, seed: int = 0, stream_names: Sequence[str] | None = None) -> None:
        self.seed = seed
        self._streams: dict[str, random.Random] = {}
        for stream_name in stream_names or self.DEFAULT_STREAMS:
            self.register_stream(stream_name)

    def register_stream(self, stream_name: str) -> None:
        if not stream_name:
            raise ValueError("stream_name is required")
        if stream_name in self._streams:
            return
        self._streams[stream_name] = random.Random(self._derive_seed(stream_name))

    def stream(self, stream_name: str = "global") -> random.Random:
        if stream_name not in self._streams:
            self.register_stream(stream_name)
        return self._streams[stream_name]

    def random(self, stream_name: str = "global") -> float:
        return self.stream(stream_name).random()

    def uniform(self, a: float, b: float, stream_name: str = "global") -> float:
        return self.stream(stream_name).uniform(a, b)

    def randint(self, a: int, b: int, stream_name: str = "global") -> int:
        return self.stream(stream_name).randint(a, b)

    def choice(self, values: Sequence[Any], stream_name: str = "global") -> Any:
        return self.stream(stream_name).choice(values)

    def get_state(self) -> dict[str, object]:
        return {
            "seed": self.seed,
            "streams": {name: generator.getstate() for name, generator in self._streams.items()},
        }

    def set_state(self, state: dict[str, object]) -> None:
        self.seed = int(state["seed"])
        self._streams.clear()
        streams = state["streams"]
        if not isinstance(streams, dict):
            raise ValueError("random state streams must be a dict")
        for name, generator_state in streams.items():
            generator = random.Random()
            generator.setstate(generator_state)
            self._streams[str(name)] = generator

    def _derive_seed(self, stream_name: str) -> int:
        digest = hashlib.sha256(f"{self.seed}:{stream_name}".encode("utf-8")).digest()
        return int.from_bytes(digest[:8], "big", signed=False)
