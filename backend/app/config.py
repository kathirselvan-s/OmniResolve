"""
OmniResolve v2 — Application Configuration
All settings are driven by environment variables (with sensible defaults).
"""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ── App ──────────────────────────────────────────────────────────────
    APP_NAME: str = "OmniResolve AI"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    SECRET_KEY: str = "CHANGE_ME_IN_PRODUCTION_USE_OPENSSL_RAND_HEX_32"
    ALLOWED_ORIGINS: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # ── Database ─────────────────────────────────────────────────────────
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/omniresolve"
    DATABASE_URL_SYNC: str = "postgresql://postgres:postgres@localhost:5432/omniresolve"

    # ── Redis ────────────────────────────────────────────────────────────
    REDIS_URL: str = "redis://localhost:6379/0"

    # ── Celery ───────────────────────────────────────────────────────────
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    # ── Ollama AI ────────────────────────────────────────────────────────
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_NLP_MODEL: str = "llama3.2:3b"
    OLLAMA_ANALYSIS_MODEL: str = "llama3.2"
    OLLAMA_EMBED_MODEL: str = "nomic-embed-text"
    OLLAMA_TIMEOUT: int = 30

    # ── Auth ─────────────────────────────────────────────────────────────
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 8  # 8 hours
    ALGORITHM: str = "HS256"

    # ── Storage ──────────────────────────────────────────────────────────
    UPLOAD_DIR: str = "uploads"
    MAX_UPLOAD_SIZE_MB: int = 10

    # ── SLA Defaults (minutes) ────────────────────────────────────────────
    SLA_CRITICAL_RESPONSE: int = 30
    SLA_CRITICAL_RESOLUTION: int = 240
    SLA_HIGH_RESPONSE: int = 120
    SLA_HIGH_RESOLUTION: int = 1440
    SLA_MEDIUM_RESPONSE: int = 480
    SLA_MEDIUM_RESOLUTION: int = 4320
    SLA_LOW_RESPONSE: int = 1440
    SLA_LOW_RESOLUTION: int = 10080

    # ── Compliance ───────────────────────────────────────────────────────
    COMPLIANCE_CONFIDENCE_THRESHOLD: float = 0.85


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
