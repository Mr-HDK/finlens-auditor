from __future__ import annotations

from app.core.config import Settings
from app.core.models import LlmMode, ReviewOptions
from app.services.llm.base import LlmClient, NoLlmClient
from app.services.llm.ollama import OllamaClient
from app.services.llm.openai_compatible import OpenAICompatibleClient


def build_llm_client(settings: Settings, options: ReviewOptions) -> LlmClient:
    if options.llm_mode == LlmMode.ollama:
        return OllamaClient(
            base_url=options.endpoint or settings.ollama_base_url,
            model=options.model or settings.ollama_model,
        )
    if options.llm_mode == LlmMode.openai_compatible:
        endpoint = options.endpoint or settings.openai_compat_base_url
        model = options.model or settings.openai_compat_model
        if not endpoint or not model:
            raise ValueError("openai_compatible mode requires endpoint and model.")
        return OpenAICompatibleClient(
            base_url=endpoint,
            api_key=options.api_key or settings.openai_compat_api_key,
            model=model,
        )
    return NoLlmClient()

