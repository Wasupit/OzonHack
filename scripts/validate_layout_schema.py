"""Executable semantic validator for the canonical engineering layout schema."""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict, deque
from pathlib import Path
from typing import Any

import yaml


DEFAULT_ROOT = Path(__file__).resolve().parent.parent / "docs" / "layout_schema"


def _refs(value: object) -> tuple[str, ...]:
    if isinstance(value, list):
        return tuple(str(item) for item in value)
    if isinstance(value, str) and value:
        return (value,)
    return ()


def validate_layout_schema(json_path: Path, yaml_path: Path) -> dict[str, Any]:
    json_schema = json.loads(json_path.read_text(encoding="utf-8"))
    yaml_schema = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
    errors: list[dict[str, str]] = []
    warnings: list[dict[str, str]] = []

    def error(rule: str, message: str) -> None:
        errors.append({"rule": rule, "message": message})

    def warning(rule: str, message: str) -> None:
        warnings.append({"rule": rule, "message": message})

    if json_schema != yaml_schema:
        error("json_yaml_equivalence", "layout_schema.json and layout_schema.yaml differ")

    schema = json_schema
    collections = {
        "zones": ("zone_id", schema.get("zones", [])),
        "connections": ("connection_id", schema.get("connections", [])),
        "equipment": ("equipment_id", schema.get("equipment", [])),
        "buffers": ("buffer_id", schema.get("buffers", [])),
        "corridors": ("corridor_id", schema.get("corridors", [])),
        "gates": ("gate_id", schema.get("gates", [])),
        "destination_groups": ("group_id", schema.get("destination_groups", [])),
    }
    ids: dict[str, set[str]] = {}
    for name, (id_field, rows) in collections.items():
        values = [str(row.get(id_field, "")) for row in rows]
        ids[name] = set(values)
        duplicates = sorted(value for value, count in Counter(values).items() if not value or count > 1)
        if duplicates:
            error("unique_ids", f"{name} has empty or duplicate IDs: {duplicates}")

    zones = {row["zone_id"]: row for row in schema.get("zones", [])}
    equipment = {row["equipment_id"]: row for row in schema.get("equipment", [])}
    buffers = {row["buffer_id"]: row for row in schema.get("buffers", [])}
    connections = {row["connection_id"]: row for row in schema.get("connections", [])}

    for zone_id, zone in zones.items():
        coordinates = zone.get("coordinates", {})
        values = tuple(coordinates.get(key) for key in ("logical_x", "logical_y", "logical_width", "logical_height"))
        if not all(isinstance(value, (int, float)) for value in values):
            error("zone_coordinates", f"{zone_id} has incomplete normalized coordinates")
            continue
        x, y, width, height = values
        if x < 0 or y < 0 or width <= 0 or height <= 0 or x + width > 1 or y + height > 1:
            error("zone_coordinates", f"{zone_id} coordinates are outside normalized bounds")
        for adjacent in zone.get("adjacent_zones", []):
            if adjacent not in zones:
                error("zone_adjacency", f"{zone_id} references missing adjacent zone {adjacent}")
        for equipment_id in zone.get("equipment", []):
            if equipment_id not in equipment:
                error("zone_equipment", f"{zone_id} references missing equipment {equipment_id}")
            elif zone_id not in _refs(equipment[equipment_id].get("zone_refs")):
                error("zone_equipment", f"{equipment_id} does not reference declaring zone {zone_id}")
        for buffer_id in zone.get("buffers", []):
            if buffer_id not in buffers:
                error("zone_buffer", f"{zone_id} references missing buffer {buffer_id}")
                continue
            model = buffers[buffer_id]
            endpoints = {*_refs(model.get("producer_zone")), *_refs(model.get("consumer_zone"))}
            if zone_id not in endpoints:
                error("zone_buffer", f"{buffer_id} does not reference declaring zone {zone_id}")

    for equipment_id, item in equipment.items():
        refs = _refs(item.get("zone_refs"))
        if not refs:
            error("equipment_zone", f"{equipment_id} has no assigned zone")
        for zone_id in refs:
            if zone_id not in zones:
                error("equipment_zone", f"{equipment_id} references missing zone {zone_id}")

    for buffer_id, buffer in buffers.items():
        for field in ("producer_zone", "consumer_zone"):
            value = buffer.get(field)
            if isinstance(value, str) and "," in value:
                error("structured_buffer_refs", f"{buffer_id}.{field} is a comma-separated string")
            refs = _refs(value)
            if not refs:
                error("buffer_endpoint", f"{buffer_id} has no {field}")
            for zone_id in refs:
                if zone_id != "external_boundary" and zone_id not in zones:
                    error("buffer_endpoint", f"{buffer_id}.{field} references missing zone {zone_id}")
        if not buffer.get("capacity_reference"):
            error("buffer_capacity", f"{buffer_id} has no capacity reference")

    directed: dict[str, set[str]] = defaultdict(set)
    combined: dict[str, set[str]] = defaultdict(set)
    for connection_id, connection in connections.items():
        source = connection.get("from_zone")
        target = connection.get("to_zone")
        if source not in zones or target not in zones:
            error("connection_endpoint", f"{connection_id} has missing endpoint {source}->{target}")
            continue
        directed[source].add(target)
        combined[source].add(target)
        combined[target].add(source)
        if target not in zone_id_set(zone=zones[source], field="adjacent_zones") and source not in zone_id_set(zone=zones[target], field="adjacent_zones"):
            error("connection_adjacency", f"{connection_id} is omitted from both endpoint adjacency lists")

    for zone_id, zone in zones.items():
        for adjacent in zone.get("adjacent_zones", []):
            if adjacent in zones:
                combined[zone_id].add(adjacent)
                combined[adjacent].add(zone_id)
                if zone_id not in zones[adjacent].get("adjacent_zones", []):
                    warning("asymmetric_adjacency", f"{zone_id}->{adjacent} is not symmetric")

    for corridor in schema.get("corridors", []):
        refs = _refs(corridor.get("zone_refs"))
        for zone_id in refs:
            if zone_id not in zones:
                error("corridor_zone", f"{corridor['corridor_id']} references missing zone {zone_id}")
        for left, right in zip(refs, refs[1:]):
            if left in zones and right in zones:
                combined[left].add(right)
                combined[right].add(left)

    isolated = sorted(zone_id for zone_id in zones if not combined[zone_id])
    if isolated:
        error("isolated_zone", f"isolated zones: {isolated}")
    if zones:
        start = next(iter(zones))
        reached = {start}
        queue = deque([start])
        while queue:
            current = queue.popleft()
            for neighbor in combined[current] - reached:
                reached.add(neighbor)
                queue.append(neighbor)
        if reached != set(zones):
            error("graph_connectivity", f"combined graph does not reach: {sorted(set(zones) - reached)}")

    if not _has_directed_path(directed, "Z-IB", "Z-TL"):
        error("main_path", "no directed main path from Z-IB to Z-TL")

    rules = schema.get("validation_rules", {})
    missing_required = sorted(set(rules.get("must_include_connections", [])) - set(connections))
    if missing_required:
        error("required_connections", f"missing required connections: {missing_required}")
    edge_pairs = {(row.get("from_zone"), row.get("to_zone")) for row in schema.get("connections", [])}
    forbidden_present = []
    for edge in rules.get("forbidden_direct_edges", []):
        source, target = edge.split("->", 1)
        if (source, target) in edge_pairs:
            forbidden_present.append(edge)
    if forbidden_present:
        error("forbidden_edges", f"forbidden edges present: {forbidden_present}")

    gates = schema.get("gates", [])
    group_counts = Counter(gate.get("gate_group") for gate in gates)
    if len(gates) != 24 or set(group_counts.values()) != {6} or len(group_counts) != 4:
        error("gate_structure", f"expected four groups of six gates, got {dict(group_counts)}")
    for gate in gates:
        if gate.get("gate_group") not in zones:
            error("gate_group", f"{gate['gate_id']} references missing group {gate.get('gate_group')}")
        if gate.get("staging_buffer") not in buffers:
            error("gate_buffer", f"{gate['gate_id']} references missing buffer {gate.get('staging_buffer')}")

    destinations = schema.get("destination_groups", [])
    destination_total = sum(int(group.get("destination_count", 0)) for group in destinations)
    destination_share = sum(float(group.get("volume_share", 0.0)) for group in destinations)
    if destination_total != 400:
        error("destination_total", f"destination groups total {destination_total}, expected 400")
    if abs(destination_share - 1.0) > 1e-9:
        error("destination_share", f"destination volume shares total {destination_share}, expected 1.0")

    expected_official = {
        "items_per_hour": 100000,
        "items_per_kty": 27,
        "kty_per_pallet": 20,
        "destination_count": 400,
        "outbound_gate_count": 24,
        "kty_pallets_per_truck": 16,
        "truck_cycle_hours": 2,
    }
    official = schema.get("official_constraints", {})
    for key, expected in expected_official.items():
        if official.get(key) != expected:
            error("official_constraint", f"{key}={official.get(key)!r}, expected {expected!r}")

    return {
        "status": "passed" if not errors else "failed",
        "schema_version": schema.get("schema_version"),
        "layout_id": schema.get("layout_id"),
        "counts": {name: len(rows) for name, (_id_field, rows) in collections.items()},
        "destination_total": destination_total,
        "destination_share": destination_share,
        "gate_group_counts": dict(sorted(group_counts.items())),
        "json_yaml_equivalent": json_schema == yaml_schema,
        "errors": errors,
        "warnings": warnings,
    }


def zone_id_set(*, zone: dict[str, Any], field: str) -> set[str]:
    return {str(value) for value in zone.get(field, [])}


def _has_directed_path(graph: dict[str, set[str]], start: str, target: str) -> bool:
    queue = deque([start])
    reached = {start}
    while queue:
        current = queue.popleft()
        if current == target:
            return True
        for neighbor in graph[current] - reached:
            reached.add(neighbor)
            queue.append(neighbor)
    return False


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path, default=DEFAULT_ROOT / "layout_schema.json")
    parser.add_argument("--yaml", type=Path, default=DEFAULT_ROOT / "layout_schema.yaml")
    arguments = parser.parse_args()
    report = validate_layout_schema(arguments.json, arguments.yaml)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if report["status"] == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
