from __future__ import annotations

from pathlib import Path

from confirmation import ConfirmationRenderer
from emailer import EmailDispatcher
from models import ProcessingResult, SourceType
from ocr import OCRAdapter
from parser import LLMParser
from storage import ExcelPrescriptionStore
from validation import MedicineValidator


class PrescriptionPipeline:
    def __init__(
        self,
        ocr_adapter: OCRAdapter,
        parser: LLMParser,
        validator: MedicineValidator,
        renderer: ConfirmationRenderer,
        emailer: EmailDispatcher,
        store: ExcelPrescriptionStore,
    ) -> None:
        self.ocr_adapter = ocr_adapter
        self.parser = parser
        self.validator = validator
        self.renderer = renderer
        self.emailer = emailer
        self.store = store

    def process(self, document_path: Path, source_type: SourceType) -> ProcessingResult:
        ocr_result = self.ocr_adapter.extract(document_path)
        ocr_result.visual_hints["source_type"] = source_type.value
        parsed = self.parser.parse(ocr_result)
        review_status = self.validator.validate(parsed)
        confirmation = self.renderer.render(parsed, source_type, review_status)
        delivery_status = self.emailer.dispatch(
            subject=f"Prescription validation: {parsed.prescription_id or 'manual-review'}",
            body=confirmation,
            prescription_id=parsed.prescription_id,
        )
        result = ProcessingResult.now(
            source_type=source_type,
            parsed=parsed,
            review_status=review_status,
            delivery_status=delivery_status,
            confirmation_summary=confirmation,
        )
        self.store.append(result)
        return result
