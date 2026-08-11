"""FastAPI routes for the browser demo product layer."""

from __future__ import annotations

import json
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles

from web_api.schemas import ExperimentRunRequest, OptimizationRunRequest, RunRequest, SweepRunRequest, ValidationRunRequest
from web_api.service import WebDemoService


def create_app(service: WebDemoService | None = None) -> FastAPI:
    demo_service = service or WebDemoService()
    app = FastAPI(title="Ozon Sorting Center Digital Twin Demo", version="1.0.0")
    frontend_dir = Path(__file__).resolve().parent.parent / "frontend"
    if frontend_dir.exists():
        app.mount("/static", StaticFiles(directory=str(frontend_dir)), name="static")

    @app.get("/")
    def index():
        index_file = frontend_dir / "index.html"
        if index_file.exists():
            return FileResponse(index_file)
        return JSONResponse({"status": "frontend not installed"})

    @app.get("/health")
    def health() -> dict[str, object]:
        return {"status": "ok", "service": "web_demo", "runtime": "acceptance_baseline"}

    @app.exception_handler(ValueError)
    async def invalid_request(_: Request, exc: ValueError) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={"error": {"code": "invalid_request", "message": str(exc)}},
        )

    @app.exception_handler(Exception)
    async def unexpected_failure(_: Request, __: Exception) -> JSONResponse:
        return JSONResponse(
            status_code=500,
            content={"error": {"code": "internal_error", "message": "Request execution failed"}},
        )

    @app.get("/api/config/baseline")
    def baseline_config() -> dict[str, object]:
        return demo_service.baseline_configuration()

    @app.get("/api/layout/schema")
    def layout_schema() -> dict[str, object]:
        schema_file = Path(__file__).resolve().parent.parent / "docs" / "layout_schema" / "layout_schema.json"
        if not schema_file.exists():
            raise HTTPException(status_code=404, detail={"error": "layout_schema_not_found"})
        return json.loads(schema_file.read_text(encoding="utf-8"))

    @app.post("/api/simulation/baseline/run")
    def run_baseline(request: RunRequest) -> dict[str, object]:
        return _record(demo_service.run_baseline(request))

    @app.post("/api/simulation/smoke/run")
    def run_smoke(request: RunRequest) -> dict[str, object]:
        return _record(demo_service.run_smoke(request))

    @app.post("/api/experiments/run")
    def run_experiment(request: ExperimentRunRequest) -> dict[str, object]:
        return _record(demo_service.run_experiment(request))

    @app.post("/api/experiments/sweep")
    def run_sweep(request: SweepRunRequest) -> dict[str, object]:
        return _record(demo_service.run_sweep(request))

    @app.post("/api/optimization/run")
    def run_optimization(request: OptimizationRunRequest) -> dict[str, object]:
        return _record(demo_service.run_optimization(request))

    @app.post("/api/validation/run")
    def run_validation(request: ValidationRunRequest) -> dict[str, object]:
        return _record(demo_service.run_validation(request))

    @app.get("/api/results/{run_id}")
    def get_result(run_id: str) -> dict[str, object]:
        return _get(demo_service, run_id).to_dict()

    @app.get("/api/results/{run_id}/analytics")
    def get_analytics(run_id: str) -> object:
        return _get(demo_service, run_id).analytics

    @app.get("/api/results/{run_id}/timeline")
    def get_timeline(run_id: str) -> object:
        return _get(demo_service, run_id).timeline

    @app.get("/api/results/{run_id}/heatmaps")
    def get_heatmaps(run_id: str) -> object:
        return _get(demo_service, run_id).heatmaps

    @app.get("/api/results/{run_id}/calibration")
    def get_calibration(run_id: str) -> object:
        return _get(demo_service, run_id).calibration_report or {}

    @app.get("/api/results/{run_id}/export/json")
    def export_json(run_id: str) -> dict[str, object]:
        _get(demo_service, run_id)
        return demo_service.export_json(run_id)

    @app.get("/api/results/{run_id}/export/csv")
    def export_csv(run_id: str) -> Response:
        _get(demo_service, run_id)
        return Response(demo_service.export_csv(run_id), media_type="text/csv")

    return app


def _record(record: object) -> dict[str, object]:
    return record.to_dict()


def _get(service: WebDemoService, run_id: str) -> object:
    try:
        return service.registry.get(run_id)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail={"error": "run_not_found", "run_id": run_id}) from exc


app = create_app()
