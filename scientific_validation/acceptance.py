"""Acceptance runtime for scientific simulation acceptance decisions."""

from __future__ import annotations

from scientific_validation.models import AcceptanceDecision, DeviationSeverity, ValidationFinding, ValidationStatus


class AcceptanceRuntime:
    """Accepts or rejects results according to confidence and critical findings."""

    def __init__(self, *, minimum_confidence: float = 70.0) -> None:
        self.minimum_confidence = minimum_confidence

    def decide(
        self,
        *,
        simulation_completed: bool,
        replay_valid: bool,
        validation_passed: bool,
        calibration_passed: bool,
        engineering_confidence: float,
        findings: tuple[ValidationFinding, ...],
    ) -> AcceptanceDecision:
        critical = tuple(
            finding for finding in findings
            if finding.status == ValidationStatus.FAILED or finding.severity == DeviationSeverity.CRITICAL
        )
        reasons: list[str] = []
        if not simulation_completed:
            reasons.append("simulation did not complete")
        if not replay_valid:
            reasons.append("deterministic replay did not pass")
        if not validation_passed:
            reasons.append("validation did not pass")
        if not calibration_passed:
            reasons.append("calibration did not pass")
        if engineering_confidence < self.minimum_confidence:
            reasons.append("engineering confidence below threshold")
        if critical:
            reasons.append("critical validation findings exist")
        accepted = not reasons
        return AcceptanceDecision(
            accepted=accepted,
            status=ValidationStatus.ACCEPTED if accepted else ValidationStatus.REJECTED,
            confidence=engineering_confidence,
            reasons=tuple(reasons or ("accepted",)),
            critical_findings=critical,
        )
