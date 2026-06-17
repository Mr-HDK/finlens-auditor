from __future__ import annotations

import re
from typing import Any

from app.services.llm.base import LlmClient


AMOUNT_RE = re.compile(
    r"(?P<prefix>AOA|USD|EUR|Kz|\$)?\s?"
    r"(?P<amount>\d{1,3}(?:[.,\s]\d{3})+(?:[.,]\d{2})?|\d+(?:[.,]\d{2})?)"
    r"\s?(?P<suffix>AOA|USD|EUR|Kz)?",
    re.I,
)
DATE_RE = re.compile(r"\b(?:\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}[/-]\d{1,2}[/-]\d{1,2})\b")
DOC_TYPE_HINTS = {
    "invoice": "invoice",
    "factura": "invoice",
    "receipt": "receipt",
    "recibo": "receipt",
    "bank": "bank_statement",
    "extracto": "bank_statement",
    "mif": "financial_tracking",
    "payroll": "payroll",
    "salario": "payroll",
    "contrato": "contract",
    "contract": "contract",
}


async def analyse_document(text: str, quality: dict[str, Any], llm: LlmClient, max_chars: int) -> dict[str, Any]:
    heuristic = heuristic_analysis(text, quality)
    llm_payload = await _llm_analysis(text[:max_chars], quality, llm)
    return _merge(heuristic, llm_payload)


def heuristic_analysis(text: str, quality: dict[str, Any] | None = None) -> dict[str, Any]:
    amounts = _amounts(text)
    dates = DATE_RE.findall(text)
    doc_type = _doc_type(text)
    findings = []
    if quality and quality.get("grade") in {"weak", "blocked"}:
        findings.append(
            {
                "severity": "high",
                "category": "quality",
                "title": "Evidence quality limits review reliability",
                "detail": "The document needs better OCR or manual validation before a final conclusion.",
                "evidence": "",
            }
        )
    if len(amounts) > 8:
        findings.append(
            {
                "severity": "medium",
                "category": "finance",
                "title": "Multiple monetary amounts detected",
                "detail": "The file may contain a statement, budget, or mixed evidence requiring reconciliation.",
                "evidence": ", ".join(item["raw"] for item in amounts[:6]),
            }
        )
    if amounts and not dates:
        findings.append(
            {
                "severity": "medium",
                "category": "documentary",
                "title": "Amount found without a clear date",
                "detail": "Financial support should normally include a transaction or document date.",
                "evidence": amounts[0]["raw"],
            }
        )
    return {
        "document_type": doc_type,
        "dates": dates[:10],
        "amounts": amounts[:20],
        "currency_guess": _currency_guess(amounts),
        "summary": _summary(doc_type, amounts, dates),
        "findings": findings,
        "llm_used": False,
    }


async def _llm_analysis(text: str, quality: dict[str, Any], llm: LlmClient) -> dict[str, Any]:
    system = (
        "You are a careful financial audit assistant. Return strict JSON only. "
        "Never invent missing evidence. Findings are triage signals, not final legal conclusions."
    )
    user = {
        "task": "Analyse this financial support document.",
        "required_schema": {
            "summary": "short factual summary",
            "document_type": "invoice|receipt|bank_statement|contract|payroll|financial_tracking|unknown",
            "entities": ["supplier, beneficiary, bank, project, or payer names"],
            "amounts": [{"raw": "string", "currency": "string|null", "value": "number|null"}],
            "dates": ["string"],
            "findings": [
                {
                    "severity": "low|medium|high",
                    "category": "quality|finance|documentary|compliance",
                    "title": "short title",
                    "detail": "explain the issue",
                    "evidence": "short quote or reference",
                }
            ],
        },
        "quality": quality,
        "document_text": text,
    }
    try:
        payload = await llm.complete_json(system, str(user))
    except Exception as exc:
        return {
            "llm_used": False,
            "llm_error": str(exc),
            "findings": [
                {
                    "severity": "medium",
                    "category": "system",
                    "title": "LLM analysis failed",
                    "detail": str(exc),
                    "evidence": "",
                }
            ],
        }
    payload["llm_used"] = bool(payload.get("summary") or payload.get("findings"))
    return payload


def _merge(heuristic: dict[str, Any], llm_payload: dict[str, Any]) -> dict[str, Any]:
    if not llm_payload.get("llm_used"):
        heuristic["llm_error"] = llm_payload.get("llm_error")
        heuristic["findings"].extend(llm_payload.get("findings", []))
        return heuristic
    merged = dict(heuristic)
    for key in ["summary", "document_type", "dates", "amounts", "entities"]:
        if llm_payload.get(key):
            merged[key] = llm_payload[key]
    merged["findings"] = heuristic.get("findings", []) + llm_payload.get("findings", [])
    merged["llm_used"] = True
    return merged


def _amounts(text: str) -> list[dict[str, Any]]:
    results = []
    for match in AMOUNT_RE.finditer(text):
        raw = match.group(0).strip()
        currency = _normalize_currency(match.group("prefix") or match.group("suffix"))
        if not _looks_like_amount(match.group("amount"), currency):
            continue
        if len(raw) < 2:
            continue
        results.append(
            {
                "raw": raw,
                "currency": currency,
                "value": _parse_amount(match.group("amount")),
            }
        )
    return results


def _looks_like_amount(amount: str, currency: str | None) -> bool:
    if currency:
        return True
    return "," in amount or "." in amount or " " in amount


def _parse_amount(value: str) -> float | None:
    cleaned = value.replace(" ", "")
    if "," in cleaned and "." in cleaned:
        cleaned = cleaned.replace(".", "").replace(",", ".")
    elif "," in cleaned:
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def _normalize_currency(value: str | None) -> str | None:
    if not value:
        return None
    value = value.upper()
    if value in {"KZ"}:
        return "AOA"
    if value == "$":
        return "USD"
    return value


def _doc_type(text: str) -> str:
    lower = text.lower()
    for hint, doc_type in DOC_TYPE_HINTS.items():
        if hint in lower:
            return doc_type
    return "unknown"


def _currency_guess(amounts: list[dict[str, Any]]) -> str | None:
    currencies = [item["currency"] for item in amounts if item.get("currency")]
    return max(set(currencies), key=currencies.count) if currencies else None


def _primary_amount(amounts: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not amounts:
        return None
    with_currency = [item for item in amounts if item.get("currency")]
    candidates = with_currency or amounts
    return max(candidates, key=lambda item: item.get("value") or 0)


def _summary(doc_type: str, amounts: list[dict[str, Any]], dates: list[str]) -> str:
    primary = _primary_amount(amounts)
    amount_text = primary["raw"] if primary else "no clear amount"
    date_text = dates[0] if dates else "no clear date"
    return f"{doc_type.replace('_', ' ')} with {amount_text} and {date_text}."
