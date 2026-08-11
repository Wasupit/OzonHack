"""In-memory run registry for web-requested demo executions."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import StrEnum
from typing import Any, Mapping
from uuid import uuid4

from web_api.serialization import to_plain


class RunStatus(StrEnum):
    CREATED = "created"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass(frozen=True, slots=True)
class WebRunRecord:
    run_id: str
    run_type: str
    status: RunStatus
    created_at: str
    completed_at: str | None = None
    configuration: Mapping[str, Any] = field(default_factory=dict)
    summary: Mapping[str, Any] = field(default_factory=dict)
    analytics: Mapping[str, Any] = field(default_factory=dict)
    optimization_result: Mapping[str, Any] | None = None
    calibration_report: Mapping[str, Any] | None = None
    timeline: Mapping[str, Any] = field(default_factory=dict)
    heatmaps: tuple[Mapping[str, Any], ...] = ()
    exports: Mapping[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "run_id": self.run_id,
            "run_type": self.run_type,
            "status": self.status.value,
            "created_at": self.created_at,
            "completed_at": self.completed_at,
            "configuration": to_plain(self.configuration),
            "summary": to_plain(self.summary),
            "analytics": to_plain(self.analytics),
            "optimization_result": to_plain(self.optimization_result),
            "calibration_report": to_plain(self.calibration_report),
            "timeline": to_plain(self.timeline),
            "heatmaps": to_plain(self.heatmaps),
            "exports": to_plain(self.exports),
            "error": self.error,
        }


class WebRunRegistry:
    """Stores web demo runs in memory with async-compatible status semantics."""

    def __init__(self) -> None:
        self._runs: dict[str, WebRunRecord] = {}

    def create(self, run_type: str) -> WebRunRecord:
        run_id = f"{run_type}-{uuid4().hex[:10]}"
        record = WebRunRecord(run_id=run_id, run_type=run_type, status=RunStatus.CREATED, created_at=self._now())
        self._runs[run_id] = record
        return record

    def get(self, run_id: str) -> WebRunRecord:
        try:
            return self._runs[run_id]
        except KeyError as exc:
            raise KeyError(f"unknown run_id: {run_id}") from exc

    def list(self) -> tuple[WebRunRecord, ...]:
        return tuple(sorted(self._runs.values(), key=lambda item: item.created_at))

    def mark_running(self, run_id: str) -> WebRunRecord:
        return self._update(run_id, status=RunStatus.RUNNING)

    def complete(self, run_id: str, **payload: Any) -> WebRunRecord:
        return self._update(run_id, status=RunStatus.COMPLETED, completed_at=self._now(), **payload)

    def fail(self, run_id: str, error: str) -> WebRunRecord:
        return self._update(run_id, status=RunStatus.FAILED, completed_at=self._now(), error=error)

    def _update(self, run_id: str, **changes: Any) -> WebRunRecord:
        record = self.get(run_id)
        updated = replace(record, **changes)
        self._runs[run_id] = updated
        return updated

    def _now(self) -> str:
        return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
