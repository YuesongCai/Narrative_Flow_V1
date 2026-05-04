"""Centralised settings. Single source of truth for env-driven config."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=[str(PROJECT_ROOT / ".env"), ".env"],
        env_file_encoding="utf-8",
        extra="ignore",
        protected_namespaces=("settings_",),
    )

    # AI — the key swap point. Replace ANTHROPIC_API_KEY in .env to repoint.
    anthropic_api_key: str = Field("", alias="ANTHROPIC_API_KEY")
    model_synthesis: str = Field("claude-sonnet-4-6", alias="NF_MODEL_SYNTHESIS")
    model_tagging: str = Field("claude-haiku-4-5-20251001", alias="NF_MODEL_TAGGING")
    model_premium: str = Field("claude-opus-4-7", alias="NF_MODEL_PREMIUM")

    # Public feed sources
    finnhub_api_key: str = Field("", alias="FINNHUB_API_KEY")

    # Storage
    database_url: str = Field("sqlite:///./data/narrativeflow.db", alias="DATABASE_URL")

    # App
    env: str = Field("dev", alias="NF_ENV")
    log_level: str = Field("INFO", alias="NF_LOG_LEVEL")
    host: str = Field("0.0.0.0", alias="NF_HOST")
    port: int = Field(8000, alias="NF_PORT")

    # Pipeline
    ingest_interval_seconds: int = Field(900, alias="NF_INGEST_INTERVAL_SECONDS")
    synthesis_interval_seconds: int = Field(1800, alias="NF_SYNTHESIS_INTERVAL_SECONDS")
    max_items_per_cycle: int = Field(50, alias="NF_MAX_ITEMS_PER_CYCLE")

    cors_origins_raw: str = Field("http://localhost:3000", alias="NF_CORS_ORIGINS")

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.cors_origins_raw.split(",") if o.strip()]

    @property
    def has_ai_key(self) -> bool:
        return bool(self.anthropic_api_key) and not self.anthropic_api_key.startswith("sk-ant-replace")


@lru_cache
def get_settings() -> Settings:
    return Settings()
