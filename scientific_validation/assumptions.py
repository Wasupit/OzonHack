"""Assumption runtime for first-class engineering assumptions."""

from __future__ import annotations

from scientific_validation.models import Assumption, DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus


class AssumptionRuntime:
    """Owns documented assumptions and validates their completeness."""

    def create(
        self,
        assumption_id: str,
        *,
        description: str,
        reason: str,
        impact: str,
        confidence: float = 50.0,
        validation_strategy: str,
        future_improvement: str,
    ) -> Assumption:
        return Assumption(
            assumption_id=assumption_id,
            description=description,
            reason=reason,
            impact=impact,
            confidence=confidence,
            validation_strategy=validation_strategy,
            future_improvement=future_improvement,
        )

    def defaults(self) -> tuple[Assumption, ...]:
        return (
            self.create(
                "service-time-distributions",
                description="Operational service times are engineering estimates until measured data is available.",
                reason="Official documents provide flow rates and constraints, not measured station-time distributions.",
                impact="Queueing and utilization outputs need calibration against future measurements.",
                validation_strategy="Compare simulated throughput and cycle time against analytical targets and future measured values.",
                future_improvement="Replace estimates with vendor or observed station-time samples.",
            ),
            self.create(
                "smoke-run-scale",
                description="Small smoke scenarios validate execution consistency, not full 100000 items/hour capacity.",
                reason="Integration tests intentionally execute tiny deterministic flows.",
                impact="Full-scale calibration requires later scenario runs with production load profiles.",
                validation_strategy="Use analytical equations for baseline consistency until full-scale experiments are run.",
                future_improvement="Add calibrated production-load experiments with measured throughput evidence.",
            ),
        )

    def validate(self, assumptions: tuple[Assumption, ...]) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        for assumption in assumptions:
            if min(
                len(assumption.description),
                len(assumption.reason),
                len(assumption.impact),
                len(assumption.validation_strategy),
                len(assumption.future_improvement),
            ) == 0:
                findings.append(
                    ValidationFinding(
                        f"assumption-incomplete-{assumption.assumption_id}",
                        ValidationCategory.CONFIGURATION,
                        ValidationStatus.FAILED,
                        DeviationSeverity.CRITICAL,
                        "Assumption is missing required engineering fields.",
                    )
                )
        if not findings:
            findings.append(
                ValidationFinding(
                    "assumptions-complete",
                    ValidationCategory.CONFIGURATION,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "All assumptions contain reason, impact, validation strategy and future improvement.",
                )
            )
        return tuple(findings)
