from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any
from uuid import uuid4


class LlmMode(str, Enum):
    none = "none"
    ollama = "ollama"
    openai_compatible = "openai_compatible"


class RunStatus(str, Enum):
    queued = "queued"
    running = "running"
    completed = "completed"
    failed = "failed"


class StageStatus(str, Enum):
    pending = "pending"
    running = "running"
    completed = "completed"
    failed = "failed"


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def default_stages(total: int = 0) -> dict[str, dict[str, Any]]:
    return {
        name: {"status": StageStatus.pending.value, "processed": 0, "total": total}
        for name in ["upload", "extraction", "quality", "analysis", "comparison"]
    }


@dataclass
class ReviewOptions:
    llm_mode: LlmMode = LlmMode.none
    model: str | None = None
    endpoint: str | None = None
    api_key: str | None = None
    language_hint: str = "fra+eng+por"
    quality_threshold: int = 70
    max_chars_for_llm: int = 9000


@dataclass
class DocumentRecord:
    id: str
    file_name: str
    path: Path
    content_type: str | None
    size_bytes: int
    role: str = "evidence"
    relative_path: str = ""
    created_at: str = field(default_factory=utc_now)


@dataclass
class ReviewRun:
    id: str = field(default_factory=lambda: uuid4().hex[:12])
    status: RunStatus = RunStatus.queued
    created_at: str = field(default_factory=utc_now)
    updated_at: str = field(default_factory=utc_now)
    options: ReviewOptions = field(default_factory=ReviewOptions)
    documents: list[DocumentRecord] = field(default_factory=list)
    results: list[dict[str, Any]] = field(default_factory=list)
    stages: dict[str, dict[str, Any]] = field(default_factory=default_stages)
    review_states: dict[str, str] = field(default_factory=dict)
    error: str | None = None

    def touch(self) -> None:
        self.updated_at = utc_now()
