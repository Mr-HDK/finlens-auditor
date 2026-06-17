from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any


DATE_RE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})\b")
AMOUNT_RE = re.compile(r"\b(?:AOA|USD|EUR|Kz|\$)?\s?\d{1,3}(?:[.,\s]\d{3})*(?:[.,]\d{2})?\b", re.I)
REFERENCE_RE = re.compile(r"\b(?:invoice|factura|recibo|receipt|doc|ref|nif|iban|cheque)\b", re.I)


def analyse_quality(file_path: Path, extraction: dict[str, Any]) -> dict[str, Any]:
    text = extraction.get("text", "")
    issues: list[dict[str, str]] = []
    score = 100

    if extraction.get("status") in {"ocr_required", "unsupported", "error"}:
        score -= 35
        issues.append({"code": "text_not_available", "message": extraction.get("notes") or "Text is not available."})

    if len(text.strip()) < 120:
        score -= 25
        issues.append({"code": "low_text_volume", "message": "Very little readable text was extracted."})

    if not DATE_RE.search(text):
        score -= 10
        issues.append({"code": "date_missing", "message": "No obvious document date was found."})

    if not AMOUNT_RE.search(text):
        score -= 15
        issues.append({"code": "amount_missing", "message": "No obvious monetary amount was found."})

    if not REFERENCE_RE.search(text):
        score -= 5
        issues.append({"code": "reference_weak", "message": "No strong invoice/receipt/reference term was found."})

    repeated_noise = _noise_ratio(text)
    if repeated_noise > 0.18:
        score -= 10
        issues.append({"code": "ocr_noise", "message": "Text contains repeated OCR-like noise patterns."})

    digest = _sha256(file_path)
    score = max(0, min(100, score))
    return {
        "score": score,
        "grade": _grade(score),
        "issues": issues,
        "sha256": digest,
        "signals": {
            "date_count": len(DATE_RE.findall(text)),
            "amount_count": len(AMOUNT_RE.findall(text)),
            "reference_terms": len(REFERENCE_RE.findall(text)),
            "noise_ratio": round(repeated_noise, 3),
            "text_chars": len(text),
        },
    }


def _grade(score: int) -> str:
    if score >= 85:
        return "strong"
    if score >= 70:
        return "usable"
    if score >= 45:
        return "weak"
    return "blocked"


def _noise_ratio(text: str) -> float:
    if not text:
        return 0.0
    suspicious = sum(1 for char in text if char in "|{}[]~^`" or ord(char) == 65533)
    return suspicious / max(1, len(text))


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()

