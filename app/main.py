from __future__ import annotations

import json
import shutil
from pathlib import Path
from typing import Annotated

from fastapi import BackgroundTasks, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.core.models import LlmMode, ReviewOptions
from app.core.storage import JsonRunStore, persist_uploads
from app.services.orchestrator import process_run
from app.services.reporting import (
    build_risk_queue,
    build_run_summary,
    document_audit_state,
    valid_review_state,
)

ROOT = Path(__file__).resolve().parent
templates = Jinja2Templates(directory=str(ROOT / "templates"))

app = FastAPI(title="FinLens Auditor", version="0.1.0")
app.mount("/static", StaticFiles(directory=str(ROOT / "static")), name="static")


class ReviewStateUpdate(BaseModel):
    target_id: str
    state: str


def get_store(settings: Annotated[Settings, Depends(get_settings)]) -> JsonRunStore:
    return JsonRunStore(settings)


@app.get("/", response_class=HTMLResponse)
async def index(request: Request, settings: Annotated[Settings, Depends(get_settings)]):
    return templates.TemplateResponse(
        request,
        "index.html",
        context={
            "request": request,
            "app_name": settings.app_name,
            "default_mode": settings.default_llm_mode,
            "ollama_model": settings.ollama_model,
            "ollama_base_url": settings.ollama_base_url,
        },
    )


@app.get("/api/health")
async def health(settings: Annotated[Settings, Depends(get_settings)]):
    return {"ok": True, "app": settings.app_name}


@app.get("/api/capabilities")
async def capabilities(settings: Annotated[Settings, Depends(get_settings)]):
    return {
        "ocr": {
            "tesseract_available": shutil.which("tesseract") is not None,
            "pytesseract_configured": _module_available("pytesseract"),
            "pdf_renderer_available": _module_available("fitz"),
        },
        "llm": {
            "ollama": await _probe_ollama(settings.ollama_base_url),
            "openai_compatible_configured": bool(
                settings.openai_compat_base_url and settings.openai_compat_model
            ),
        },
    }


@app.post("/api/runs")
async def create_run(
    background_tasks: BackgroundTasks,
    settings: Annotated[Settings, Depends(get_settings)],
    store: Annotated[JsonRunStore, Depends(get_store)],
    files: Annotated[list[UploadFile] | None, File()] = None,
    evidence_files: Annotated[list[UploadFile] | None, File()] = None,
    source_truth_files: Annotated[list[UploadFile] | None, File()] = None,
    llm_mode: Annotated[str, Form()] = "none",
    model: Annotated[str | None, Form()] = None,
    endpoint: Annotated[str | None, Form()] = None,
    api_key: Annotated[str | None, Form()] = None,
    language_hint: Annotated[str, Form()] = "fra+eng+por",
    quality_threshold: Annotated[int, Form()] = 70,
):
    evidence_files = [file for file in (evidence_files or files or []) if file.filename]
    source_truth_files = [file for file in (source_truth_files or []) if file.filename]
    if not evidence_files:
        raise HTTPException(status_code=400, detail="Upload at least one evidence document.")
    try:
        mode = LlmMode(llm_mode)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid LLM mode.") from exc
    documents = []
    documents.extend(await persist_uploads(settings, evidence_files, role="evidence"))
    documents.extend(await persist_uploads(settings, source_truth_files, role="source_truth"))
    options = ReviewOptions(
        llm_mode=mode,
        model=model or None,
        endpoint=endpoint or None,
        api_key=api_key or None,
        language_hint=language_hint,
        quality_threshold=quality_threshold,
    )
    run = store.create_run(options, documents)
    background_tasks.add_task(process_run, run.id, settings, store)
    return {
        "run_id": run.id,
        "status": run.status.value,
        "document_count": len(documents),
        "evidence_count": len(evidence_files),
        "source_truth_count": len(source_truth_files),
    }


@app.get("/api/runs")
async def list_runs(store: Annotated[JsonRunStore, Depends(get_store)]):
    return {"runs": store.list_runs()}


