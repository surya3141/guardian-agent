"""Application settings loaded from environment variables."""

from __future__ import annotations

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # ── Database ──────────────────────────────────────────
    database_url: str = "postgresql+asyncpg://guardian:guardian@localhost:5432/guardian_agent"
    database_url_sync: str = "postgresql://guardian:guardian@localhost:5432/guardian_agent"

    # ── Redis ─────────────────────────────────────────────
    redis_url: str = "redis://localhost:6379/0"

    # ── Auth / JWT ────────────────────────────────────────
    secret_key: str = "change-me-to-a-random-secret"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # ── OpenAI / LLM ─────────────────────────────────────
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    risk_score_threshold_block: float = 0.85
    risk_score_threshold_review: float = 0.60

    # ── Auto-Rewrite ──────────────────────────────────────
    auto_rewrite_enabled: bool = True
    auto_rewrite_check_interval: int = 100

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"


settings = Settings()
