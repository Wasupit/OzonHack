"""Warehouse domain events built on BaseEvent."""

from __future__ import annotations

from typing import Any, Mapping

from runtime.events import BaseEvent


class WarehouseEvent(BaseEvent):
    """Base class for concrete warehouse events."""

    EVENT_TYPE = "WarehouseEvent"

    def __init__(
        self,
        scheduled_time: float,
        *,
        event_id: str = "",
        event_type: str | None = None,
        priority: int = 50,
        sequence_id: int = -1,
        source: str = "warehouse_domain",
        parent_event: str | None = None,
        entity_refs: tuple[str, ...] = (),
        resource_refs: tuple[str, ...] = (),
        payload: Mapping[str, Any] | None = None,
        metadata: Mapping[str, Any] | None = None,
        creation_time: float = 0.0,
    ) -> None:
        super().__init__(
            event_id=event_id,
            event_type=event_type or self.EVENT_TYPE,
            scheduled_time=scheduled_time,
            priority=priority,
            sequence_id=sequence_id,
            source=source,
            parent_event=parent_event,
            entity_refs=entity_refs,
            resource_refs=resource_refs,
            payload=payload or {},
            metadata=metadata or {},
            creation_time=creation_time,
        )


class InboundBatchArrived(WarehouseEvent):
    EVENT_TYPE = "InboundBatchArrived"


class InboundPalletArrived(WarehouseEvent):
    EVENT_TYPE = "InboundPalletArrived"


class PalletOpened(WarehouseEvent):
    EVENT_TYPE = "PalletOpened"


class KTYOpened(WarehouseEvent):
    EVENT_TYPE = "KTYOpened"


class ItemsExtracted(WarehouseEvent):
    EVENT_TYPE = "ItemsExtracted"


class BarcodeRead(WarehouseEvent):
    EVENT_TYPE = "BarcodeRead"


class BarcodeFailed(WarehouseEvent):
    EVENT_TYPE = "BarcodeFailed"


class NonsortDetected(WarehouseEvent):
    EVENT_TYPE = "NonsortDetected"


class SorterReserved(WarehouseEvent):
    EVENT_TYPE = "SorterReserved"


class SortingCompleted(WarehouseEvent):
    EVENT_TYPE = "SortingCompleted"


class ItemAssigned(WarehouseEvent):
    EVENT_TYPE = "ItemAssigned"


class KTYFilled(WarehouseEvent):
    EVENT_TYPE = "KTYFilled"


class KTYFillTimeout(WarehouseEvent):
    EVENT_TYPE = "KTYFillTimeout"


class KTYCompleted(WarehouseEvent):
    EVENT_TYPE = "KTYCompleted"


class KTYSealed(WarehouseEvent):
    EVENT_TYPE = "KTYSealed"


class PalletCreated(WarehouseEvent):
    EVENT_TYPE = "PalletCreated"


class TruckAssigned(WarehouseEvent):
    EVENT_TYPE = "TruckAssigned"


class TruckLoaded(WarehouseEvent):
    EVENT_TYPE = "TruckLoaded"


class TruckDeparted(WarehouseEvent):
    EVENT_TYPE = "TruckDeparted"


class WasteGenerated(WarehouseEvent):
    EVENT_TYPE = "WasteGenerated"


class WasteRemoved(WarehouseEvent):
    EVENT_TYPE = "WasteRemoved"


class NewKTYCreated(WarehouseEvent):
    EVENT_TYPE = "NewKTYCreated"


class ReusableKTYAccepted(WarehouseEvent):
    EVENT_TYPE = "ReusableKTYAccepted"
