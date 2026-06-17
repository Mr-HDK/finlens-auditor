from __future__ import annotations

import mimetypes
from pathlib import Path
from typing import Any


def extract_text(path: Path, language_hint: str = "fra+eng+por") -> dict[str, Any]:
    suffix = path.suffix.lower()
    mime = mimetypes.guess_type(path.name)[0]
    if suffix == ".pdf":
        return _extract_pdf(path, language_hint)
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp"}:
        return _extract_image(path, language_hint)
    if suffix in {".txt", ".md", ".csv"}:
        text = path.read_text(encoding="utf-8", errors="replace")
        return _result(text=text, method="plain_text", status="ok", mime=mime)
    if suffix in {".xlsx", ".xlsm"}:
        return _extract_excel(path)
    return _result(text="", method="unsupported", status="unsupported", mime=mime)


def _extract_pdf(path: Path, language_hint: str) -> dict[str, Any]:
    text = ""
    page_count = 0
    try:
        from pypdf import PdfReader

        reader = PdfReader(str(path))
        page_count = len(reader.pages)
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception as exc:
        return _result(
            text="",
            method="pypdf",
            status="error",
            notes=f"PDF text extraction failed: {exc}",
            page_count=page_count,
        )
    if len(text.strip()) >= 120:
        return _result(text=text, method="pypdf_text_layer", status="ok", page_count=page_count)
    ocr_result = _ocr_pdf_with_fitz(path, language_hint)
    ocr_result["page_count"] = page_count or ocr_result.get("page_count", 0)
    return ocr_result


def _ocr_pdf_with_fitz(path: Path, language_hint: str) -> dict[str, Any]:
    try:
        import fitz
        import pytesseract
        from PIL import Image
    except Exception as exc:
        return _result(
            text="",
            method="ocr_unavailable",
            status="ocr_required",
            notes=f"OCR dependencies are missing: {exc}",
        )
    snippets: list[str] = []
    try:
        doc = fitz.open(path)
        for page in doc:
            pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
            image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
            snippets.append(pytesseract.image_to_string(image, lang=language_hint))
        return _result(
            text="\n".join(snippets),
            method="pymupdf_tesseract",
            status="ok" if any(item.strip() for item in snippets) else "ocr_empty",
            page_count=len(doc),
        )
    except Exception as exc:
        return _result(text="", method="pymupdf_tesseract", status="error", notes=str(exc))


def _extract_image(path: Path, language_hint: str) -> dict[str, Any]:
    try:
        import pytesseract
        from PIL import Image
    except Exception as exc:
        return _result(
            text="",
            method="ocr_unavailable",
            status="ocr_required",
            notes=f"OCR dependencies are missing: {exc}",
        )
    try:
        text = pytesseract.image_to_string(Image.open(path), lang=language_hint)
        return _result(text=text, method="tesseract_image", status="ok")
    except Exception as exc:
        return _result(text="", method="tesseract_image", status="error", notes=str(exc))


def _extract_excel(path: Path) -> dict[str, Any]:
    try:
        import openpyxl
    except Exception as exc:
        return _result(text="", method="excel_unavailable", status="error", notes=str(exc))
    workbook = openpyxl.load_workbook(path, read_only=True, data_only=True)
    lines: list[str] = []
    for sheet in workbook.worksheets:
        lines.append(f"Sheet: {sheet.title}")
        for row in sheet.iter_rows(max_row=250, values_only=True):
            cells = [str(cell) for cell in row if cell is not None]
            if cells:
                lines.append(" | ".join(cells))
    return _result(text="\n".join(lines), method="openpyxl", status="ok")


def _result(
    text: str,
    method: str,
    status: str,
    mime: str | None = None,
    notes: str = "",
    page_count: int = 0,
) -> dict[str, Any]:
    return {
        "status": status,
        "method": method,
        "text": text,
        "text_chars": len(text),
        "mime": mime,
        "notes": notes,
        "page_count": page_count,
    }

