"""Operational process service contracts."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum

from warehouse.operational.service_time import TimeDistributionSpec


class OperationType(StrEnum):
    INBOUND = "inbound"
    PALLET_OPENING = "pallet_opening"
    KTY_OPENING = "kty_opening"
    EXTRACTION = "extraction"
    IDENTIFICATION = "identification"
    SORTING = "sorting"
    PACKING = "packing"
    COMPACTION = "compaction"
    CLOSING = "closing"
    PALLETIZATION = "palletization"
    TRUCK_LOADING = "truck_loading"
    WASTE_REMOVAL = "waste_removal"
    NEW_KTY_FORMING = "new_kty_forming"
    REUSABLE_KTY_VALIDATION = "reusable_kty_validation"
    EXCEPTION_HANDLING = "exception_handling"


@dataclass(frozen=True, slots=True)
class OperationServiceContract:
    operation_type: OperationType
    resource_types: tuple[str, ...]
    queue_id: str
    service_time: TimeDistributionSpec
    travel_time: TimeDistributionSpec
    minimum_time: float
    maximum_time: float
    sampling_policy: str
    queue_capacity: int | None = None
    queue_policy: str = "fifo"
    retry_policy: str = "fixed_delay"
    blocking_policy: str = "retry"
    reservation_policy: str = "first_available"
    release_policy: str = "release_on_completion"
    failure_policy: str = "deterministic_hook"
    recovery_policy: str = "repair_then_idle"
    failure_hooks: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(self, "resource_types", tuple(self.resource_types))
        object.__setattr__(self, "failure_hooks", tuple(self.failure_hooks))
        if self.minimum_time < 0 or self.maximum_time < 0:
            raise ValueError("operation contract time bounds must be non-negative")
        if self.maximum_time and self.maximum_time < self.minimum_time:
            raise ValueError("operation contract maximum_time must be >= minimum_time")
