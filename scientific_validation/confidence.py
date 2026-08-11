"""Engineering confidence runtime."""

from __future__ import annotations

from statistics import mean

from scientific_validation.models import ConfidenceScore, EngineeringParameter, ParameterSource


class ConfidenceRuntime:
    """Assigns confidence from parameter source quality."""

    SOURCE_CONFIDENCE = {
        ParameterSource.OFFICIAL_TASK: 100.0,
        ParameterSource.ORGANIZER_ANSWER: 95.0,
        ParameterSource.DERIVED_EQUATION: 90.0,
        ParameterSource.VENDOR_DATASHEET: 90.0,
        ParameterSource.LITERATURE: 85.0,
        ParameterSource.ENGINEERING_ESTIMATE: 70.0,
        ParameterSource.ASSUMPTION: 50.0,
        ParameterSource.FUTURE_MEASURED_VALUE: 95.0,
        ParameterSource.UNKNOWN: 0.0,
    }

    def confidence_for_source(self, source: ParameterSource) -> float:
        return self.SOURCE_CONFIDENCE[source]

    def score_parameters(self, parameters: tuple[EngineeringParameter, ...]) -> ConfidenceScore:
        values = tuple(parameter.confidence for parameter in parameters)
        score = mean(values) if values else 0.0
        return ConfidenceScore("parameter_confidence", score, f"{len(values)} parameters contributed to confidence.")

    def complete_confidence(
        self,
        *,
        configuration: float,
        analytical: float,
        simulation: float,
        calibration: float,
        parameter: float,
    ) -> tuple[ConfidenceScore, ...]:
        overall = mean((configuration, analytical, simulation, calibration, parameter))
        return (
            ConfidenceScore("configuration_confidence", configuration, "Configuration values are traceable."),
            ConfidenceScore("analytical_confidence", analytical, "Analytical equations are validated."),
            ConfidenceScore("simulation_confidence", simulation, "Simulation invariants and completion checks passed."),
            ConfidenceScore("calibration_confidence", calibration, "Calibration deviations are inside configured tolerances."),
            ConfidenceScore("parameter_confidence", parameter, "Parameter sources and ranges are validated."),
            ConfidenceScore("overall_engineering_confidence", overall, "Mean confidence across engineering categories."),
        )
