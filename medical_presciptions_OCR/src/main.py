from __future__ import annotations

import argparse
import logging
from pathlib import Path

from config import load_settings
from confirmation import ConfirmationRenderer
from emailer import EmailDispatcher
from models import SourceType
from ocr import MockOCRAdapter
from parser import MockLLMParser
from pipeline import PrescriptionPipeline
from privacy import redact_for_logs
from storage import ExcelPrescriptionStore
from validation import MedicineValidator


def build_pipeline(settings) -> PrescriptionPipeline:
    return PrescriptionPipeline(
        ocr_adapter=MockOCRAdapter(),
        parser=MockLLMParser(),
        validator=MedicineValidator(settings.reference_medicine_path),
        renderer=ConfirmationRenderer(),
        emailer=EmailDispatcher(settings),
        store=ExcelPrescriptionStore(settings.excel_path),
    )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Process a medical prescription document.")
    parser.add_argument("--input", required=True, help="Path to prescription image/PDF/text fixture.")
    parser.add_argument(
        "--source",
        required=True,
        choices=["handwritten", "mail"],
        help="Document source type.",
    )
    return parser.parse_args()


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    args = parse_args()
    source_type = SourceType.HANDWRITTEN if args.source == "handwritten" else SourceType.MAIL
    settings = load_settings()
    pipeline = build_pipeline(settings)

    try:
        result = pipeline.process(Path(args.input), source_type)
    except Exception as exc:
        logging.exception("Processing failed without exposing document PII.")
        raise SystemExit(1) from exc

    logging.info("Processed prescription %s", redact_for_logs(result.parsed.prescription_id or "unknown"))
    logging.info("Review status: %s", result.review_status.value)
    logging.info("Delivery status: %s", result.delivery_status.value)
    print(result.confirmation_summary)
    print()
    print(f"Excel output saved to: {settings.excel_path}")
    if result.delivery_status.value == "Preview Written":
        print(f"Email preview saved under: {settings.email_preview_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
