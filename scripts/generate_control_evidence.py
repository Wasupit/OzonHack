"""Generate final causal-control and verified-flow evidence."""

from __future__ import annotations

import json
import platform
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from integration.bootstrap import SimulationBootstrap
from runtime import SimulationRuntime
from warehouse import InboundBatchArrived, ItemAssigned, SortingCompleted, WarehouseConfiguration, WarehouseDomain
from warehouse.buffers import WarehouseBufferName
from warehouse.lifecycle import ItemState


OUTPUT = ROOT / "artifacts" / "final_submission" / "control_causality_evidence.json"


def run_case(name: str, overrides: dict[str, object] | None = None) -> dict[str, object]:
    engine = SimulationBootstrap(
        inbound_pallets=1,
        seed=20260707,
        configuration_overrides=overrides,
    ).build()
    started = time.perf_counter()
    result = engine.run(max_events=30000)
    wall_seconds = time.perf_counter() - started
    kpis = result.report.analytics["kpis"]
    gates = {
        resource_id: statistics
        for resource_id, statistics in engine.warehouse_domain.operational.statistics_snapshot().items()
        if resource_id.startswith("gate-") and int(statistics["execution_count"]) > 0
    }
    return {
        "case": name,
        "completed": result.completed,
        "validation_status": result.report.validation_status,
        "events_executed": result.report.events_executed,
        "virtual_time_hours": result.report.virtual_time,
        "wall_time_seconds": wall_seconds,
        "items_created": result.report.flow["items_created"],
        "items_completed": result.report.flow["items_completed"],
        "normal_completed_items_kpi": kpis["completed_items"]["entire_simulation"]["value"],
        "exception_completed_items_kpi": kpis["exception_items_completed"]["entire_simulation"]["value"],
        "trucks_completed": result.report.flow["trucks_completed"],
        "used_gate_busy_times_hours": [
            float(statistics["busy_time"]) for statistics in gates.values()
        ],
    }


def inbound_spacing(rate: float) -> float:
    configuration = WarehouseConfiguration.from_overrides(
        {
            "operational_enabled": False,
            "items_per_hour": rate,
        }
    )
    domain = WarehouseDomain(SimulationRuntime(seed=1), configuration)
    domain.initialize_static_domain()
    domain.register_mandatory_processes()
    domain.runtime.schedule_event(InboundBatchArrived(0.0, payload={"pallet_count": 2}))
    domain.runtime.run_event_limit(1)
    times = [
        event.scheduled_time
        for event in domain.runtime.scheduler.pending_events()
        if event.event_type == "InboundPalletArrived"
    ]
    return float(times[1] - times[0])


def sorting_duration(capacity: float) -> float:
    configuration = WarehouseConfiguration.from_overrides(
        {
            "sorter_capacity_items_per_hour": capacity,
            "conveyor_travel_time_hours": 0.0,
        }
    )
    domain = WarehouseDomain(SimulationRuntime(seed=2), configuration)
    domain.initialize_static_domain()
    domain.register_mandatory_processes()
    batch = domain.state.add_batch(domain.entity_factory.create_item_batch(27))
    domain.state.update_batch_state(batch.batch_id, ItemState.ASSIGNED.value)
    domain.state.update_batch_attributes(
        batch.batch_id,
        sorted_quantity=0,
        packed_quantity=0,
        sealed_quantity=0,
    )
    domain.runtime.schedule_event(
        ItemAssigned(
            0.0,
            entity_refs=(batch.batch_id,),
            payload={
                "batch_id": batch.batch_id,
                "destination_id": "destination-test",
                "route_id": "route-test",
                "quantity": 27,
            },
        )
    )
    domain.runtime.run_event_limit(3)
    return float(next(iter(domain.operational.contexts.values())).service_time)


