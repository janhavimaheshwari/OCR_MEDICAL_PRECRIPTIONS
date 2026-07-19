# Medical Prescription OCR Processing System

Automated pipeline for ingesting handwritten prescriptions and mail/email prescription snapshots, extracting structured data with OCR plus LLM parsing, validating medicines, generating confirmation summaries, emailing validation results, and appending validated records to Excel.

This local build runs fully offline with mock OCR/LLM extraction. The adapter classes are designed so you can swap in GPT-4o, Claude, AWS Textract, or Azure Document Intelligence without changing the pipeline orchestration.

## Architecture Blueprint

```mermaid
flowchart TD
    A["Image/PDF Upload Folder"] --> B["Document Classifier"]
    B --> C["OCR Adapter"]
    C --> D["LLM Structured Parser"]
    D --> E["Stamp & Signature Detector"]
    E --> F["Medicine Validator"]
    F --> G{"Validation Result"}
    G -->|Valid| H["Confirmation Renderer"]
    G -->|Manual Review| H
    H --> I["Validation Email Dispatcher"]
    H --> J["Excel Storage (.xlsx)"]
    I --> K["Validation Inbox"]
```

## Data Flow

1. `PrescriptionPipeline` accepts a document path and `SourceType`.
2. `OCRAdapter` extracts raw document text and visual hints.
3. `LLMParser` turns raw content into structured prescription fields.
4. `StampSignatureDetector` marks whether stamp/signature evidence is present.
5. `MedicineValidator` validates extracted medicines against `config/medicine_reference.csv`.
6. `ConfirmationRenderer` generates a privacy-safe confirmation summary.
7. `EmailDispatcher` sends the summary when SMTP settings exist, otherwise writes a local `.eml` preview.
8. `ExcelPrescriptionStore` appends the result to `output/prescription_records.xlsx`.

## Technology Stack

- Python 3.10+
- `pandas` and `openpyxl` for Excel persistence
- `Pillow` for image metadata and future preprocessing
- `python-dotenv` for local environment configuration
- SMTP via Python standard library for email dispatch
- Optional production OCR/LLM integrations:
  - OpenAI GPT-4o / GPT-4.1 vision endpoint
  - Anthropic Claude 3.5/3.7 Sonnet vision endpoint
  - AWS Textract `AnalyzeDocument`
  - Azure AI Document Intelligence `prebuilt-read` or custom model

## Quick Start

```powershell
cd medical_presciptions_OCR
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python src\main.py --input samples\mock_handwritten_prescription.txt --source handwritten
python src\main.py --input samples\mock_mail_confirmation.txt --source mail
```

The default run creates:

- `output/prescription_records.xlsx`
- `output/email_previews/*.eml`

## Optional Email Configuration

Copy `.env.example` to `.env` and set:

```env
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=validation@example.com
SMTP_PASSWORD=replace-me
VALIDATION_INBOX=validation-inbox@example.com
EMAIL_SENDER=prescription-bot@example.com
```

If any required SMTP variable is missing, the system writes a local email preview instead of failing.

## Production Adapter Swap Notes

- Replace `MockOCRAdapter.extract()` with a provider adapter that returns `OCRResult`.
- Replace `MockLLMParser.parse()` with a multimodal LLM call that returns JSON matching `ParsedPrescription`.
- Keep logging privacy-safe: never log patient names, full addresses tied to a person, phone numbers, or prescription images.
- Store raw uploaded files in encrypted object storage with retention limits in a production deployment.

