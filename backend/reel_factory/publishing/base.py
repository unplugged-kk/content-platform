"""Platform-neutral social publishing adapter contract."""
from __future__ import annotations

import abc
from dataclasses import dataclass
from typing import Any


@dataclass
class PublishPayload:
    render_id: str
    media_path: str
    caption: str
    artifact_digest: str
    width: int
    height: int
    duration_sec: float
    idempotency_key: str
    account_id: str | None = None
    dry_run: bool = True


class PlatformAdapter(abc.ABC):
    platform_name: str = "base"

    @abc.abstractmethod
    def capabilities(self) -> dict[str, Any]:
        ...

    @abc.abstractmethod
    def validate_connection(self) -> dict[str, Any]:
        ...

    @abc.abstractmethod
    def validate_media(self, payload: PublishPayload) -> list[str]:
        ...

    @abc.abstractmethod
    def publish(self, payload: PublishPayload) -> dict[str, Any]:
        ...

    @abc.abstractmethod
    def get_status(self, remote_post_id: str) -> dict[str, Any]:
        ...

    @abc.abstractmethod
    def get_metrics(self, remote_post_id: str) -> dict[str, Any]:
        ...