def accumulation_probe() -> dict[str, object]:
    configuration = WarehouseConfiguration.from_overrides({"operational_enabled": False})
    domain = WarehouseDomain(SimulationRuntime(seed=3), configuration)
    domain.initialize_static_domain()
    domain.register_mandatory_processes()
    batches = [
        domain.state.add_batch(domain.entity_factory.create_item_batch(quantity))
        for quantity in (10, 17)
    ]
    for batch in batches:
        domain.state.update_batch_state(batch.batch_id, ItemState.SORTED.value)
        domain.state.update_batch_attributes(
            batch.batch_id,
            sorted_quantity=batch.quantity,
            packed_quantity=0,
            sealed_quantity=0,
        )
    kty = domain.state.add_entity(domain.entity_factory.create_new_kty())
    domain.flow.move_to_buffer(WarehouseBufferName.EMPTY_KTY, kty.entity_id, kty)
    for batch in batches:
        domain.runtime.schedule_event(
            SortingCompleted(
                0.0,
                entity_refs=(batch.batch_id,),
                payload={
                    "batch_id": batch.batch_id,
                    "destination_id": "destination-probe",
                    "route_id": "route-probe",
                    "quantity": batch.quantity,
                },
            )
        )
    domain.runtime.run_event_limit(2)
    updated = domain.state.ktys[kty.entity_id]
    return {
        "input_contributions": [
            {"batch_id": batch_id, "quantity": quantity}
            for batch_id, quantity in updated.attributes["contributions"]
        ],
        "output_kty_id": kty.entity_id,
        "destination_id": updated.attributes["destination_id"],
        "route_id": updated.attributes["route_id"],
        "fill_count": updated.attributes["fill_count"],
        "closure_reason": updated.attributes["closure_reason"],
        "conserved": sum(
            int(quantity) for _batch_id, quantity in updated.attributes["contributions"]
        )
        == int(updated.attributes["fill_count"]),
    }


def main() -> None:
    baseline = run_case("baseline_2h")
    shorter_cycle = run_case("truck_cycle_1_8h", {"truck_cycle_hours": 1.8})
    recovered_barcode = run_case(
        "barcode_failure_100pct_return_100pct",
        {
            "barcode_failure_probability": 1.0,
            "exception_return_probability": 1.0,
        },
    )
    evidence = {
        "status": "passed",
        "runtime": {
            "python": platform.python_version(),
            "platform": platform.platform(),
        },
        "demand_rate_control": {
            "80000_items_per_hour_second_pallet_spacing_hours": inbound_spacing(80000.0),
            "120000_items_per_hour_second_pallet_spacing_hours": inbound_spacing(120000.0),
            "causal": inbound_spacing(120000.0) < inbound_spacing(80000.0),
        },
        "sorter_capacity_control": {
            "5000_items_per_hour_service_hours_for_27_items": sorting_duration(5000.0),
            "20000_items_per_hour_service_hours_for_27_items": sorting_duration(20000.0),
            "causal": sorting_duration(20000.0) < sorting_duration(5000.0),
        },
        "truck_cycle_control": {
            "baseline": baseline,
            "shorter_cycle": shorter_cycle,
            "virtual_time_delta_hours": float(baseline["virtual_time_hours"])
            - float(shorter_cycle["virtual_time_hours"]),
            "causal": float(shorter_cycle["virtual_time_hours"])
            < float(baseline["virtual_time_hours"]),
        },
        "barcode_return_flow": {
            "result": recovered_barcode,
            "rejoins_sorter_and_outbound": (
                recovered_barcode["normal_completed_items_kpi"] == 540.0
                and recovered_barcode["exception_completed_items_kpi"] == 0.0
                and recovered_barcode["trucks_completed"] == 1
            ),
        },
        "destination_accumulation_probe": accumulation_probe(),
    }
    if not (
        evidence["demand_rate_control"]["causal"]
        and evidence["sorter_capacity_control"]["causal"]
        and evidence["truck_cycle_control"]["causal"]
        and evidence["barcode_return_flow"]["rejoins_sorter_and_outbound"]
        and evidence["destination_accumulation_probe"]["conserved"]
    ):
        evidence["status"] = "failed"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(evidence, indent=2, sort_keys=True), encoding="utf-8")
    if evidence["status"] != "passed":
        raise SystemExit("control evidence failed")
    print("ПРОЙДЕНО: подтверждена причинность управления спросом, сортировщиками, циклом ворот, возвратом после штрихкода и накоплением")


if __name__ == "__main__":
    main()
