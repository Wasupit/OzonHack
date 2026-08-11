Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location $RepoRoot

$Python = @'
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))

from web_api.schemas import OptimizationRunRequest, RunRequest
from web_api.service import WebDemoService


def write_json(path, payload):
    path.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")


def kpi_value(analytics, name):
    return float(analytics.get("kpis", {}).get(name, {}).get("entire_simulation", {}).get("value", 0.0))


REPORT_TEXT = {
    "gate-000 utilization or state limits downstream throughput; impact score 0.703.":
        "Загрузка или состояние выходных ворот ограничивает последующий поток; оценка влияния — 0,703.",
    "Outbound truck cycle constrains shipped flow; impact score 0.290.":
        "Цикл выходящей машины ограничивает отгружаемый поток; оценка влияния — 0,290.",
    "Increase available outbound gate capacity for gate-000.":
        "Увеличить доступную пропускную способность выходных ворот.",
    "Reduce truck cycle, add truck waves, or improve loading regularity.":
        "Сократить цикл машины, добавить волны подачи машин или повысить равномерность погрузки.",
    "Engineering hypothesis: relieve the supporting constraint, then measure the KPI delta in a controlled experiment.":
        "Инженерная гипотеза: ослабить выявленное ограничение, затем измерить изменение KPI в контролируемом эксперименте.",
    "Configuration values are traceable.": "Значения конфигурации прослеживаются до источников.",
    "Analytical equations are validated.": "Аналитические уравнения проверены.",
    "Simulation invariants and completion checks passed.": "Инварианты моделирования и проверки завершения пройдены.",
    "Calibration deviations are inside configured tolerances.": "Отклонения калибровки находятся в заданных допусках.",
    "Parameter sources and ranges are validated.": "Источники и диапазоны параметров проверены.",
    "Mean confidence across engineering categories.": "Средняя уверенность по инженерным категориям.",
    "Replace engineering-estimate service times with measured station observations.":
        "Заменить инженерные оценки времени обслуживания измерениями на рабочих местах.",
    "Run full-load 100000 items/hour scenarios after large-scale performance tuning.":
        "После настройки производительности выполнить сценарии полной нагрузки 100 000 товаров/ч.",
    "Add vendor datasheet evidence for sorter, conveyor and box-forming rates.":
        "Добавить данные поставщиков о производительности сортировочного модуля, конвейера и формирователей КТЯ.",
}

PARAMETER_LABELS = {
    "items_per_hour": "Интенсивность товарного потока",
    "items_per_kty": "Число товаров в КТЯ",
    "kty_per_pallet": "Число КТЯ на палете",
    "destination_count": "Число направлений",
    "outbound_gate_count": "Число выходных ворот",
    "kty_pallets_per_truck": "Число палет с КТЯ в машине",
    "truck_cycle_hours": "Цикл машины",
    "kty_reuse_ratio": "Доля оборотных КТЯ",
    "kty_damage_ratio": "Доля повреждённых КТЯ",
    "kty_length_mm": "Длина КТЯ",
    "kty_width_mm": "Ширина КТЯ",
    "kty_height_mm": "Высота КТЯ",
}


