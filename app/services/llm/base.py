from __future__ import annotations

from abc import ABC, abstractmethod


class LlmClient(ABC):
    @abstractmethod
    async def complete_json(self, system: str, user: str) -> dict:
        """Return a JSON object from an LLM provider."""


class NoLlmClient(LlmClient):
    async def complete_json(self, system: str, user: str) -> dict:
        return {"llm_used": False, "findings": [], "summary": None}

