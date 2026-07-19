from __future__ import annotations

from pathlib import Path

try:
    from PIL import Image
except ModuleNotFoundError:
    Image = None

from models import OCRResult


class OCRAdapter:
    def extract(self, document_path: Path) -> OCRResult:
        raise NotImplementedError


class MockOCRAdapter(OCRAdapter):
    """Offline OCR adapter.

    For real deployments, replace this class with:
    - OpenAI/Azure/OpenRouter multimodal vision extraction
    - AWS Textract AnalyzeDocument
    - Azure Document Intelligence Read/Layout API
    """

    def extract(self, document_path: Path) -> OCRResult:
        if not document_path.exists():
            raise FileNotFoundError(f"Input document does not exist: {document_path}")

        if document_path.suffix.lower() in {".txt", ".md"}:
            return OCRResult(
                raw_text=document_path.read_text(encoding="utf-8"),
                engine="mock-text-reader",
                confidence=0.95,
                visual_hints={"source_kind": "text_fixture"},
            )

        visual_hints = self._read_image_hints(document_path)
        return OCRResult(
            raw_text="",
            engine="mock-image-placeholder",
            confidence=0.25,
            visual_hints=visual_hints | {"needs_real_ocr": True},
        )

    @staticmethod
    def _read_image_hints(document_path: Path) -> dict[str, object]:
        if Image is None:
            return {"image_metadata_error": "Pillow is not installed"}
        try:
            with Image.open(document_path) as image:
                return {
                    "format": image.format,
                    "width": image.width,
                    "height": image.height,
                    "mode": image.mode,
                }
        except Exception:
            return {"image_metadata_error": "Could not inspect image metadata"}


class GPT4oVisionOCRAdapter(OCRAdapter):
    """Production sketch for GPT-4o style OCR.

    Implement by base64-encoding the image/PDF page and calling the Responses API
    with a strict JSON schema for text, visual stamp regions, signatures, and
    uncertainty reasons.
    """

    def extract(self, document_path: Path) -> OCRResult:
        raise NotImplementedError("Wire this to your multimodal LLM provider.")


class TextractOCRAdapter(OCRAdapter):
    """Production sketch for AWS Textract."""

    def extract(self, document_path: Path) -> OCRResult:
        raise NotImplementedError("Wire this to AWS Textract AnalyzeDocument.")
