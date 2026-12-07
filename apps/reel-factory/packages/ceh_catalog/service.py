"""High-level CEH integration service for Reel Factory."""
from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from .contract import SCHEMA, load_catalog, select_capabilities

NATIVE_CAPABILITIES = [
    "idea-intake",
    "research-synthesis",
    "hook-diagnostics",
    "script-generation",
    "editorial-critique",
    "storyboard-planning",
    "ffmpeg-vertical-render",
    "technical-audio-visual-qa",
    "version-bound-approval",
    "observed-analytics",
]


@dataclass
class CEHIntegrationStatus:
    enabled: bool
    available: bool
    schema: str = SCHEMA
    catalog_path: str | None = None
    catalog_digest: str | None = None
    entry_count: int = 0
    is_empty: bool = True
    errors: list[str] = field(default_factory=list)
    native_capabilities: list[str] = field(default_factory=lambda: list(NATIVE_CAPABILITIES))
    mode: str = "degraded_native"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class CEHIntegrationService:
    """Read-only CEH catalog consumer that degrades gracefully when disabled or empty."""

    def __init__(
        self,
        *,
        enabled: bool = False,
        catalog_path: Path | str | None = None,
        trusted_digest: str | None = None,
    ) -> None:
        self.enabled = enabled
        self.catalog_path = Path(catalog_path) if catalog_path else None
        self.trusted_digest = trusted_digest

    def status(self) -> CEHIntegrationStatus:
        loaded = load_catalog(
            self.catalog_path,
            enabled=self.enabled,
            expected_digest=self.trusted_digest,
        )
        available = bool(loaded["available"])
        entries = loaded["entries"]
        if not self.enabled:
            mode = "disabled_native_only"
        elif not available:
            mode = "unavailable_fail_closed"
        elif not entries:
            mode = "connected_empty_catalog"
        else:
            mode = "connected_active"

        return CEHIntegrationStatus(
            enabled=self.enabled,
            available=available,
            catalog_path=str(self.catalog_path) if self.catalog_path else None,
            catalog_digest=loaded["digest"],
            entry_count=len(entries),
            is_empty=len(entries) == 0,
            errors=loaded["errors"],
            mode=mode,
        )

    def list_capabilities(self) -> dict[str, Any]:
        loaded = load_catalog(
            self.catalog_path,
            enabled=self.enabled,
            expected_digest=self.trusted_digest,
        )
        return {
            "status": self.status().to_dict(),
            "ceh_entries": [
                {
                    "id": e["id"],
                    "name": e["name"],
                    "version": e["version"],
                    "capabilities": e["capabilities"],
                    "renderers": e["renderers"],
                    "skills": e["skills"],
                    "licence": e["licence"]["spdx"],
                    "digest": e["digest"],
                }
                for e in loaded["entries"]
            ],
            "native_capabilities": list(NATIVE_CAPABILITIES),
        }

    def resolve_for_job(
        self,
        *,
        task: str,
        renderer: str = "ffmpeg",
        environment: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Return provenance snapshot and capability selection for a production job."""
        loaded = load_catalog(
            self.catalog_path,
            enabled=self.enabled,
            expected_digest=self.trusted_digest,
        )
        if not loaded["available"]:
            return {
                "ceh_available": False,
                "catalog_digest": None,
                "selected": [],
                "rejected": [],
                "errors": loaded["errors"],
                "fallback": "native_capabilities_only",
            }
        selection = select_capabilities(
            loaded["catalog"],
            task=task,
            renderer=renderer,
            **(environment or {}),
        )
        return {
            "ceh_available": True,
            "catalog_digest": loaded["digest"],
            "selected": selection["selected"],
            "rejected": selection["rejected"],
            "errors": selection["errors"],
            "fallback": "native_capabilities_only" if not selection["selected"] else None,
        }
