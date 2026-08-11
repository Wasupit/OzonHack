"""Engineering traceability from recommendation to requirement evidence."""

from __future__ import annotations

from scientific_validation.models import DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus


class EngineeringTraceabilityRuntime:
    """Builds evidence chains for recommendations and validation statements."""

    REQUIRED_LINKS = ("recommendation", "root_cause", "constraint", "kpi", "simulation_event", "configuration", "official_requirement")

    def trace_recommendation(
        self,
        *,
        recommendation: str,
        root_cause: str,
        constraint: str,
        kpi: str,
        simulation_event: str,
        configuration: str,
        official_requirement: str,
    ) -> tuple[str, ...]:
        chain = (recommendation, root_cause, constraint, kpi, simulation_event, configuration, official_requirement)
        if any(not link for link in chain):
            raise ValueError("recommendation traceability chain is incomplete")
        return chain

    def validate_chain(self, chain: tuple[str, ...]) -> ValidationFinding:
        if len(chain) != len(self.REQUIRED_LINKS) or any(not link for link in chain):
            return ValidationFinding(
                "traceability-chain-failed",
                ValidationCategory.ANALYTICS,
                ValidationStatus.FAILED,
                DeviationSeverity.CRITICAL,
                "Recommendation evidence chain is incomplete.",
                evidence_chain=chain,
            )
        return ValidationFinding(
            "traceability-chain-passed",
            ValidationCategory.ANALYTICS,
            ValidationStatus.VERIFIED,
            DeviationSeverity.EXCELLENT,
            "Recommendation is traceable from root cause to official requirement.",
            evidence_chain=chain,
        )
