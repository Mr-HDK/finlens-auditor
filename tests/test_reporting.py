from pathlib import Path

from app.core.models import DocumentRecord, ReviewOptions, ReviewRun
from app.services.reporting import build_risk_queue, build_run_summary


def _run_with_results() -> ReviewRun:
    run = ReviewRun(
        options=ReviewOptions(),
        documents=[
            DocumentRecord(
                id="doc-1",
                file_name="weak.txt",
                path=Path("weak.txt"),
                content_type="text/plain",
                size_bytes=10,
            ),
            DocumentRecord(
                id="doc-2",
                file_name="clean.txt",
                path=Path("clean.txt"),
                content_type="text/plain",
                size_bytes=10,
            ),
        ],
        results=[
            {
                "document": {"id": "doc-1", "file_name": "weak.txt"},
                "extraction": {"status": "ocr_required", "method": "ocr_unavailable", "notes": "missing"},
                "quality": {"score": 30, "grade": "blocked", "issues": [{"code": "text_not_available"}]},
                "analysis": {
                    "document_type": "unknown",
                    "findings": [
                        {
                            "severity": "medium",
                            "category": "documentary",
                            "title": "Amount found without a clear date",
                            "detail": "Missing date",
                            "evidence": "23.00 AOA",
                        }
                    ],
                },
            },
            {
                "document": {"id": "doc-2", "file_name": "clean.txt"},
                "extraction": {"status": "ok", "method": "plain_text", "notes": ""},
                "quality": {"score": 95, "grade": "strong", "issues": []},
                "analysis": {"document_type": "invoice", "findings": []},
            },
        ],
    )
    return run


def test_build_risk_queue_prioritizes_blocking_quality():
    risks = build_risk_queue(_run_with_results())

    assert risks[0]["severity"] == "high"
    assert risks[0]["type"] in {"ocr", "quality"}
    assert risks[0]["review_state"] == "todo"
    assert any(risk["title"] == "Amount found without a clear date" for risk in risks)


def test_build_run_summary_counts_quality_and_ocr():
    summary = build_run_summary(_run_with_results())

    assert summary["document_total"] == 2
    assert summary["document_processed"] == 2
    assert summary["ocr_required"] == 1
    assert summary["quality_distribution"]["blocked"] == 1
    assert summary["risk_total"] >= 2

