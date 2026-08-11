"""Warehouse domain lifecycle states."""

from enum import StrEnum


class ItemState(StrEnum):
    CREATED = "created"
    SCANNED = "scanned"
    SORTABLE = "sortable"
    ASSIGNED = "assigned"
    SORTED = "sorted"
    PACKED = "packed"
    EXCEPTION = "exception"
    COMPLETED = "completed"


class KTYState(StrEnum):
    CREATED = "created"
    OPENED = "opened"
    EMPTY = "empty"
    FILLING = "filling"
    FULL = "full"
    PARTIAL = "partial"
    SEALED = "sealed"
    LOADED = "loaded"
    COMPLETED = "completed"


class PalletState(StrEnum):
    CREATED = "created"
    RECEIVING = "receiving"
    OPENED = "opened"
    EMPTY = "empty"
    LOADED = "loaded"
    TRUCK = "truck"
    COMPLETED = "completed"


class TruckState(StrEnum):
    SCHEDULED = "scheduled"
    ARRIVED = "arrived"
    LOADING = "loading"
    LOADED = "loaded"
    DEPARTED = "departed"
    COMPLETED = "completed"
