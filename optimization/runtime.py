"""Top-level optimization runtime."""

from __future__ import annotations

from optimization.manager import OptimizationManager
from optimization.models import OptimizationProblemDefinition, OptimizationResult


class OptimizationRuntime:
    """Owns optimization orchestration above the experiment platform."""

    def __init__(self, manager: OptimizationManager | None = None) -> None:
        self.manager = manager or OptimizationManager()

    def register_problem(self, definition: OptimizationProblemDefinition) -> OptimizationProblemDefinition:
        return self.manager.register_problem(definition)

    def validate_problem(self, definition: OptimizationProblemDefinition) -> dict[str, object]:
        return self.manager.validate_problem(definition)

    def run_optimization(
        self,
        problem_id: str,
        *,
        recommendations: tuple[dict[str, object], ...] = (),
    ) -> OptimizationResult:
        return self.manager.run_optimization(problem_id, recommendations=recommendations)

    def export_result(self, problem_id: str, *, format: str = "objects", table: str = "ranking") -> object:
        return self.manager.export_result(problem_id, format=format, table=table)
