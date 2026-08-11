"""Engineering evidence registry for scientific validation."""

from __future__ import annotations

from scientific_validation.confidence import ConfidenceRuntime
from scientific_validation.models import EngineeringEvidence, ParameterSource, ValidationStatus


class EngineeringEvidenceRuntime:
    """Owns evidence objects and preserves deterministic evidence chains."""

    def __init__(self, confidence: ConfidenceRuntime | None = None) -> None:
        self.confidence = confidence or ConfidenceRuntime()
        self._evidence: dict[str, EngineeringEvidence] = {}

    def create(
        self,
        evidence_id: str,
        *,
        source: ParameterSource,
        evidence: str,
        origin: str,
        reference: str,
        engineering_note: str,
    ) -> EngineeringEvidence:
        item = EngineeringEvidence(
            evidence_id=evidence_id,
            source=source,
            evidence=evidence,
            confidence=self.confidence.confidence_for_source(source),
            validation_status=ValidationStatus.VERIFIED if source != ParameterSource.UNKNOWN else ValidationStatus.NOT_VALIDATED,
            origin=origin,
            reference=reference,
            engineering_note=engineering_note,
        )
        self._evidence[evidence_id] = item
        return item

    def get(self, evidence_id: str) -> EngineeringEvidence:
        return self._evidence[evidence_id]

    def all(self) -> tuple[EngineeringEvidence, ...]:
        return tuple(self._evidence[key] for key in sorted(self._evidence))

    def chain(self, *evidence_ids: str) -> tuple[str, ...]:
        missing = tuple(evidence_id for evidence_id in evidence_ids if evidence_id not in self._evidence)
        if missing:
            raise ValueError(f"unknown evidence ids: {missing}")
        return tuple(evidence_ids)
