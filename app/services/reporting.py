from __future__ import annotations

from collections import Counter
from typing import Any


SEVERITY_WEIGHT = {"high": 3, "medium": 2, "low": 1, "info": 0}
REVIEW_STATES = {"todo", "validated", "ignored"}


def build_run_summary(run) -> dict[str, Any]:
    results = run.results
    evidence_results = [item for item in results if item.get("document", {}).get("role", "evidence") == "evidence"]
    source_truth_results = [item for item in results if item.get("document", {}).get("role") == "source_truth"]
    scores = [item.get("quality", {}).get("score", 0) for item in results]
    findings = [finding for item in results for finding in item.get("analysis", {}).get("findings", [])]
    severity_counts = Counter(finding.get("severity", "low") for finding in findings)
    quality_counts = Counter(item.get("quality", {}).get("grade", "unknown") for item in results)
    ocr_required = sum(
        1
        for item in results
        if item.get("extraction", {}).get("status") in {"ocr_required", "ocr_empty", "error"}
    )
    return {
        "document_total": len(run.documents),
        "document_processed": len(results),
        "evidence_total": sum(1 for doc in run.documents if doc.role == "evidence"),
        "evidence_processed": len(evidence_results),
        "source_truth_total": sum(1 for doc in run.documents if doc.role == "source_truth"),
        "source_truth_processed": len(source_truth_results),
        "finding_total": len(findings),
        "risk_total": len(build_risk_queue(run)),
        "quality_average": round(sum(scores) / len(scores), 1) if scores else None,
        "quality_distribution": dict(quality_counts),
        "severity_distribution": {key: severity_counts.get(key, 0) for key in ["high", "medium", "low"]},
        "ocr_required": ocr_required,
        "llm_mode": run.options.llm_mode.value,
        "comparison_enabled": any(
            item.get("analysis", {}).get("comparison", {}).get("enabled")
            for item in evidence_results
        ),
    }


def build_risk_queue(run) -> list[dict[str, Any]]:
    risks: list[dict[str, Any]] = []
    for item in run.results:
        document = item.get("document", {})
        quality = item.get("quality", {})
        extraction = item.get("extraction", {})
        analysis = item.get("analysis", {})
        doc_id = document.get("id", "")

        if extraction.get("status") in {"ocr_required", "ocr_empty", "error"}:
            risks.append(
                _risk(
                    doc_id=doc_id,
                    file_name=document.get("file_name", ""),
                    role=document.get("role", "evidence"),
                    risk_type="ocr",
                    severity="high",
                    title="OCR requis ou extraction bloquee",
                    detail=extraction.get("notes") or "Le texte exploitable n'est pas disponible.",
                    evidence=extraction.get("method", ""),
                    quality_score=quality.get("score", 0),
                    review_state=run.review_states.get(f"{doc_id}:ocr", "todo"),
                    action="Relancer avec OCR installe ou valider manuellement la piece.",
                )
            )

        if quality.get("grade") in {"weak", "blocked"}:
            issue_titles = ", ".join(issue.get("code", "quality") for issue in quality.get("issues", []))
            risks.append(
                _risk(
                    doc_id=doc_id,
                    file_name=document.get("file_name", ""),
                    role=document.get("role", "evidence"),
                    risk_type="quality",
                    severity="high" if quality.get("grade") == "blocked" else "medium",
                    title="Preuves faibles",
                    detail=f"Score qualite {quality.get('score', 0)}/100. {issue_titles}",
                    evidence="",
                    quality_score=quality.get("score", 0),
                    review_state=run.review_states.get(f"{doc_id}:quality", "todo"),
                    action="Verifier la lisibilite, la date, le montant et la reference.",
                )
            )

        for index, finding in enumerate(analysis.get("findings", [])):
            risk_id = f"{doc_id}:finding:{index}"
            risks.append(
                _risk(
                    doc_id=doc_id,
                    file_name=document.get("file_name", ""),
                    role=document.get("role", "evidence"),
                    risk_type=finding.get("category", "documentary"),
                    severity=finding.get("severity", "low"),
                    title=finding.get("title", "Signal de revue"),
                    detail=finding.get("detail", ""),
                    evidence=finding.get("evidence", ""),
                    quality_score=quality.get("score", 0),
                    review_state=run.review_states.get(risk_id, "todo"),
                    action=_action_for_finding(finding),
                    risk_id=risk_id,
                )
            )

    return sorted(
        risks,
        key=lambda item: (
            -SEVERITY_WEIGHT.get(item["severity"], 0),
            item["review_state"] == "ignored",
            item["quality_score"],
            item["file_name"].lower(),
        ),
    )


def document_audit_state(item: dict[str, Any], risk_queue: list[dict[str, Any]]) -> dict[str, Any]:
    doc_id = item.get("document", {}).get("id", "")
    doc_risks = [risk for risk in risk_queue if risk.get("doc_id") == doc_id]
    severity = doc_risks[0]["severity"] if doc_risks else "info"
    primary_amount = _primary_amount(item.get("analysis", {}).get("amounts", []))
    dates = item.get("analysis", {}).get("dates", [])
    return {
        "severity": severity,
        "risk_count": len(doc_risks),
        "primary_amount": primary_amount,
        "primary_date": dates[0] if dates else None,
        "action": doc_risks[0]["action"] if doc_risks else "Aucune action prioritaire.",
    }


def valid_review_state(value: str) -> bool:
    return value in REVIEW_STATES


def _risk(
    doc_id: str,
    file_name: str,
    role: str,
    risk_type: str,
    severity: str,
    title: str,
    detail: str,
    evidence: str,
    quality_score: int,
    review_state: str,
    action: str,
    risk_id: str | None = None,
) -> dict[str, Any]:
    stable_id = risk_id or f"{doc_id}:{risk_type}"
    return {
        "id": stable_id,
        "doc_id": doc_id,
        "file_name": file_name,
        "role": role,
        "type": risk_type,
        "severity": severity if severity in SEVERITY_WEIGHT else "low",
        "title": title,
        "detail": detail,
        "evidence": evidence,
        "quality_score": quality_score,
        "review_state": review_state if review_state in REVIEW_STATES else "todo",
        "action": action,
    }


def _primary_amount(amounts: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not amounts:
        return None
    with_currency = [item for item in amounts if item.get("currency")]
    candidates = with_currency or amounts
    return max(candidates, key=lambda item: item.get("value") or 0)


def _action_for_finding(finding: dict[str, Any]) -> str:
    category = finding.get("category")
    if category == "quality":
        return "Verifier la preuve source et relancer OCR si necessaire."
    if category == "finance":
        return "Comparer avec MIF, banque et justificatif associe."
    if category == "documentary":
        return "Confirmer date, reference et beneficiaire dans la piece."
    if category == "comparison":
        return "Comparer la piece avec la source de verite et documenter l'ecart."
    if category == "system":
        return "Corriger la configuration puis relancer l'analyse."
    return "Revoir le signal et documenter la conclusion."
