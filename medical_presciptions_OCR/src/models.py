from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class SourceType(str, Enum):
    HANDWRITTEN = "Handwritten"
    MAIL = "Mail"


class DeliveryStatus(str, Enum):
    SENT = "Sent"
    PREVIEW_WRITTEN = "Preview Written"
    FAILED = "Failed"


class ReviewStatus(str, Enum):
    VALIDATED = "Validated"
    PENDING_MANUAL_REVIEW = "Pending Manual Review"


@dataclass(slots=True)
class Medicine:
    name: str
    dosage: str
    frequency: str
    duration: str
    validation_status: str = "Unvalidated"
    normalized_name: str | None = None
    notes: list[str] = field(default_factory=list)

    def display(self) -> str:
        parts = [self.normalized_name or self.name, self.dosage, self.frequency, self.duration]
        return " ".join(part for part in parts if part).strip()


@dataclass(slots=True)
class StampInfo:
    detected: bool
    provider_name: str | None = None
    license_number: str | None = None
    verification_date: str | None = None
    signature_detected: bool = False
    confidence: float = 0.0

    @property
    def status(self) -> str:
        if self.detected and self.license_number:
            return "Verified"
        if self.detected:
            return "Detected - Needs Review"
        return "Missing - Pending Manual Review"


@dataclass(slots=True)
class ParsedPrescription:
    doctor_or_pharmacy_name: str | None
    address: str | None
    phone: str | None
    prescription_id: str | None
    execution_date: str | None
    medicines: list[Medicine]
    stamp: StampInfo
    raw_confidence: float
    warnings: list[str] = field(default_factory=list)


@dataclass(slots=True)
class OCRResult:
    raw_text: str
    engine: str
    confidence: float
    visual_hints: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class ProcessingResult:
    timestamp: datetime
    source_type: SourceType
    parsed: ParsedPrescription
    review_status: ReviewStatus
    delivery_status: DeliveryStatus
    confirmation_summary: str

    @classmethod
    def now(
        cls,
        source_type: SourceType,
        parsed: ParsedPrescription,
        review_status: ReviewStatus,
        delivery_status: DeliveryStatus,
        confirmation_summary: str,
    ) -> "ProcessingResult":
        return cls(
            timestamp=datetime.now(timezone.utc),
            source_type=source_type,
            parsed=parsed,
            review_status=review_status,
            delivery_status=delivery_status,
            confirmation_summary=confirmation_summary,
        )

