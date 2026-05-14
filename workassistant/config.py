from __future__ import annotations

from functools import lru_cache
from typing import Optional

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "workassistant"
    postgres_password: str = "workassistant"
    postgres_db: str = "workassistant"

    @property
    def database_url(self) -> str:
        return (
            f"postgresql+asyncpg://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def database_url_sync(self) -> str:
        return (
            f"postgresql+psycopg2://{self.postgres_user}:{self.postgres_password}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    # OpenAI
    openai_api_key: str = ""

    # Scan roots
    primary_project_root: str = ""
    additional_project_roots: str = ""

    @property
    def all_project_roots(self) -> list[str]:
        roots = []
        if self.primary_project_root:
            roots.append(self.primary_project_root)
        if self.additional_project_roots:
            roots.extend(
                r.strip()
                for r in self.additional_project_roots.split(",")
                if r.strip()
            )
        return roots

    # Worker configuration
    scan_workers: int = 4
    scan_heartbeat_interval_seconds: int = 10
    scan_checkpoint_interval_seconds: int = 30
    scan_checkpoint_items: int = 50
    worker_stale_heartbeat_seconds: int = 60

    # App
    app_env: str = "development"
    log_level: str = "INFO"
    secret_key: str = "change-me-in-production"

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, v: str) -> str:
        return v.upper()


@lru_cache
def get_settings() -> Settings:
    return Settings()
