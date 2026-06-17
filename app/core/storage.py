from __future__ import annotations

import json
import shutil
from dataclasses import asdict
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import UploadFile

from app.core.config import Settings
from app.core.models import DocumentRecord, LlmMode, ReviewOptions, ReviewRun, RunStatus, default_stages


class JsonRunStore:
    """Small file-backed store. Replace with SQLite when multi-user workflows arrive."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.root = settings.run_dir
        self.root.mkdir(parents=True, exist_ok=True)

    def create_run(self, options: ReviewOptions, documents: list[DocumentRecord]) -> ReviewRun:
        run = ReviewRun(options=options, documents=documents)
        run.stages = default_stages(len(documents))
        run.stages["upload"]["status"] = "completed"
        run.stages["upload"]["processed"] = len(documents)
        self.save(run)
        return run

    def save(self, run: ReviewRun) -> None:
        run.touch()
        path = self._path(run.id)
        payload = asdict(run)
        payload["status"] = run.status.value
        payload["options"]["llm_mode"] = run.options.llm_mode.value
        for doc in payload["documents"]:
            doc["path"] = str(doc["path"])
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def get(self, run_id: str) -> ReviewRun:
        payload = json.loads(self._path(run_id).read_text(encoding="utf-8"))
        options = ReviewOptions(
            llm_mode=LlmMode(payload["options"].get("llm_mode", "none")),
            model=payload["options"].get("model"),
            endpoint=payload["options"].get("endpoint"),
            api_key=payload["options"].get("api_key"),
            language_hint=payload["options"].get("language_hint", "fra+eng+por"),
            quality_threshold=int(payload["options"].get("quality_threshold", 70)),
            max_chars_for_llm=int(payload["options"].get("max_chars_for_llm", 9000)),
        )
        docs = [
            DocumentRecord(
                id=doc["id"],
                file_name=doc["file_name"],
                path=Path(doc["path"]),
                content_type=doc.get("content_type"),
                size_bytes=int(doc["size_bytes"]),
                role=doc.get("role", "evidence"),
                relative_path=doc.get("relative_path", doc.get("file_name", "")),
                created_at=doc.get("created_at", ""),
            )
            for doc in payload.get("documents", [])
        ]
        return ReviewRun(
            id=payload["id"],
            status=RunStatus(payload.get("status", "queued")),
            created_at=payload.get("created_at", ""),
            updated_at=payload.get("updated_at", ""),
            options=options,
            documents=docs,
            results=payload.get("results", []),
            stages=payload.get("stages") or _legacy_stages(payload),
            review_states=payload.get("review_states", {}),
            error=payload.get("error"),
        )

    def list_runs(self) -> list[dict[str, Any]]:
        runs = []
        for path in sorted(self.root.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            payload = json.loads(path.read_text(encoding="utf-8"))
            runs.append(
                {
                    "id": payload["id"],
                    "status": payload.get("status"),
                    "created_at": payload.get("created_at"),
                    "updated_at": payload.get("updated_at"),
                    "document_count": len(payload.get("documents", [])),
                    "finding_count": sum(
                        len(item.get("analysis", {}).get("findings", []))
                        for item in payload.get("results", [])
                    ),
                    "risk_count": sum(
                        1
                        for item in payload.get("results", [])
                        if item.get("quality", {}).get("grade") in {"weak", "blocked"}
                        or item.get("analysis", {}).get("findings")
                    ),
                }
            )
        return runs[:30]

    def _path(self, run_id: str) -> Path:
        return self.root / f"{run_id}.json"


async def persist_uploads(
    settings: Settings,
    files: list[UploadFile],
    role: str = "evidence",
) -> list[DocumentRecord]:
    documents: list[DocumentRecord] = []
    upload_batch = settings.upload_dir / uuid4().hex[:12]
    upload_batch.mkdir(parents=True, exist_ok=True)
    for file in files:
        relative_path = _safe_relative_path(file.filename or "document")
        safe_name = _safe_name(relative_path)
        dest = upload_batch / f"{uuid4().hex[:8]}_{safe_name}"
        with dest.open("wb") as out:
            shutil.copyfileobj(file.file, out)
        documents.append(
            DocumentRecord(
                id=uuid4().hex[:12],
                file_name=safe_name,
                path=dest,
                content_type=file.content_type,
                size_bytes=dest.stat().st_size,
                role=role,
                relative_path=relative_path,
            )
        )
    return documents


def _safe_name(name: str) -> str:
    keep = []
    for char in Path(name).name:
        keep.append(char if char.isalnum() or char in "._- ()[]" else "_")
    return "".join(keep).strip(" .") or "document"


def _safe_relative_path(name: str) -> str:
    parts = []
    for raw_part in str(name).replace("\\", "/").split("/"):
        cleaned = _safe_name(raw_part)
        if cleaned not in {"", ".", ".."}:
            parts.append(cleaned)
    return "/".join(parts) or "document"


def _legacy_stages(payload: dict[str, Any]) -> dict[str, dict[str, Any]]:
    total = len(payload.get("documents", []))
    done = len(payload.get("results", []))
    stages = default_stages(total)
    if payload.get("status") == "completed":
        for stage in stages.values():
            stage["status"] = "completed"
            stage["processed"] = total
    elif payload.get("status") == "failed":
        stages["analysis"]["status"] = "failed"
        stages["analysis"]["processed"] = done
    else:
        stages["analysis"]["status"] = "running" if done else "pending"
        stages["analysis"]["processed"] = done
    return stages
