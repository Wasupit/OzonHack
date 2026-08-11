"""Optimization export runtime."""

from __future__ import annotations

import csv
import io
import json

from optimization.models import OptimizationResult


class OptimizationExportRuntime:
    """Exports optimization results as structured objects, JSON or CSV."""

    def export_objects(self, result: OptimizationResult) -> dict[str, object]:
        return result.to_dict()

    def export_json(self, result: OptimizationResult) -> str:
        return json.dumps(result.to_dict(), sort_keys=True)

    def export_csv(self, result: OptimizationResult, *, table: str = "ranking") -> str:
        output = io.StringIO()
        if table == "candidate":
            writer = csv.DictWriter(output, fieldnames=("candidate_id", "status", "engineering_score", "objective_score", "duration"))
            writer.writeheader()
            for item in result.candidate_results:
                writer.writerow(
                    {
                        "candidate_id": item.candidate_id,
                        "status": item.status.value,
                        "engineering_score": item.engineering_score,
                        "objective_score": item.objective_score,
                        "duration": item.duration,
                    }
                )
            return output.getvalue()
        if table == "comparison":
            writer = csv.DictWriter(output, fieldnames=("candidate_id", "objective_score", "engineering_score", "constraint_status"))
            writer.writeheader()
            for item in result.candidate_results:
                writer.writerow(
                    {
                        "candidate_id": item.candidate_id,
                        "objective_score": item.objective_score,
                        "engineering_score": item.engineering_score,
                        "constraint_status": item.constraint_status.value,
                    }
                )
            return output.getvalue()
        writer = csv.DictWriter(output, fieldnames=("rank", "candidate_id", "score", "feasible", "objective_score", "engineering_score"))
        writer.writeheader()
        for item in result.ranking:
            writer.writerow(
                {
                    "rank": item.rank,
                    "candidate_id": item.candidate_id,
                    "score": item.score,
                    "feasible": item.feasible,
                    "objective_score": item.objective_score,
                    "engineering_score": item.engineering_score,
                }
            )
        return output.getvalue()
