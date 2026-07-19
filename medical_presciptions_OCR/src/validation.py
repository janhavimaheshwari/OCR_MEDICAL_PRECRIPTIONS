from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from models import Medicine, ParsedPrescription, ReviewStatus


@dataclass(frozen=True, slots=True)
class MedicineReference:
    canonical_name: str
    aliases: set[str]
    standard_dosages: set[str]


class MedicineValidator:
    def __init__(self, reference_path: Path) -> None:
        self.reference = self._load_reference(reference_path)

    def validate(self, parsed: ParsedPrescription) -> ReviewStatus:
        needs_review = False
        for medicine in parsed.medicines:
            if not self._validate_one(medicine):
                needs_review = True

        required_missing = [
            field_name
            for field_name, value in {
                "provider": parsed.doctor_or_pharmacy_name,
                "prescription_id": parsed.prescription_id,
                "execution_date": parsed.execution_date,
            }.items()
            if not value
        ]
        if required_missing:
            parsed.warnings.append(f"Missing required fields: {', '.join(required_missing)}.")
            needs_review = True

        if parsed.stamp.status != "Verified":
            needs_review = True

        if not parsed.medicines:
            needs_review = True

        return ReviewStatus.PENDING_MANUAL_REVIEW if needs_review else ReviewStatus.VALIDATED

    def _validate_one(self, medicine: Medicine) -> bool:
        normalized = self._normalize(medicine.name)
        for reference in self.reference:
            names = {reference.canonical_name, *reference.aliases}
            if normalized in names:
                medicine.normalized_name = reference.canonical_name.title()
                dosage_ok = medicine.dosage.lower() in reference.standard_dosages
                medicine.validation_status = "Validated" if dosage_ok else "Dosage Needs Review"
                if not dosage_ok:
                    medicine.notes.append(f"Dosage {medicine.dosage} is not in reference set.")
                return dosage_ok

        medicine.validation_status = "Unknown Medicine"
        medicine.notes.append("Medicine name did not match reference list.")
        return False

    @staticmethod
    def _load_reference(reference_path: Path) -> list[MedicineReference]:
        records: list[MedicineReference] = []
        with reference_path.open("r", encoding="utf-8", newline="") as handle:
            reader = csv.DictReader(handle)
            for row in reader:
                canonical = MedicineValidator._normalize(row["name"])
                aliases = {
                    MedicineValidator._normalize(alias)
                    for alias in row.get("aliases", "").split("|")
                    if alias.strip()
                }
                dosages = {
                    dosage.strip().replace(" ", "").lower()
                    for dosage in row.get("standard_dosages", "").split("|")
                    if dosage.strip()
                }
                records.append(MedicineReference(canonical, aliases, dosages))
        return records

    @staticmethod
    def _normalize(value: str) -> str:
        return value.strip().lower().replace("-", " ")

