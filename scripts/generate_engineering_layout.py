"""Validate and render the final dimensioned engineering block plan."""

from __future__ import annotations

import hashlib
import html
import json
import shutil
import sys
import textwrap
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from warehouse.configuration import WarehouseConfiguration


SOURCE = ROOT / "docs" / "layout_engineering" / "final_engineering_layout.json"
SVG_OUTPUT = ROOT / "docs" / "layout_engineering" / "FINAL_ENGINEERING_2D_PLAN.svg"
BROWSER_OUTPUT = ROOT / "frontend" / "final_engineering_2d_plan.svg"
EVIDENCE_OUTPUT = ROOT / "artifacts" / "final_submission" / "engineering_layout_validation.json"


def validate(plan: dict[str, object]) -> dict[str, object]:
    building = plan["building"]
    width = float(building["width"])
    height = float(building["height"])
    expected_area = width * height
    zones = tuple(plan["zones"])
    errors: list[str] = []

    zone_area = 0.0
    class_area: dict[str, float] = defaultdict(float)
    for zone in zones:
        x = float(zone["x"])
        y = float(zone["y"])
        zone_width = float(zone["width"])
        zone_height = float(zone["height"])
        if x < 0 or y < 0 or x + zone_width > width or y + zone_height > height:
            errors.append(f"zone outside building: {zone['id']}")
        area = zone_width * zone_height
        zone_area += area
        class_area[str(zone["area_class"])] += area

    overlaps: list[tuple[str, str]] = []
    for index, left in enumerate(zones):
        for right in zones[index + 1 :]:
            overlap_width = min(float(left["x"]) + float(left["width"]), float(right["x"]) + float(right["width"])) - max(float(left["x"]), float(right["x"]))
            overlap_height = min(float(left["y"]) + float(left["height"]), float(right["y"]) + float(right["height"])) - max(float(left["y"]), float(right["y"]))
            if overlap_width > 0.000001 and overlap_height > 0.000001:
                overlaps.append((str(left["id"]), str(right["id"])))
    if overlaps:
        errors.append(f"overlapping zones: {overlaps}")

    if abs(zone_area - expected_area) > 0.000001:
        errors.append(f"zone area {zone_area} does not equal building area {expected_area}")
    if abs(float(building["floor_area_m2"]) - expected_area) > 0.000001:
        errors.append("declared floor area does not match building dimensions")

    budget = {str(row["category"]): float(row["area_m2"]) for row in plan["area_budget"]}
    if budget != dict(class_area):
        errors.append(f"area budget does not match zones: budget={budget}, zones={dict(class_area)}")

    reference = plan["official_reference"]
    within_reference = float(reference["minimum_m2"]) <= expected_area <= float(reference["maximum_m2"])
    if not within_reference:
        errors.append("building area is outside official reference")

    staging = plan["gate_staging"]
    raw_min = (
        int(staging["gate_count"])
        * int(staging["pallets_per_truck"])
        * float(staging["trucks_buffered_per_gate_min"])
        * float(staging["pallet_footprint_m2"])
    )
    raw_max = (
        int(staging["gate_count"])
        * int(staging["pallets_per_truck"])
        * float(staging["trucks_buffered_per_gate_max"])
        * float(staging["pallet_footprint_m2"])
    )
    if abs(raw_min - float(staging["raw_footprint_min_m2"])) > 0.000001:
        errors.append("minimum gate staging footprint is inconsistent")
    if abs(raw_max - float(staging["raw_footprint_max_m2"])) > 0.000001:
        errors.append("maximum gate staging footprint is inconsistent")
    if float(staging["allocated_gate_staging_m2"]) < raw_max:
        errors.append("gate staging allocation is below raw maximum footprint")

    configuration = WarehouseConfiguration.baseline()
    equipment_mismatches: list[dict[str, object]] = []
    equipment_footprint_by_zone: dict[str, float] = defaultdict(float)
    equipment_footprint_overflows: list[dict[str, object]] = []
    zone_capacity = {
        str(zone["id"]): float(zone["width"]) * float(zone["height"])
        for zone in zones
    }
    for equipment in plan["equipment"]:
        equipment_zone = str(equipment["zone"])
        if equipment_zone not in zone_capacity:
            errors.append(f"equipment references unknown zone: {equipment['family']} -> {equipment_zone}")
            continue
        equipment_footprint_by_zone[equipment_zone] += (
            int(equipment["count"])
            * float(equipment["unit_width_m"])
            * float(equipment["unit_length_m"])
        )
        field = equipment.get("configuration_field")
        if field is None:
            continue
        configured = int(getattr(configuration, str(field)))
        selected = int(equipment["count"])
        if configured != selected:
            equipment_mismatches.append(
                {
                    "family": equipment["family"],
                    "configuration_field": field,
                    "configured": configured,
                    "selected": selected,
                }
            )
    if equipment_mismatches:
        errors.append(f"equipment/configuration mismatches: {equipment_mismatches}")

    for zone_id, footprint in sorted(equipment_footprint_by_zone.items()):
        available = zone_capacity[zone_id]
        if footprint > available + 0.000001:
            equipment_footprint_overflows.append(
                {
                    "zone": zone_id,
                    "equipment_footprint_m2": footprint,
                    "zone_area_m2": available,
                    "overflow_m2": footprint - available,
                }
            )
    if equipment_footprint_overflows:
        errors.append(f"equipment footprint exceeds zone area: {equipment_footprint_overflows}")

    return {
        "status": "passed" if not errors else "failed",
        "plan_id": plan["plan_id"],
        "plan_status": plan["plan_status"],
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "building_dimensions_m": [width, height],
        "calculated_floor_area_m2": expected_area,
        "declared_floor_area_m2": float(building["floor_area_m2"]),
        "zone_area_total_m2": zone_area,
        "zone_count": len(zones),
        "zone_overlap_count": len(overlaps),
        "area_budget_m2": budget,
        "official_reference_m2": [
            float(reference["minimum_m2"]),
            float(reference["maximum_m2"]),
        ],
        "within_official_reference": within_reference,
        "external_yard_area_m2": float(plan["external_truck_yard"]["area_m2"]),
        "external_yard_included_in_floor_area": bool(plan["external_truck_yard"]["included_in_floor_area"]),
        "gate_count": int(staging["gate_count"]),
        "gate_staging_positions": [
            int(staging["total_pallet_positions_min"]),
            int(staging["total_pallet_positions_max"]),
        ],
        "gate_staging_raw_footprint_m2": [raw_min, raw_max],
        "gate_staging_allocated_m2": float(staging["allocated_gate_staging_m2"]),
        "equipment_configuration_mismatches": equipment_mismatches,
        "equipment_footprint_total_m2": sum(equipment_footprint_by_zone.values()),
        "equipment_footprint_by_zone_m2": dict(sorted(equipment_footprint_by_zone.items())),
        "equipment_zone_capacity_m2": dict(sorted(zone_capacity.items())),
        "equipment_footprint_overflows": equipment_footprint_overflows,
        "clearance_count": len(plan["clearances"]),
        "path_kinds": sorted({str(path["kind"]) for path in plan["paths"]}),
        "errors": errors,
    }


