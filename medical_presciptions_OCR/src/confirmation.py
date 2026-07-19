from __future__ import annotations

from models import ParsedPrescription, ReviewStatus, SourceType


class ConfirmationRenderer:
    def render(self, parsed: ParsedPrescription, source_type: SourceType, review_status: ReviewStatus) -> str:
        medicine_lines = [
            f"- {medicine.display()} [{medicine.validation_status}]"
            for medicine in parsed.medicines
        ] or ["- No medicines parsed with sufficient confidence."]

        warning_lines = [f"- {warning}" for warning in parsed.warnings] or ["- None"]

        return "\n".join(
            [
                "Medical Prescription Validation Summary",
                "",
                f"Source Type: {source_type.value}",
                f"Review Status: {review_status.value}",
                f"Provider: {parsed.doctor_or_pharmacy_name or 'Unknown'}",
                f"Prescription ID: {parsed.prescription_id or 'Unknown'}",
                f"Execution Date: {parsed.execution_date or 'Unknown'}",
                f"Stamp Verification: {parsed.stamp.status}",
                "",
                "Medicines:",
                *medicine_lines,
                "",
                "Warnings:",
                *warning_lines,
                "",
                "Privacy Notice: Patient identifiers are intentionally omitted from this summary.",
            ]
        )

