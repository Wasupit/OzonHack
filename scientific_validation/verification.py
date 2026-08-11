"""Verification runtime for completed simulation artifacts."""

from __future__ import annotations

from typing import Mapping

from scientific_validation.models import DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus


class VerificationRuntime:
    """Verifies that accepted results carry configuration, timeline and analytics evidence."""

    def verify_result(self, result: object) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        configuration = getattr(result, "configuration", {})
        analytics = getattr(result, "analytics", {})
        execution = getattr(result, "execution_report", {})
        timeline = getattr(result, "timeline_summary", None)
        if not isinstance(configuration, Mapping) or not configuration:
            findings.append(self._finding("missing-configuration", "Configuration snapshot is missing."))
        if not isinstance(analytics, Mapping) or "kpis" not in analytics:
            findings.append(self._finding("missing-analytics", "Analytics KPI payload is missing."))
        if not isinstance(execution, Mapping) or "events_executed" not in execution:
            findings.append(self._finding("missing-execution-report", "Execution report is missing."))
        if timeline is None or getattr(timeline, "event_count", 0) <= 0:
            findings.append(self._finding("missing-timeline", "Timeline summary is missing or empty."))
        if not findings:
            findings.append(
                ValidationFinding(
                    "verification-passed",
                    ValidationCategory.SIMULATION,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "Configuration, timeline, analytics and execution report are present.",
                )
            )
        return tuple(findings)

    def _finding(self, finding_id: str, message: str) -> ValidationFinding:
        return ValidationFinding(
            finding_id,
            ValidationCategory.SIMULATION,
            ValidationStatus.FAILED,
            DeviationSeverity.CRITICAL,
            message,
        )
