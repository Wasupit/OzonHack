"""JSON-safe serialization helpers for runtime result objects."""

from __future__ import annotations

from dataclasses import asdict, is_dataclass
from enum import Enum
from types import MappingProxyType
from typing import Any, Mapping


def to_plain(value: Any) -> Any:
    """Convert immutable runtime objects into JSON-safe Python structures."""

    if hasattr(value, "to_dict") and callable(value.to_dict):
        return to_plain(value.to_dict())
    if isinstance(value, Enum):
        return value.value
    if isinstance(value, Mapping | MappingProxyType):
        return {str(key): to_plain(item) for key, item in value.items()}
    if isinstance(value, tuple | list | set):
        return [to_plain(item) for item in value]
    if is_dataclass(value):
        return to_plain(asdict(value))
    return value
