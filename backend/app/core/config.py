"""Application configuration loaded from environment variables.

Secrets must NEVER be hardcoded here or exposed to frontend clients.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "SupplyChainIQ API"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_debug: bool = False
    log_level: str = "INFO"

    # Comma-separated list of allowed frontend origins for CORS
    allowed_origins: str = "http://localhost:5173"

    # Hosted PostgreSQL (e.g., Neon free tier)
    database_url: str | None = None

    # S3-compatible remote object storage (e.g., Cloudflare R2 free tier)
    object_storage_endpoint_url: str | None = None
    object_storage_bucket: str | None = None
    object_storage_access_key_id: str | None = None
    object_storage_secret_access_key: str | None = None
    object_storage_region: str = "auto"

    @property
    def cors_origins(self) -> list[str]:
        return [o.strip().rstrip("/") for o in self.allowed_origins.split(",") if o.strip()]

    @property
    def storage_configured(self) -> bool:
        return all(
            [
                self.object_storage_endpoint_url,
                self.object_storage_bucket,
                self.object_storage_access_key_id,
                self.object_storage_secret_access_key,
            ]
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
