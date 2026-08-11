"""Stable web API request and response contracts."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class RunRequest(BaseModel):
    inbound_pallets: int = Field(default=1, ge=1, le=20)
    seed: int = 20260707
    max_events: int = Field(default=20000, ge=1000, le=200000)


class ExperimentRunRequest(RunRequest):
    scenario_ids: list[str] = Field(
        default_factory=lambda: ["baseline", "more_sorters"],
        min_length=1,
        max_length=8,
    )


class SweepRunRequest(RunRequest):
    parameter: str = "sorter_count"
    values: list[float | int] = Field(default_factory=lambda: [18, 19], min_length=1, max_length=20)


class OptimizationRunRequest(BaseModel):
    seed: int = 20260707
    max_candidates: int = Field(default=5, ge=1, le=10)
    max_evaluations: int = Field(default=4, ge=1, le=10)
    inbound_pallets: int = Field(default=1, ge=1, le=10)
    max_events: int = Field(default=20000, ge=1000, le=200000)


class ValidationRunRequest(RunRequest):
    run_id: str | None = None


class RunSummary(BaseModel):
    run_id: str
    run_type: str
    status: str
    created_at: str
    completed_at: str | None = None
    summary: dict[str, Any] = Field(default_factory=dict)


class ExportResponse(BaseModel):
    run_id: str
    export_format: str
    content_type: str
    data: Any
