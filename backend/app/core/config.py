from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Hybrid RAG Enterprise AI"
    environment: str = "local"
    secret_key: str = "dev-secret-change-me"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    database_url: str = "sqlite+aiosqlite:///./raghybrid.db"
    frontend_origin: str = "http://localhost:5173"
    upload_dir: Path = Path("uploads")
    chroma_dir: Path = Path("vector-store")
    openai_api_key: str | None = None
    groq_api_key: str | None = None
    tavily_api_key: str | None = None
    openai_chat_model: str = "gpt-4o-mini"
    groq_chat_model: str = "llama-3.3-70b-versatile"
    openai_embedding_model: str = "text-embedding-3-small"
    local_embedding_dim: int = 384
    max_upload_mb: int = 40
    top_k: int = 10

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def has_tavily(self) -> bool:
        key = (self.tavily_api_key or "").strip()
        return bool(key and key.startswith("tvly-"))

    @property
    def has_openai(self) -> bool:
        key = (self.openai_api_key or "").strip()
        return bool(key and key.startswith("sk-"))

    @property
    def has_groq(self) -> bool:
        key = (self.groq_api_key or "").strip()
        return bool(key and key.startswith("gsk_"))

    @property
    def max_upload_bytes(self) -> int:
        return self.max_upload_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    project_root = Path(__file__).resolve().parents[3]
    if not settings.upload_dir.is_absolute():
        settings.upload_dir = project_root / settings.upload_dir
    if not settings.chroma_dir.is_absolute():
        settings.chroma_dir = project_root / settings.chroma_dir
    settings.upload_dir.mkdir(parents=True, exist_ok=True)
    settings.chroma_dir.mkdir(parents=True, exist_ok=True)
    return settings
