"""Application configuration using Pydantic Settings."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = "Google Maps AI"
    environment: str = "development"
    debug: bool = True

    # Database: PostgreSQL primary URL or local SQLite fallback
    database_url: str = "sqlite+aiosqlite:///./google_maps_ai.db"

    # Auth
    jwt_secret: str = "google-maps-ai-dev-secret-change-in-production-32chars"
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440

    # AI & Maps API Keys
    google_api_key: str = ""
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    google_maps_api_key: str = ""

    # Maps MCP
    maps_mcp_mode: Literal["auto", "remote", "stdio", "disabled"] = "auto"
    maps_mcp_remote_url: str = "https://mapstools.googleapis.com/mcp"

    # Demo mode: "auto" uses live APIs when keys are configured, "true" forces demo
    demo_mode: str = "auto"

    # CORS
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def effective_gemini_key(self) -> str:
        return (self.google_api_key or self.gemini_api_key or "").strip()

    @property
    def effective_maps_key(self) -> str:
        return (self.google_maps_api_key or "").strip()

    @property
    def force_demo(self) -> bool:
        return self.demo_mode.strip().lower() in {"1", "true", "yes", "on"}

    @property
    def ai_live_enabled(self) -> bool:
        return not self.force_demo and bool(self.effective_gemini_key)

    @property
    def maps_live_enabled(self) -> bool:
        return not self.force_demo and bool(self.effective_maps_key)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def database_dialect(self) -> str:
        if self.database_url.startswith("postgresql"):
            return "postgresql"
        if self.database_url.startswith("sqlite"):
            return "sqlite"
        return "other"


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
