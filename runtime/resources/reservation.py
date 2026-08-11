"""Reservation runtime for finite resources."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from enum import StrEnum

from runtime.contracts.errors import InvariantViolation
from runtime.contracts.types import Time
from runtime.resources.registry import ResourceRegistry
from runtime.resources.resource import ResourceState


class ReservationState(StrEnum):
    GRANTED = "granted"
    BUSY = "busy"
    RELEASED = "released"


@dataclass(frozen=True, slots=True)
class Reservation:
    reservation_id: str
    resource_id: str
    amount: int
    owner_event_id: str
    entity_refs: tuple[str, ...] = field(default_factory=tuple)
    created_time: Time = 0.0
    state: ReservationState = ReservationState.GRANTED

    def __post_init__(self) -> None:
        if not self.reservation_id:
            raise ValueError("reservation_id is required")
        if self.amount <= 0:
            raise ValueError("reservation amount must be positive")
        object.__setattr__(self, "entity_refs", tuple(self.entity_refs))


class ReservationRuntime:
    """Grants and releases resource reservations through ResourceRegistry."""

    def __init__(self, resources: ResourceRegistry) -> None:
        self._resources = resources
        self._reservations: dict[str, Reservation] = {}
        self._next_reservation_id = 0

    def request(
        self,
        resource_id: str,
        *,
        amount: int = 1,
        owner_event_id: str,
        entity_refs: tuple[str, ...] = (),
        current_time: Time = 0.0,
    ) -> Reservation:
        resource = self._resources.get(resource_id)
        if amount <= 0:
            raise InvariantViolation("reservation amount must be positive")
        if resource.available_capacity < amount:
            raise InvariantViolation(f"resource capacity unavailable: {resource_id}")
        reservation_id = f"reservation-{self._next_reservation_id:012d}"
        self._next_reservation_id += 1
        reservation = Reservation(
            reservation_id=reservation_id,
            resource_id=resource_id,
            amount=amount,
            owner_event_id=owner_event_id,
            entity_refs=entity_refs,
            created_time=current_time,
        )
        self._reservations[reservation_id] = reservation
        occupied = resource.occupied_capacity + amount
        self._resources.set_occupied_capacity(resource_id, occupied)
        self._resources.transition(resource_id, ResourceState.RESERVED)
        return reservation

    def start(self, reservation_id: str) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.state != ReservationState.GRANTED:
            raise InvariantViolation("only granted reservations can become busy")
        updated = replace(reservation, state=ReservationState.BUSY)
        self._reservations[reservation_id] = updated
        self._resources.transition(reservation.resource_id, ResourceState.BUSY)
        return updated

    def release(self, reservation_id: str) -> Reservation:
        reservation = self.get(reservation_id)
        if reservation.state == ReservationState.RELEASED:
            raise InvariantViolation(f"reservation already released: {reservation_id}")
        resource = self._resources.get(reservation.resource_id)
        occupied = resource.occupied_capacity - reservation.amount
        if occupied < 0:
            raise InvariantViolation("reservation release would make occupied capacity negative")
        updated = replace(reservation, state=ReservationState.RELEASED)
        self._reservations[reservation_id] = updated
        self._resources.set_occupied_capacity(reservation.resource_id, occupied)
        if occupied == 0 and self._resources.get(reservation.resource_id).state not in {
            ResourceState.FAILED,
            ResourceState.REPAIR,
        }:
            self._resources.transition(reservation.resource_id, ResourceState.IDLE)
        return updated

    def get(self, reservation_id: str) -> Reservation:
        try:
            return self._reservations[reservation_id]
        except KeyError as exc:
            raise InvariantViolation(f"reservation not found: {reservation_id}") from exc

    def active_reservations(self) -> tuple[Reservation, ...]:
        return tuple(r for r in self._reservations.values() if r.state != ReservationState.RELEASED)

    def all_reservations(self) -> tuple[Reservation, ...]:
        return tuple(self._reservations.values())

    def clear(self) -> None:
        self._reservations.clear()
        self._next_reservation_id = 0
