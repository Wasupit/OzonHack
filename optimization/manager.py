"""Optimization manager and public orchestration."""

from __future__ import annotations

from optimization.export import OptimizationExportRuntime
from optimization.models import OptimizationProblemDefinition, OptimizationResult, OptimizationStatus
from optimization.registry import OptimizationAlgorithmRegistry, OptimizationProblemRegistry
from optimization.search import SearchRuntime
from optimization.validation import OptimizationValidationRuntime


class OptimizationManager:
    """Owns problem registration, validation, execution, ranking, reporting and export."""

    def __init__(
        self,
        *,
        problems: OptimizationProblemRegistry | None = None,
        algorithms: OptimizationAlgorithmRegistry | None = None,
        search: SearchRuntime | None = None,
        validation: OptimizationValidationRuntime | None = None,
        export: OptimizationExportRuntime | None = None,
    ) -> None:
        self.problems = problems or OptimizationProblemRegistry()
        self.algorithms = algorithms or OptimizationAlgorithmRegistry()
        self.search = search or SearchRuntime()
        self.validation = validation or OptimizationValidationRuntime()
        self.export = export or OptimizationExportRuntime()
        self.results: dict[str, OptimizationResult] = {}

    def register_problem(self, definition: OptimizationProblemDefinition) -> OptimizationProblemDefinition:
        self.validation.validate_problem(definition, existing_ids={entry.definition.problem_id for entry in self.problems.list()})
        self.problems.register(definition)
        return definition

    def remove_problem(self, problem_id: str) -> None:
        self.problems.remove(problem_id)

    def load_problem(self, problem_id: str) -> OptimizationProblemDefinition:
        return self.problems.get(problem_id).definition

    def validate_problem(self, definition: OptimizationProblemDefinition) -> dict[str, object]:
        return self.validation.validate_problem(definition)

    def run_optimization(
        self,
        problem_id: str,
        *,
        recommendations: tuple[dict[str, object], ...] = (),
    ) -> OptimizationResult:
        problem = self.load_problem(problem_id)
        self.problems.update_status(problem_id, OptimizationStatus.RUNNING)
        try:
            result = self.search.run(problem, recommendations=recommendations)
        except Exception:
            self.problems.update_status(problem_id, OptimizationStatus.FAILED)
            raise
        self.results[problem_id] = result
        self.problems.update_status(problem_id, OptimizationStatus.COMPLETED)
        return result

    def export_result(self, problem_id: str, *, format: str = "objects", table: str = "ranking") -> object:
        result = self.results[problem_id]
        if format == "json":
            return self.export.export_json(result)
        if format == "csv":
            return self.export.export_csv(result, table=table)
        if format == "objects":
            return self.export.export_objects(result)
        raise ValueError(f"unsupported optimization export format: {format}")
