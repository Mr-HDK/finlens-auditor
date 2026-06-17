from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import AliasChoices, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field("FinLens Auditor", validation_alias=AliasChoices("FINLENS_APP_NAME", "APP_NAME"))
    data_dir: Path = Field(Path("data"), validation_alias=AliasChoices("FINLENS_DATA_DIR", "DATA_DIR"))
    default_llm_mode: str = Field(
        "none",
        validation_alias=AliasChoices("FINLENS_DEFAULT_LLM_MODE", "DEFAULT_LLM_MODE"),
    )

    ollama_base_url: str = Field(
        "http://127.0.0.1:11434",
        validation_alias=AliasChoices("OLLAMA_BASE_URL", "FINLENS_OLLAMA_BASE_URL"),
    )
    ollama_model: str = Field(
        "qwen3:8b",
        validation_alias=AliasChoices("OLLAMA_MODEL", "FINLENS_OLLAMA_MODEL"),
    )

    openai_compat_base_url: str = Field(
        "",
        validation_alias=AliasChoices("OPENAI_COMPAT_BASE_URL", "FINLENS_OPENAI_COMPAT_BASE_URL"),
    )
    openai_compat_api_key: str = Field(
        "",
        validation_alias=AliasChoices("OPENAI_COMPAT_API_KEY", "FINLENS_OPENAI_COMPAT_API_KEY"),
    )
    openai_compat_model: str = Field(
        "",
        validation_alias=AliasChoices("OPENAI_COMPAT_MODEL", "FINLENS_OPENAI_COMPAT_MODEL"),
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
    )

    @property
    def upload_dir(self) -> Path:
        return self.data_dir / "uploads"

    @property
    def run_dir(self) -> Path:
        return self.data_dir / "runs"

    @property
    def db_path(self) -> Path:
        return self.data_dir / "finlens.sqlite"


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.run_dir.mkdir(parents=True, exist_ok=True)
    return settings
