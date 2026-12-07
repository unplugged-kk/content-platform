"""Instagram Graph API publishing adapter (approval-bound, idempotent, mock-testable)."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import httpx

from ..config import settings
from .base import PlatformAdapter, PublishPayload


class InstagramPlatformAdapter(PlatformAdapter):
    platform_name = "instagram"

    def __init__(
        self,
        *,
        enabled: bool | None = None,
        api_base: str | None = None,
        access_token: str | None = None,
        account_id: str | None = None,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.enabled = settings.instagram_enabled if enabled is None else enabled
        self.api_base = (api_base or settings.instagram_api_base).rstrip("/")
        self.access_token = access_token if access_token is not None else settings.instagram_access_token
        self.account_id = account_id if account_id is not None else settings.instagram_account_id
        self._client = http_client

    def capabilities(self) -> dict[str, Any]:
        return {
            "platform": self.platform_name,
            "supported_formats": ["REELS"],
            "aspect_ratio": "9:16",
            "recommended_resolution": "1080x1920",
            "max_duration_sec": 90,
            "max_caption_chars": 2200,
            "supports_dry_run": True,
            "live_publish_enabled": self.enabled,
            "requires_human_approval": True,
            "official_api": "Instagram Graph API (Meta)",
        }

    def validate_connection(self) -> dict[str, Any]:
        if not self.enabled:
            return {
                "connected": False,
                "mode": "disabled",
                "reason": "REEL_FACTORY_INSTAGRAM_ENABLED is false; dry-run and mocked publishing only.",
            }
        if not self.access_token or not self.account_id:
            return {
                "connected": False,
                "mode": "missing_credentials",
                "reason": "Access token and Instagram Business account ID are required.",
            }
        return {"connected": True, "mode": "configured", "account_id": self.account_id}

    def validate_media(self, payload: PublishPayload) -> list[str]:
        errors: list[str] = []
        if not Path(payload.media_path).exists():
            errors.append(f"Media file does not exist: {payload.media_path}")
        if payload.width <= 0 or payload.height <= 0:
            errors.append("Invalid video dimensions")
        elif abs((payload.width / payload.height) - (9 / 16)) > 0.05:
            errors.append(f"Aspect ratio {payload.width}x{payload.height} is not 9:16 vertical")
        if payload.duration_sec < 3.0 or payload.duration_sec > 90.0:
            errors.append(f"Duration {payload.duration_sec}s outside Instagram Reels 3s..90s bounds")
        if len(payload.caption) > 2200:
            errors.append("Caption exceeds 2,200 characters")
        return errors

    def publish(self, payload: PublishPayload) -> dict[str, Any]:
        validation_errors = self.validate_media(payload)
        if validation_errors:
            return {
                "status": "FAILED",
                "errors": validation_errors,
                "remote_post_id": None,
                "remote_permalink": None,
            }

        if payload.dry_run or not self.enabled:
            return {
                "status": "DRY_RUN",
                "remote_post_id": f"ig_dryrun_{payload.idempotency_key[:12]}",
                "remote_permalink": None,
                "note": "Validated payload without calling external Meta API.",
            }

        if not self.access_token or not self.account_id:
            return {
                "status": "FAILED",
                "errors": ["Instagram credentials not configured"],
                "remote_post_id": None,
                "remote_permalink": None,
            }

        client = self._client or httpx.Client(timeout=20.0)
        close_after = self._client is None
        try:
            # Step 1: Create Reels media container
            create_resp = client.post(
                f"{self.api_base}/{self.account_id}/media",
                json={
                    "media_type": "REELS",
                    "caption": payload.caption,
                    "access_token": self.access_token,
                },
            )
            create_resp.raise_for_status()
            container_id = create_resp.json().get("id")
            if not container_id:
                return {"status": "FAILED", "errors": ["Missing container id from Graph API"], "remote_post_id": None}

            # Step 2: Publish container
            pub_resp = client.post(
                f"{self.api_base}/{self.account_id}/media_publish",
                json={"creation_id": container_id, "access_token": self.access_token},
            )
            pub_resp.raise_for_status()
            media_id = pub_resp.json().get("id")
            return {
                "status": "PUBLISHED",
                "remote_post_id": media_id,
                "remote_permalink": f"https://www.instagram.com/reel/{media_id}/" if media_id else None,
                "container_id": container_id,
            }
        except httpx.TimeoutException:
            # Never blind-retry after an ambiguous remote call
            return {
                "status": "UNKNOWN",
                "errors": ["Timeout communicating with Instagram Graph API; reconcile before retrying."],
                "remote_post_id": None,
                "remote_permalink": None,
            }
        except httpx.HTTPError as exc:
            return {
                "status": "FAILED",
                "errors": [f"Graph API error: {exc}"],
                "remote_post_id": None,
                "remote_permalink": None,
            }
        finally:
            if close_after:
                client.close()

    def get_status(self, remote_post_id: str) -> dict[str, Any]:
        if remote_post_id.startswith("ig_dryrun_"):
            return {"remote_post_id": remote_post_id, "status": "DRY_RUN"}
        return {"remote_post_id": remote_post_id, "status": "UNVERIFIED_OFFLINE"}

    def get_metrics(self, remote_post_id: str) -> dict[str, Any]:
        return {
            "remote_post_id": remote_post_id,
            "source_classification": "UNAVAILABLE",
            "note": "Connect authorized Instagram Graph API insights or ingest observed snapshots via API.",
        }
