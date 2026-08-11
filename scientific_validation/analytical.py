"""Analytical equation validation from the P2 model."""

from __future__ import annotations

from scientific_validation.models import DeviationSeverity, ValidationCategory, ValidationFinding, ValidationStatus
from warehouse.configuration import WarehouseConfiguration


class AnalyticalValidationRuntime:
    """Validates core flow-balance and outbound equations."""

    def validate(self, configuration: WarehouseConfiguration) -> tuple[ValidationFinding, ...]:
        findings: list[ValidationFinding] = []
        kty_per_hour = configuration.items_per_hour / configuration.items_per_kty
        pallets_per_hour = kty_per_hour / configuration.kty_per_pallet
        outbound_capacity = (
            configuration.outbound_gate_count
            * (1.0 / configuration.truck_cycle_hours)
            * configuration.kty_pallets_per_truck
            * configuration.kty_per_pallet
            * configuration.items_per_kty
        )
        checks = (
            ("kty-per-hour-equation", kty_per_hour, configuration.kty_per_hour, 1.0),
            ("pallets-per-hour-equation", pallets_per_hour, configuration.pallets_per_hour, 1.0),
            ("outbound-capacity-equation", outbound_capacity, configuration.outbound_capacity_items_per_hour, 0.1),
        )
        for finding_id, expected, actual, tolerance in checks:
            if abs(expected - actual) > tolerance:
                findings.append(
                    ValidationFinding(
                        finding_id,
                        ValidationCategory.ANALYTICAL,
                        ValidationStatus.FAILED,
                        DeviationSeverity.CRITICAL,
                        f"Analytical equation mismatch: expected {expected}, actual {actual}.",
                    )
                )
        if round(configuration.kty_reuse_ratio + configuration.kty_damage_ratio, 6) != 1.0:
            findings.append(
                ValidationFinding(
                    "kty-reuse-conservation",
                    ValidationCategory.ANALYTICAL,
                    ValidationStatus.FAILED,
                    DeviationSeverity.CRITICAL,
                    "KTY reuse and damage ratios must sum to 1.",
                )
            )
        if outbound_capacity < configuration.items_per_hour:
            findings.append(
                ValidationFinding(
                    "outbound-capacity-insufficient",
                    ValidationCategory.ANALYTICAL,
                    ValidationStatus.FAILED,
                    DeviationSeverity.CRITICAL,
                    "Outbound theoretical capacity is below target item flow.",
                )
            )
        if not findings:
            findings.append(
                ValidationFinding(
                    "analytical-validation-passed",
                    ValidationCategory.ANALYTICAL,
                    ValidationStatus.VERIFIED,
                    DeviationSeverity.EXCELLENT,
                    "P2 flow-balance, KTY, pallet and outbound equations are internally consistent.",
                )
            )
        return tuple(findings)
