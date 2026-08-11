"""Mandatory warehouse processes."""

from warehouse.processes.closing import ClosingProcess
from warehouse.processes.exception import ExceptionProcess
from warehouse.processes.extraction import ExtractionProcess
from warehouse.processes.identification import IdentificationProcess
from warehouse.processes.inbound import InboundProcess
from warehouse.processes.kty_opening import KTYOpeningProcess
from warehouse.processes.new_kty import NewKTYProcess
from warehouse.processes.outbound import OutboundProcess
from warehouse.processes.packing import PackingProcess
from warehouse.processes.pallet_opening import PalletOpeningProcess
from warehouse.processes.palletization import PalletizationProcess
from warehouse.processes.reusable_kty import ReusableKTYProcess
from warehouse.processes.sorting import SortingProcess
from warehouse.processes.waste import WasteProcess

__all__ = [
    "ClosingProcess",
    "ExceptionProcess",
    "ExtractionProcess",
    "IdentificationProcess",
    "InboundProcess",
    "KTYOpeningProcess",
    "NewKTYProcess",
    "OutboundProcess",
    "PackingProcess",
    "PalletOpeningProcess",
    "PalletizationProcess",
    "ReusableKTYProcess",
    "SortingProcess",
    "WasteProcess",
]
