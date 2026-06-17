from __future__ import annotations

from app.core.config import Settings
from app.core.models import RunStatus
from app.core.storage import JsonRunStore
from app.services.comparison import apply_source_truth_comparison
from app.services.document_analysis import analyse_document
from app.services.llm.factory import build_llm_client
from app.services.ocr import extract_text
from app.services.quality import analyse_quality


async def process_run(run_id: str, settings: Settings, store: JsonRunStore) -> None:
    run = store.get(run_id)
    run.status = RunStatus.running
    _set_stage(run, "extraction", "running", 0)
    store.save(run)
    try:
        llm = build_llm_client(settings, run.options)
        results = []
        total = len(run.documents)
        for index, document in enumerate(run.documents, start=1):
            extraction = extract_text(document.path, language_hint=run.options.language_hint)
            _set_stage(run, "extraction", "running", index, total)
            store.save(run)

            _set_stage(run, "quality", "running", index - 1, total)
            quality = analyse_quality(document.path, extraction)
            _set_stage(run, "quality", "running", index, total)
            store.save(run)

            _set_stage(run, "analysis", "running", index - 1, total)
            analysis = await analyse_document(
                extraction.get("text", ""),
                quality,
                llm,
                max_chars=run.options.max_chars_for_llm,
            )
            results.append(
                {
                    "document": {
                        "id": document.id,
                        "file_name": document.file_name,
                        "relative_path": document.relative_path,
                        "role": document.role,
                        "size_bytes": document.size_bytes,
                        "content_type": document.content_type,
                    },
                    "extraction": {key: value for key, value in extraction.items() if key != "text"},
                    "quality": quality,
                    "analysis": analysis,
                    "text_preview": extraction.get("text", "")[:900],
                }
            )
            run.results = results
            _set_stage(run, "analysis", "running", index, total)
            store.save(run)
        for stage in ["extraction", "quality", "analysis"]:
            _set_stage(run, stage, "completed", total, total)
        evidence_total = sum(1 for document in run.documents if document.role == "evidence")
        source_total = sum(1 for document in run.documents if document.role == "source_truth")
        _set_stage(run, "comparison", "running", 0, evidence_total if source_total else 0)
        store.save(run)
        apply_source_truth_comparison(results)
        run.results = results
        _set_stage(run, "comparison", "completed", evidence_total if source_total else 0, evidence_total if source_total else 0)
        run.status = RunStatus.completed
        store.save(run)
    except Exception as exc:
        run.status = RunStatus.failed
        run.error = str(exc)
        for stage_name, stage in run.stages.items():
            if stage.get("status") == "running":
                _set_stage(run, stage_name, "failed", stage.get("processed", 0), stage.get("total", 0))
        store.save(run)


def _set_stage(
    run,
    name: str,
    status: str,
    processed: int,
    total: int | None = None,
) -> None:
    stage = run.stages.setdefault(name, {"status": "pending", "processed": 0, "total": 0})
    stage["status"] = status
    stage["processed"] = processed
    if total is not None:
        stage["total"] = total