def localize_generated_text(value):
    if isinstance(value, dict):
        return {key: localize_generated_text(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [localize_generated_text(item) for item in value]
    if not isinstance(value, str):
        return value
    if value in REPORT_TEXT:
        return REPORT_TEXT[value]
    calibration_match = re.fullmatch(r"([a-z0-9_]+) observed=([^ ]+) expected=([^ ]+)\.", value)
    if calibration_match:
        parameter, observed, expected = calibration_match.groups()
        label = PARAMETER_LABELS.get(parameter, "Параметр")
        return f"{label}: наблюдаемое значение {observed}, ожидаемое значение {expected}."
    candidate_match = re.fullmatch(
        r"Candidate ([^ ]+) ranked by objective score ([0-9.]+) and engineering score ([0-9.]+)\.",
        value,
    )
    if candidate_match:
        _, objective, engineering = candidate_match.groups()
        return f"Лучший допустимый вариант имеет целевую оценку {objective} и инженерную оценку {engineering}."
    return value


out = Path("artifacts/demo")
out.mkdir(parents=True, exist_ok=True)
service = WebDemoService()

smoke = service.run_smoke(RunRequest(inbound_pallets=1, seed=20260707, max_events=20000))
larger = service.run_smoke(RunRequest(inbound_pallets=2, seed=20260707, max_events=40000))
optimization = service.run_optimization(
    OptimizationRunRequest(max_candidates=5, max_evaluations=4, inbound_pallets=1, max_events=20000, seed=20260707)
)

analytics = localize_generated_text(smoke.analytics)
calibration = localize_generated_text(smoke.calibration_report or {})
optimization_payload = localize_generated_text(optimization.optimization_result or {})

write_json(out / "demo_result.json", {
    "scenario": "Базовый проверочный прогон",
    "purpose": "Детерминированный демонстрационный материал для жюри, а не полномасштабная производственная проверка.",
    "summary": {
        "status": smoke.status.value,
        "events_executed": smoke.summary.get("events_executed"),
        "virtual_time": smoke.summary.get("virtual_time"),
        "items_completed": smoke.summary.get("items_completed"),
        "inbound_kty_completed": smoke.summary.get("inbound_kty_completed"),
        "kty_entities_completed": smoke.summary.get("kty_entities_completed"),
        "truck_equivalents_required": smoke.summary.get("truck_equivalents_required"),
        "truck_dispatch_events": smoke.summary.get("truck_dispatch_events"),
        "validation_status": smoke.summary.get("validation_status"),
        "engineering_confidence": smoke.summary.get("acceptance", {}).get("confidence"),
        "replay_valid": smoke.summary.get("replay_valid"),
    },
    "official_baseline": {
        "items_per_hour": smoke.configuration.get("items_per_hour"),
        "kty_per_hour": smoke.configuration.get("kty_per_hour"),
        "pallets_per_hour": smoke.configuration.get("pallets_per_hour"),
        "destinations": smoke.configuration.get("destination_count"),
        "outbound_gates": smoke.configuration.get("outbound_gate_count"),
        "truck_cycle_hours": smoke.configuration.get("truck_cycle_hours"),
    },
})

write_json(out / "destination_routing_evidence.json", {
    "scenario": "Базовый проверочный прогон",
    "source": "среда выполнения и состояние склада из финального репозитория",
    "routing_evidence": smoke.summary.get("routing_evidence"),
    "requirements_demonstrated": [
        "смешанное распределение направлений внутри входных партий КТЯ",
        "выходные КТЯ с одним направлением",
        "сохранение количества товаров",
        "явная политика закрытия full, timeout_partial и end_of_run_partial",
        "динамическая занятость выходных ворот на заданный цикл машины",
    ],
})

write_json(out / "larger_demo_result.json", {
    "scenario": "Расширенный детерминированный проверочный сценарий",
    "purpose": "Воспроизводимое доказательство на увеличенной нагрузке, а не полномасштабная производственная проверка.",
    "input": {
        "inbound_pallets": 2,
        "expected_kty": 40,
        "expected_items": 1080,
        "seed": 20260707,
    },
    "summary": {
        "status": larger.status.value,
        "events_executed": larger.summary.get("events_executed"),
        "virtual_time": larger.summary.get("virtual_time"),
        "items_completed": larger.summary.get("items_completed"),
        "inbound_kty_completed": larger.summary.get("inbound_kty_completed"),
        "kty_entities_completed": larger.summary.get("kty_entities_completed"),
        "truck_equivalents_required": larger.summary.get("truck_equivalents_required"),
        "truck_dispatch_events": larger.summary.get("truck_dispatch_events"),
        "validation_status": larger.summary.get("validation_status"),
        "engineering_confidence": larger.summary.get("acceptance", {}).get("confidence"),
    },
})

write_json(out / "demo_analytics.json", {
    "selected_kpis": {
        "completed_items": kpi_value(analytics, "completed_items"),
        "completed_kty": kpi_value(analytics, "completed_kty"),
        "items_per_hour": kpi_value(analytics, "items_per_hour"),
        "queue_waiting_time": kpi_value(analytics, "queue_waiting_time"),
        "blocking_time": kpi_value(analytics, "blocking_time"),
        "starvation_time": kpi_value(analytics, "starvation_time"),
        "truck_fill_percent": kpi_value(analytics, "truck_fill_percent"),
    },
    "bottlenecks": analytics.get("bottlenecks", [])[:5],
    "recommendations": analytics.get("recommendations", [])[:5],
    "heatmap_types": [dataset.get("heatmap_type") for dataset in analytics.get("heatmaps", [])],
})

write_json(out / "demo_calibration.json", {
    "acceptance": smoke.summary.get("acceptance"),
    "parameter_summary": calibration.get("parameter_summary"),
    "confidence_summary": calibration.get("confidence_summary"),
    "calibration_rows": calibration.get("calibration_results", [])[:12],
    "critical_findings": calibration.get("critical_findings", []),
    "future_calibration_opportunities": calibration.get("future_calibration_opportunities", []),
})

write_json(out / "demo_optimization.json", {
    "purpose": "Небольшой детерминированный поиск P9 по числу сортировочных модулей и вместимости буферов через платформу экспериментов.",
    "summary": localize_generated_text(optimization.summary),
    "ranking": [
        {
            "rank": row.get("rank"),
            "score": row.get("score"),
            "objective_score": row.get("objective_score"),
            "engineering_score": row.get("engineering_score"),
            "feasible": row.get("feasible"),
        }
        for row in optimization_payload.get("ranking", [])
    ],
    "diagnostics": optimization_payload.get("diagnostics"),
})

print("Демонстрационные материалы записаны в artifacts/demo")
'@

$TemporaryPython = New-TemporaryFile
try {
    $Utf8WithoutBom = New-Object System.Text.UTF8Encoding($false)
    [IO.File]::WriteAllText($TemporaryPython.FullName, $Python, $Utf8WithoutBom)
    python $TemporaryPython.FullName
    if ($LASTEXITCODE -ne 0) {
        throw "Не удалось сформировать демонстрационные материалы"
    }
}
finally {
    Remove-Item -LiteralPath $TemporaryPython.FullName -Force
}
