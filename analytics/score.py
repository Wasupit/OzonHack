"""Engineering quality score runtime."""

from __future__ import annotations

from analytics.models import EngineeringConstraint, EngineeringScore, Severity


class EngineeringScoreRuntime:
    """Scores engineering quality of the current simulated configuration."""

    CATEGORIES = ("capacity", "flow", "queues", "buffers", "resources", "outbound", "reliability", "balance", "utilization")

    def score(self, constraints: tuple[EngineeringConstraint, ...], kpis: dict[str, dict[str, object]]) -> tuple[EngineeringScore, ...]:
        severity_penalty = sum(self._penalty(constraint.severity) * constraint.impact for constraint in constraints)
        base = max(0.0, 100.0 - severity_penalty * 10.0)
        scores: list[EngineeringScore] = []
        for category in self.CATEGORIES:
            category_constraints = [constraint for constraint in constraints if self._matches(category, constraint)]
            penalty = sum(self._penalty(constraint.severity) * constraint.impact for constraint in category_constraints)
            score = max(0.0, min(100.0, base - penalty * 15.0))
            scores.append(
                EngineeringScore(
                    category=category,
                    score=score,
                    explanation=self._explanation(category, category_constraints, score),
                    evidence={"constraint_count": len(category_constraints), "kpi_count": len(kpis)},
                )
            )
        return tuple(scores)

    def _matches(self, category: str, constraint: EngineeringConstraint) -> bool:
        if category == "queues":
            return constraint.source_type == "queue"
        if category == "buffers":
            return constraint.source_type == "buffer"
        if category == "resources":
            return constraint.constraint_type == "finite_resource"
        if category == "outbound":
            return constraint.source_type in {"truck", "outbound_gate"}
        if category == "utilization":
            return "utilization" in constraint.evidence or "busy_time" in constraint.evidence
        return True

    def _penalty(self, severity: Severity) -> float:
        return {
            Severity.LOW: 0.10,
            Severity.MEDIUM: 0.35,
            Severity.HIGH: 0.70,
            Severity.CRITICAL: 1.00,
        }[severity]

    def _explanation(self, category: str, constraints: list[EngineeringConstraint], score: float) -> str:
        if not constraints:
            return f"{category} has no active finite limitation evidence; score {score:.1f}."
        worst = max(constraints, key=lambda constraint: constraint.impact)
        return f"{category} score {score:.1f}; strongest limitation is {worst.source_id} with {worst.severity.value} severity."
