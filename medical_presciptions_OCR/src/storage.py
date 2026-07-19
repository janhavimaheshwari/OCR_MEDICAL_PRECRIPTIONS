from __future__ import annotations

import csv
import html
import zipfile
from pathlib import Path

from models import ProcessingResult


class ExcelPrescriptionStore:
    COLUMNS = [
        "Timestamp",
        "Source Type",
        "Doctor/Pharmacy Name",
        "Address",
        "Extracted Medicines",
        "Stamp Verification Status",
        "Delivery Status",
        "Review Status",
        "Prescription ID",
        "Execution Date",
    ]

    def __init__(self, excel_path: Path) -> None:
        self.excel_path = excel_path
        self.excel_path.parent.mkdir(parents=True, exist_ok=True)
        self.csv_shadow_path = self.excel_path.with_suffix(".csv")

    def append(self, result: ProcessingResult) -> None:
        row = self._to_row(result)
        if self._append_with_openpyxl(row):
            return
        rows = self._read_shadow_rows()
        rows.append(row)
        self._write_shadow_rows(rows)
        self._write_minimal_xlsx(rows)

    def _append_with_openpyxl(self, row: dict[str, str]) -> bool:
        try:
            from openpyxl import Workbook, load_workbook
        except ModuleNotFoundError:
            return False

        if self.excel_path.exists():
            workbook = load_workbook(self.excel_path)
            sheet = workbook.active
        else:
            workbook = Workbook()
            sheet = workbook.active
            sheet.title = "Prescription Records"
            sheet.append(self.COLUMNS)

        sheet.append([row[column] for column in self.COLUMNS])
        workbook.save(self.excel_path)
        return True

    def _read_shadow_rows(self) -> list[dict[str, str]]:
        if not self.csv_shadow_path.exists():
            return []
        with self.csv_shadow_path.open("r", encoding="utf-8", newline="") as handle:
            return list(csv.DictReader(handle))

    def _write_shadow_rows(self, rows: list[dict[str, str]]) -> None:
        with self.csv_shadow_path.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.COLUMNS)
            writer.writeheader()
            writer.writerows(rows)

    def _write_minimal_xlsx(self, rows: list[dict[str, str]]) -> None:
        worksheet_rows = [self.COLUMNS] + [[row.get(column, "") for column in self.COLUMNS] for row in rows]
        sheet_xml = self._sheet_xml(worksheet_rows)
        with zipfile.ZipFile(self.excel_path, "w", zipfile.ZIP_DEFLATED) as archive:
            archive.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
            archive.writestr("_rels/.rels", RELS_XML)
            archive.writestr("xl/workbook.xml", WORKBOOK_XML)
            archive.writestr("xl/_rels/workbook.xml.rels", WORKBOOK_RELS_XML)
            archive.writestr("xl/worksheets/sheet1.xml", sheet_xml)

    def _sheet_xml(self, rows: list[list[str]]) -> str:
        row_xml: list[str] = []
        for row_index, values in enumerate(rows, start=1):
            cells = []
            for col_index, value in enumerate(values, start=1):
                ref = f"{self._column_name(col_index)}{row_index}"
                cells.append(f'<c r="{ref}" t="inlineStr"><is><t>{html.escape(str(value))}</t></is></c>')
            row_xml.append(f'<row r="{row_index}">{"".join(cells)}</row>')
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<sheetData>'
            f'{"".join(row_xml)}'
            '</sheetData>'
            '</worksheet>'
        )

    @staticmethod
    def _column_name(index: int) -> str:
        name = ""
        while index:
            index, remainder = divmod(index - 1, 26)
            name = chr(65 + remainder) + name
        return name

    def _to_row(self, result: ProcessingResult) -> dict[str, str]:
        parsed = result.parsed
        medicines = ", ".join(medicine.display() for medicine in parsed.medicines)
        return {
            "Timestamp": result.timestamp.isoformat(),
            "Source Type": result.source_type.value,
            "Doctor/Pharmacy Name": parsed.doctor_or_pharmacy_name or "Unknown",
            "Address": parsed.address or "Unknown",
            "Extracted Medicines": medicines or "None",
            "Stamp Verification Status": parsed.stamp.status,
            "Delivery Status": result.delivery_status.value,
            "Review Status": result.review_status.value,
            "Prescription ID": parsed.prescription_id or "Unknown",
            "Execution Date": parsed.execution_date or "Unknown",
        }


CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>
  <Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>
</Types>
"""

RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>
"""

WORKBOOK_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"
          xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <sheets>
    <sheet name="Prescription Records" sheetId="1" r:id="rId1"/>
  </sheets>
</workbook>
"""

WORKBOOK_RELS_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>
</Relationships>
"""
