from __future__ import annotations

import re

from models import Medicine, OCRResult, ParsedPrescription, StampInfo


class LLMParser:
    def parse(self, ocr_result: OCRResult) -> ParsedPrescription:
        raise NotImplementedError


class MockLLMParser(LLMParser):
    """Rule-assisted mock parser that mirrors the JSON contract expected from an LLM."""

    MEDICINE_LINE = re.compile(
        r"(?P<name>[A-Za-z][A-Za-z\s-]{2,})\s+"
        r"(?P<dosage>\d+\s?(?:mg|mcg|g|ml|units))\s+"
        r"(?P<frequency>.+?)\s+for\s+"
        r"(?P<duration>\d+\s+(?:day|days|week|weeks|month|months))",
        re.IGNORECASE,
    )

    def parse(self, ocr_result: OCRResult) -> ParsedPrescription:
        text = ocr_result.raw_text
        warnings: list[str] = []
        if not text.strip():
            warnings.append("OCR returned no usable text.")

        provider = self._first_match(
            [
                r"^(Dr\.\s*[^\n]+)",
                r"Pharmacy:\s*([^\n]+)",
                r"Provider:\s*([^\n]+)",
            ],
            text,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        address = self._first_match([r"Address:\s*([^\n]+)", r"Clinic,\s*([^\n]+)"], text)
        if not address:
            address = self._line_after_provider(text, provider)
        phone = self._first_match([r"Phone:\s*([^\n]+)"], text, flags=re.IGNORECASE)
        prescription_id = self._first_match(
            [r"Prescription ID:\s*([^\n]+)", r"Order / Prescription ID:\s*([^\n]+)"],
            text,
            flags=re.IGNORECASE,
        )
        execution_date = self._first_match(
            [r"Execution Date:\s*([0-9-]+)", r"Date:\s*([0-9-]+)"],
            text,
            flags=re.IGNORECASE,
        )
        medicines = self._extract_medicines(text)
        if not medicines:
            warnings.append("No medicines could be parsed with confidence.")

        stamp = self._extract_stamp(text)
        if not stamp.detected:
            warnings.append("Stamp was not detected.")
        if not stamp.signature_detected and ocr_result.visual_hints.get("source_type") == "Handwritten":
            warnings.append("Signature was not detected.")

        return ParsedPrescription(
            doctor_or_pharmacy_name=provider,
            address=address,
            phone=phone,
            prescription_id=prescription_id,
            execution_date=execution_date,
            medicines=medicines,
            stamp=stamp,
            raw_confidence=ocr_result.confidence,
            warnings=warnings,
        )

    def _extract_medicines(self, text: str) -> list[Medicine]:
        medicines: list[Medicine] = []
        for line in text.splitlines():
            match = self.MEDICINE_LINE.search(line.strip())
            if not match:
                continue
            medicines.append(
                Medicine(
                    name=match.group("name").strip(),
                    dosage=match.group("dosage").replace(" ", "").lower(),
                    frequency=match.group("frequency").strip(),
                    duration=match.group("duration").strip(),
                )
            )
        return medicines

    def _extract_stamp(self, text: str) -> StampInfo:
        stamp_line = self._first_match([r"(?:Stamp|Digital pharmacy stamp):\s*([^\n]+)"], text, re.IGNORECASE)
        signature_detected = bool(re.search(r"signature\s+present", text, re.IGNORECASE))
        if not stamp_line:
            return StampInfo(detected=False, signature_detected=signature_detected, confidence=0.2)

        license_number = self._first_match(
            [r"(?:Reg No|License)\s*:\s*([A-Z0-9-]+)", r"(?:Reg No|License)\s+([A-Z0-9-]+)"],
            stamp_line,
            re.IGNORECASE,
        )
        verification_date = self._first_match([r"Verified\s+([0-9-]+)"], stamp_line, re.IGNORECASE)
        provider_name = stamp_line.split("Reg No")[0].split("License")[0].strip(" :-")
        return StampInfo(
            detected=True,
            provider_name=provider_name or None,
            license_number=license_number,
            verification_date=verification_date,
            signature_detected=signature_detected,
            confidence=0.85 if license_number else 0.55,
        )

    @staticmethod
    def _first_match(patterns: list[str], text: str, flags: int = 0) -> str | None:
        for pattern in patterns:
            match = re.search(pattern, text, flags)
            if match:
                return match.group(1).strip()
        return None

    @staticmethod
    def _line_after_provider(text: str, provider: str | None) -> str | None:
        if not provider:
            return None
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        try:
            index = lines.index(provider)
        except ValueError:
            return None
        if index + 1 < len(lines):
            return lines[index + 1]
        return None