def render_svg(plan: dict[str, object], evidence: dict[str, object]) -> str:
    scale = 7.0
    origin_x = 125.0
    origin_y = 105.0
    building = plan["building"]
    building_width = float(building["width"]) * scale
    building_height = float(building["height"]) * scale
    colors = {
        "process_and_equipment": "#dbeafe",
        "operational_buffers": "#dcfce7",
        "maintenance_utilities_and_service": "#fef3c7",
        "aisles_safety_and_reserve": "#f3e8ff",
        "dock_gate_staging_and_loading": "#fed7aa",
    }
    path_colors = {
        "human": "#2563eb",
        "robot": "#7c3aed",
        "material": "#059669",
        "maintenance": "#a16207",
        "truck": "#dc2626",
    }
    category_labels = {
        "process_and_equipment": "процессы и оборудование",
        "operational_buffers": "операционные буферы",
        "maintenance_utilities_and_service": "обслуживание и инженерные системы",
        "aisles_safety_and_reserve": "коридоры, безопасность и резерв",
        "dock_gate_staging_and_loading": "накопление у ворот и погрузка",
    }
    path_labels = {
        "human": "маршрут персонала",
        "robot": "маршрут роботов",
        "material": "маршрут материалов",
        "maintenance": "маршрут обслуживания",
        "truck": "маршрут машин",
    }
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="1700" height="1260" viewBox="0 0 1700 1260" role="img" aria-labelledby="title description">',
        '<title id="title">Итоговая инженерная планировка — вариант E</title>',
        '<desc id="description">Размерный блок-план 160 на 130 метров: оборудование, буферы, коридоры, маршруты персонала, роботов и машин, зоны обслуживания, 24 ворот и расчётная площадь здания 20 800 квадратных метров.</desc>',
        "<style>",
        "text{font-family:Segoe UI,Arial,sans-serif;fill:#172033}.title{font-size:26px;font-weight:700}.subtitle{font-size:14px;fill:#475569}.zone{stroke:#334155;stroke-width:1}.zone-label{font-size:10px;font-weight:600;text-anchor:middle}.zone-dim{font-size:9px;text-anchor:middle;fill:#475569}.path{fill:none;stroke-linecap:round;stroke-linejoin:round;opacity:.82}.safety{fill:#ef4444;fill-opacity:.10;stroke:#b91c1c;stroke-width:1.5;stroke-dasharray:5 4}.gate{fill:#0f172a}.dimension{stroke:#0f172a;stroke-width:1}.dimension-text{font-size:12px;font-weight:700;text-anchor:middle}.legend{font-size:12px}.small{font-size:10px;fill:#475569}.yard{fill:#f8fafc;stroke:#64748b;stroke-width:1.5;stroke-dasharray:8 5}.equipment-note{font-size:11px}.north{font-size:18px;font-weight:700}</style>",
        f'<text class="title" x="{origin_x}" y="34">ИТОГОВАЯ ИНЖЕНЕРНАЯ ПЛАНИРОВКА — ВАРИАНТ E</text>',
        f'<text class="subtitle" x="{origin_x}" y="58">Инженерная концепция для хакатона • не рабочий чертёж • здание 160 × 130 м = 20 800 м² • внешний двор исключён</text>',
        f'<rect x="{origin_x}" y="{origin_y}" width="{building_width}" height="{building_height}" fill="#ffffff" stroke="#0f172a" stroke-width="3"/>',
    ]

    for zone in plan["zones"]:
        x = origin_x + float(zone["x"]) * scale
        y = origin_y + float(zone["y"]) * scale
        width = float(zone["width"]) * scale
        height = float(zone["height"]) * scale
        fill = colors[str(zone["area_class"])]
        name = html.escape(str(zone["name"]))
        lines.append(f'<rect class="zone" x="{x}" y="{y}" width="{width}" height="{height}" fill="{fill}"><title>{name}</title></rect>')
        label_width = max(10, int(width / 5.6))
        label_lines = textwrap.wrap(
            str(zone["name"]),
            width=label_width,
            max_lines=3,
            placeholder="…",
            break_long_words=False,
            break_on_hyphens=False,
        )
        label_y = y + height / 2 - 5 - (len(label_lines) - 1) * 6
        line_markup = "".join(
            f'<tspan x="{x + width / 2}" dy="{0 if index == 0 else 11}">{html.escape(value)}</tspan>'
            for index, value in enumerate(label_lines)
        )
        lines.append(f'<text class="zone-label" x="{x + width / 2}" y="{label_y}">{line_markup}</text>')
        lines.append(f'<text class="zone-dim" x="{x + width / 2}" y="{label_y + len(label_lines) * 11 + 4}">{zone["width"]} × {zone["height"]} м</text>')

    yard = plan["external_truck_yard"]
    yard_y = origin_y + building_height
    yard_height = float(yard["depth"]) * scale
    lines.append(f'<rect class="yard" x="{origin_x}" y="{yard_y}" width="{building_width}" height="{yard_height}"/>')
    lines.append(f'<text class="zone-label" x="{origin_x + building_width / 2}" y="{yard_y + yard_height - 12}">ВНЕШНЯЯ ПЛОЩАДКА ДЛЯ МАШИН 160 × 28 м — НЕ ВХОДИТ В ПЛОЩАДЬ ЗДАНИЯ</text>')

    for safety in plan["safety_zones"]:
        x = origin_x + float(safety["x"]) * scale
        y = origin_y + float(safety["y"]) * scale
        width = float(safety["width"]) * scale
        height = float(safety["height"]) * scale
        lines.append(f'<rect class="safety" x="{x}" y="{y}" width="{width}" height="{height}"><title>{html.escape(str(safety["name"]))}</title></rect>')

    for path in plan["paths"]:
        points = " ".join(
            f"{origin_x + float(point[0]) * scale},{origin_y + float(point[1]) * scale}"
            for point in path["points"]
        )
        color = path_colors[str(path["kind"])]
        stroke_width = min(13.0, max(3.0, float(path["width_m"]) * 1.45))
        dash = ' stroke-dasharray="7 5"' if path["kind"] in {"robot", "maintenance"} else ""
        lines.append(
            f'<polyline class="path" points="{points}" stroke="{color}" stroke-width="{stroke_width}"{dash}><title>{html.escape(str(path["name"]))}: {str(path["width_m"]).replace(".", ",")} м</title></polyline>'
        )

    dock = next(zone for zone in plan["zones"] if zone["id"] == "Z-DOCK")
    gate_y = origin_y + (float(dock["y"]) + float(dock["height"]) - 2.2) * scale
    gate_start_x = origin_x + float(dock["x"]) * scale
    gate_width = 4.0 * scale
    gap = 0.5 * scale
    for index in range(24):
        x = gate_start_x + index * (gate_width + gap)
        lines.append(f'<rect class="gate" x="{x}" y="{gate_y}" width="{gate_width}" height="{2.2 * scale}"><title>Ворота {index + 1:02d}</title></rect>')
        lines.append(f'<text class="small" x="{x + gate_width / 2}" y="{gate_y - 3}" text-anchor="middle">{index + 1:02d}</text>')

    dimension_y = origin_y - 18
    lines.extend(
        [
            f'<line class="dimension" x1="{origin_x}" y1="{dimension_y}" x2="{origin_x + building_width}" y2="{dimension_y}"/>',
            f'<line class="dimension" x1="{origin_x}" y1="{dimension_y - 5}" x2="{origin_x}" y2="{dimension_y + 5}"/>',
            f'<line class="dimension" x1="{origin_x + building_width}" y1="{dimension_y - 5}" x2="{origin_x + building_width}" y2="{dimension_y + 5}"/>',
            f'<text class="dimension-text" x="{origin_x + building_width / 2}" y="{dimension_y - 5}">160 м</text>',
            f'<line class="dimension" x1="{origin_x - 20}" y1="{origin_y}" x2="{origin_x - 20}" y2="{origin_y + building_height}"/>',
            f'<text class="dimension-text" transform="translate({origin_x - 31},{origin_y + building_height / 2}) rotate(-90)">130 м</text>',
            f'<text class="north" x="{origin_x + building_width - 38}" y="{origin_y + 24}">С ↑</text>',
        ]
    )

    legend_x = 1280
    legend_y = 160
    lines.append(f'<text class="title" x="{legend_x}" y="{legend_y - 35}" font-size="18">ОБОСНОВАНИЕ ПЛАНИРОВКИ</text>')
    for index, (category, color) in enumerate(colors.items()):
        y = legend_y + index * 25
        label = category_labels[category]
        lines.append(f'<rect x="{legend_x}" y="{y - 12}" width="18" height="14" fill="{color}" stroke="#334155"/>')
        lines.append(f'<text class="legend" x="{legend_x + 26}" y="{y}">{html.escape(label)}</text>')
    legend_y += 150
    for index, (kind, color) in enumerate(path_colors.items()):
        y = legend_y + index * 24
        lines.append(f'<line x1="{legend_x}" y1="{y - 4}" x2="{legend_x + 20}" y2="{y - 4}" stroke="{color}" stroke-width="5"/>')
        lines.append(f'<text class="legend" x="{legend_x + 28}" y="{y}">{path_labels[kind]}</text>')

    equipment_counts = {str(item["family"]): int(item["count"]) for item in plan["equipment"]}
    equipment_lines = [
        f'{equipment_counts["sorter_module"]} действующих сортировочных модулей + {equipment_counts["sorter_reserve_bay"]} резервных места',
        f'{equipment_counts["box_opener"]} установок вскрытия КТЯ • {equipment_counts["packing_workplace"]} общих операторских позиций',
        f'{equipment_counts["box_closer"]} установок закрытия КТЯ • {equipment_counts["box_former"]} формирователей КТЯ',
        f'{equipment_counts["exception_station"]} станции исключений • {equipment_counts["waste_removal_position"]} мест удаления отходов',
        "400 логических направлений: 80 горячих / 320 холодных",
        "24 ворот • 576–768 палетомест накопления",
        "Цикл ворот динамически резервируется на 2 ч",
        "Выходные КТЯ: полный / по тайм-ауту / частичный в конце прогона",
    ]
    legend_y += 145
    lines.append(f'<text class="title" x="{legend_x}" y="{legend_y}" font-size="16">ВЫБРАННАЯ КОНФИГУРАЦИЯ</text>')
    for index, value in enumerate(equipment_lines):
        lines.append(f'<text class="equipment-note" x="{legend_x}" y="{legend_y + 24 + index * 20}">• {html.escape(value)}</text>')

    validation_status = "ПРОЙДЕНА" if evidence["status"] == "passed" else "ОШИБКА"
    lines.append(f'<text class="small" x="{legend_x}" y="{legend_y + 210}">Проверка геометрии и площади оборудования: {validation_status}</text>')
    lines.append(f'<text class="small" x="{legend_x}" y="{legend_y + 227}">Пересечения зон: {evidence["zone_overlap_count"]}</text>')
    lines.append(f'<text class="small" x="{legend_x}" y="{legend_y + 244}">Официальный ориентир: 20 000–24 000 м²</text>')
    lines.append(f'<text class="small" x="{legend_x}" y="{legend_y + 261}">Расчётная площадь: 20 800 м² (в пределах ориентира)</text>')
    lines.append("</svg>")
    return "\n".join(lines)


def main() -> None:
    plan = json.loads(SOURCE.read_text(encoding="utf-8"))
    evidence = validate(plan)
    if evidence["status"] != "passed":
        raise SystemExit("\n".join(str(error) for error in evidence["errors"]))
    SVG_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    EVIDENCE_OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    SVG_OUTPUT.write_text(render_svg(plan, evidence), encoding="utf-8")
    shutil.copyfile(SVG_OUTPUT, BROWSER_OUTPUT)
    EVIDENCE_OUTPUT.write_text(json.dumps(evidence, indent=2, sort_keys=True), encoding="utf-8")
    print(f"ПРОЙДЕНО: {evidence['calculated_floor_area_m2']:.0f} кв. м, зон: {evidence['zone_count']}, ворот: 24")


if __name__ == "__main__":
    main()