@app.get("/api/runs/{run_id}")
async def get_run(run_id: str, store: Annotated[JsonRunStore, Depends(get_store)]):
    try:
        run = store.get(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Run not found.") from exc
    return JSONResponse(json.loads(json.dumps(_run_payload(run), default=str)))


@app.get("/api/runs/{run_id}/export.json")
async def export_json(run_id: str, store: Annotated[JsonRunStore, Depends(get_store)]):
    try:
        run = store.get(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Run not found.") from exc
    return JSONResponse(_run_payload(run))


@app.patch("/api/runs/{run_id}/review-state")
async def update_review_state(
    run_id: str,
    update: ReviewStateUpdate,
    store: Annotated[JsonRunStore, Depends(get_store)],
):
    if not valid_review_state(update.state):
        raise HTTPException(status_code=400, detail="Invalid review state.")
    try:
        run = store.get(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Run not found.") from exc
    known_targets = {risk["id"] for risk in build_risk_queue(run)} | {
        doc.id for doc in run.documents
    }
    if update.target_id not in known_targets:
        raise HTTPException(status_code=404, detail="Review target not found.")
    run.review_states[update.target_id] = update.state
    store.save(run)
    return _run_payload(run)


@app.get("/api/runs/{run_id}/report.md", response_class=PlainTextResponse)
async def export_markdown(run_id: str, store: Annotated[JsonRunStore, Depends(get_store)]):
    try:
        run = store.get(run_id)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail="Run not found.") from exc
    return _markdown_report(run)


def _run_payload(run) -> dict:
    risk_queue = build_risk_queue(run)
    return {
        "id": run.id,
        "status": run.status.value,
        "created_at": run.created_at,
        "updated_at": run.updated_at,
        "options": {
            "llm_mode": run.options.llm_mode.value,
            "model": run.options.model,
            "endpoint": run.options.endpoint,
            "language_hint": run.options.language_hint,
            "quality_threshold": run.options.quality_threshold,
        },
        "documents": [
            {
                "id": doc.id,
                "file_name": doc.file_name,
                "relative_path": doc.relative_path,
                "role": doc.role,
                "size_bytes": doc.size_bytes,
                "content_type": doc.content_type,
                "created_at": doc.created_at,
            }
            for doc in run.documents
        ],
        "stages": run.stages,
        "summary": build_run_summary(run),
        "risk_queue": risk_queue,
        "review_states": run.review_states,
        "results": [_enrich_result(item, risk_queue) for item in run.results],
        "error": run.error,
    }


def _markdown_report(run) -> str:
    payload = _run_payload(run)
    summary = payload["summary"]
    risks = payload["risk_queue"]
    lines = [
        f"# FinLens audit review {run.id}",
        "",
        f"- Status: {run.status.value}",
        f"- Documents: {summary['document_processed']}/{summary['document_total']}",
        f"- Evidence corpus: {summary['evidence_processed']}/{summary['evidence_total']}",
        f"- Source of truth: {summary['source_truth_processed']}/{summary['source_truth_total']}",
        f"- LLM mode: {run.options.llm_mode.value}",
        f"- Quality average: {summary['quality_average'] if summary['quality_average'] is not None else 'n/a'}",
        f"- OCR required: {summary['ocr_required']}",
        f"- Risk queue: {summary['risk_total']}",
        f"- Comparison enabled: {summary['comparison_enabled']}",
        "",
        "## Executive Summary",
        "",
        "Findings are triage signals for audit review and are not final audit conclusions.",
        "",
        "## Risk Queue",
        "",
    ]
    if not risks:
        lines.append("- No priority risk detected by current rules.")
    for risk in risks:
        lines.append(
            f"- [{risk['severity']}] {risk['file_name']} - {risk['title']} "
            f"({risk['review_state']}): {risk['action']}"
        )
    lines.extend(["", "## Document Details", ""])
    for item in payload["results"]:
        doc = item["document"]["file_name"]
        quality = item["quality"]
        analysis = item["analysis"]
        audit = item["audit"]
        lines.extend(
            [
                f"### {doc}",
                "",
                f"- Quality: {quality['grade']} ({quality['score']}/100)",
                f"- Type: {analysis.get('document_type', 'unknown')}",
                f"- Priority: {audit['severity']}",
                f"- Action: {audit['action']}",
                f"- Summary: {analysis.get('summary') or 'No summary'}",
                "",
            ]
        )
        findings = analysis.get("findings", [])
        if not findings:
            lines.append("- No finding detected by current rules.")
        for finding in findings:
            lines.append(
                f"- [{finding.get('severity', 'low')}] {finding.get('title')}: "
                f"{finding.get('detail')}"
            )
        lines.append("")
    return "\n".join(lines)


def _enrich_result(item: dict, risk_queue: list[dict]) -> dict:
    enriched = dict(item)
    enriched["audit"] = document_audit_state(item, risk_queue)
    return enriched


def _module_available(name: str) -> bool:
    try:
        __import__(name)
    except Exception:
        return False
    return True


async def _probe_ollama(base_url: str) -> dict:
    import httpx

    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(f"{base_url.rstrip('/')}/api/tags")
            response.raise_for_status()
        return {"available": True, "base_url": base_url}
    except Exception as exc:
        return {"available": False, "base_url": base_url, "error": str(exc)}
