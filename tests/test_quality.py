from pathlib import Path

from app.services.quality import analyse_quality


def test_quality_scores_clear_financial_text(tmp_path: Path):
    file_path = tmp_path / "invoice.txt"
    file_path.write_text("Factura 123 Date 12/07/2024 Amount 23.990,00 AOA recibo " * 5)
    result = analyse_quality(file_path, {"status": "ok", "text": file_path.read_text()})

    assert result["score"] >= 70
    assert result["grade"] in {"strong", "usable"}
    assert result["signals"]["amount_count"] >= 1


def test_quality_blocks_missing_text(tmp_path: Path):
    file_path = tmp_path / "scan.pdf"
    file_path.write_bytes(b"%PDF placeholder")
    result = analyse_quality(file_path, {"status": "ocr_required", "text": "", "notes": "OCR missing"})

    assert result["grade"] == "blocked"
    assert any(issue["code"] == "text_not_available" for issue in result["issues"])

