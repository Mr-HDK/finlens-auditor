from __future__ import annotations

from datetime import date
from typing import Any


def apply_source_truth_comparison(results: list[dict[str, Any]]) -> dict[str, Any]:
    source_results = [item for item in results if item.get("document", {}).get("role") == "source_truth"]
    evidence_results = [item for item in results if item.get("document", {}).get("role", "evidence") == "evidence"]
    profile = _source_profile(source_results)
    if not source_results:
        return {"enabled": False, "source_truth_count": 0, "checks": []}

    for item in evidence_results:
        checks = _compare_evidence(item, profile)
        item.setdefault("analysis", {})["comparison"] = {
            "enabled": True,
            "source_truth_count": len(source_results),
            "checks": checks,
        }
        item["analysis"].setdefault("findings", []).extend(
            {
                "severity": check["severity"],
                "category": "comparison",
                "title": check["title"],
                "detail": check["detail"],
                "evidence": check.get("evidence", ""),
            }
            for check in checks
            if check["status"] == "risk"
        )

    for item in source_results:
        item.setdefault("analysis", {})["comparison"] = {
            "enabled": True,
            "role": "source_truth",
            "checks": [
                {
                    "status": "info",
                    "title": "Source de verite utilisee",
                    "detail": "Cette piece sert de reference pour les documents du corpus.",
                }
            ],
        }

    return {
        "enabled": True,
        "source_truth_count": len(source_results),
        "evidence_count": len(evidence_results),
        "source_amount_count": len(profile["amounts"]),
        "source_date_count": len(profile["dates"]),
        "source_currency_set": sorted(profile["currencies"]),
    }


def _compare_evidence(item: dict[str, Any], profile: dict[str, Any]) -> list[dict[str, str]]:
    analysis = item.get("analysis", {})
    amounts = analysis.get("amounts", [])
    dates = analysis.get("dates", [])
    checks: list[dict[str, str]] = []

    if not amounts:
        checks.append(
            {
                "status": "risk",
                "severity": "medium",
                "title": "Montant non comparable",
                "detail": "Aucun montant fiable n'a ete extrait pour comparer a la source de verite.",
                "evidence": "",
            }
        )
    if not dates:
        checks.append(
            {
                "status": "risk",
                "severity": "medium",
                "title": "Date non comparable",
                "detail": "Aucune date fiable n'a ete extraite pour verifier la periode de reference.",
                "evidence": "",
            }
        )

    evidence_currencies = {item.get("currency") for item in amounts if item.get("currency")}
    source_currencies = profile["currencies"]
    if evidence_currencies and source_currencies and not evidence_currencies.intersection(source_currencies):
        checks.append(
            {
                "status": "risk",
                "severity": "medium",
                "title": "Devise hors source de verite",
                "detail": "La devise detectee dans la piece n'apparait pas dans la source de verite.",
                "evidence": ", ".join(sorted(evidence_currencies)),
            }
        )

    source_dates = profile["parsed_dates"]
    evidence_dates = [_parse_date(value) for value in dates]
    evidence_dates = [value for value in evidence_dates if value]
    if source_dates and evidence_dates:
        min_date = min(source_dates)
        max_date = max(source_dates)
        outside = [value for value in evidence_dates if value < min_date or value > max_date]
        if outside:
            checks.append(
                {
                    "status": "risk",
                    "severity": "high",
                    "title": "Date hors periode de reference",
                    "detail": f"Date piece hors intervalle source ({min_date.isoformat()} - {max_date.isoformat()}).",
                    "evidence": ", ".join(value.isoformat() for value in outside),
                }
            )

    if not checks:
        checks.append(
            {
                "status": "ok",
                "severity": "low",
                "title": "Comparaison minimale OK",
                "detail": "Montant/date/devise ne declenchent pas de signal automatique.",
                "evidence": "",
            }
        )
    return checks


def _source_profile(source_results: list[dict[str, Any]]) -> dict[str, Any]:
    amounts = [
        amount
        for item in source_results
        for amount in item.get("analysis", {}).get("amounts", [])
    ]
    dates = [
        value
        for item in source_results
        for value in item.get("analysis", {}).get("dates", [])
    ]
    parsed_dates = [value for value in (_parse_date(item) for item in dates) if value]
    return {
        "amounts": amounts,
        "dates": dates,
        "parsed_dates": parsed_dates,
        "currencies": {amount.get("currency") for amount in amounts if amount.get("currency")},
    }


def _parse_date(value: str) -> date | None:
    normalized = value.replace("-", "/")
    parts = normalized.split("/")
    if len(parts) != 3:
        return None
    try:
        if len(parts[0]) == 4:
            year, month, day = [int(part) for part in parts]
        else:
            day, month, year = [int(part) for part in parts]
            if year < 100:
                year += 2000
        return date(year, month, day)
    except ValueError:
        return None
