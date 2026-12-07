"""Application configuration and secret-redacting logging utilities."""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from pydantic_settings import BaseSettings, SettingsConfigDict

SECRET_KEY_PATTERN = re.compile(r"(token|secret|password|authorization|api_key|credential)", re.IGNORECASE)


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="REEL_FACTORY_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    env: str = "development"
    database_url: str = "sqlite:///./data/reel_factory.db"
    media_root: Path = Path("./data/media")
    log_level: str = "INFO"

    # Creative Engineering Hub (opt-in, fail-closed)
    ceh_enabled: bool = False
    ceh_catalog_path: str | None = "../creative-engineering-hub/integrations/video-factory/catalog-v2.json"
    ceh_trusted_digest: str | None = None

    # Video Factory read-only adapter bridge
    video_factory_path: str = "../video-factory"

    # AI & Speech Providers (local-first by default)
    ai_provider: str = "local"
    tts_provider: str = "local"
    allow_paid_providers: bool = False

    # Instagram Publishing (disabled by default)
    instagram_enabled: bool = False
    instagram_api_base: str = "https://graph.facebook.com/v21.0"
    instagram_access_token: str | None = None
    instagram_account_id: str | None = None


def redact_secrets(data: Any) -> Any:
    """Recursively redact secret-looking fields before logging or auditing."""
    if isinstance(data, dict):
        return {
            k: ("[REDACTED]" if SECRET_KEY_PATTERN.search(str(k)) else redact_secrets(v))
            for k, v in data.items()
        }
    if isinstance(data, list):
        return [redact_secrets(item) for item in data]
    return data


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


settings = Settings()
