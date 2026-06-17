from __future__ import annotations

import json

import httpx

from app.services.llm.base import LlmClient


class OllamaClient(LlmClient):
    def __init__(self, base_url: str, model: str):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def complete_json(self, system: str, user: str) -> dict:
        prompt = f"{system}\n\n{user}"
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {"temperature": 0, "num_ctx": 8192, "num_predict": 1200},
        }
        async with httpx.AsyncClient(timeout=240) as client:
            response = await client.post(f"{self.base_url}/api/generate", json=payload)
            response.raise_for_status()
        raw = response.json().get("response", "{}")
        return json.loads(raw)

