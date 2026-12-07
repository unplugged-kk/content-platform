"""Pydantic v2 API schemas for Reel Factory."""
from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class WorkspaceCreate(BaseModel):
    name: str = Field(min_length=1, max_length=160)
    slug: str = Field(min_length=1, max_length=100)


class CreatorProfileCreate(BaseModel):
    workspace_id: str
    display_name: str = Field(min_length=1, max_length=160)
    niche: str = Field(min_length=1, max_length=200)
    target_audience: str = Field(min_length=1)
    voice_tone: str = "clear, grounded, practical"
    languages: list[str] = Field(default_factory=lambda: ["en"])


class ContentPillarCreate(BaseModel):
    workspace_id: str
    name: str = Field(min_length=1, max_length=160)
    description: str = ""


class SocialAccountCreate(BaseModel):
    workspace_id: str
    platform: Literal["instagram", "youtube"] = "instagram"
    handle: str = Field(min_length=1, max_length=120)
    external_account_id: str | None = None


class IdeaCreate(BaseModel):
    workspace_id: str
    creator_profile_id: str | None = None
    pillar_id: str | None = None
    title: str = Field(min_length=1, max_length=240)
    raw_input: str = Field(min_length=1)
    source_type: Literal["idea", "url", "topic", "transcript", "campaign"] = "idea"
    language: str = "en"
    target_platform: Literal["instagram", "youtube"] = "instagram"
    target_duration_sec: int = Field(default=30, ge=5, le=180)
    scheduled_for: datetime | None = None


class ResearchSourceCreate(BaseModel):
    title: str = Field(min_length=1, max_length=240)
    url: str | None = None
    source_kind: Literal["observed_fact", "assumption", "reference"] = "reference"
    summary: str = Field(min_length=1)
    verified: bool = False


class ScriptUpdateRequest(BaseModel):
    hook_text: str = Field(min_length=1)
    context_text: str = ""
    main_message: str = Field(min_length=1)
    cta_text: str = ""
    beats: list[dict[str, Any]] | None = None


class ApprovalRequest(BaseModel):
    target_type: Literal["script", "final_publish"]
    target_id: str
    content_digest: str
    decision: Literal["APPROVED", "CHANGES_REQUESTED", "REJECTED"]
    actor: str = Field(min_length=1, max_length=120)
    note: str = ""


class PublishRequest(BaseModel):
    render_id: str
    caption_id: str | None = None
    approval_id: str
    social_account_id: str | None = None
    platform: Literal["instagram", "youtube"] = "instagram"
    idempotency_key: str = Field(min_length=4, max_length=80)
    dry_run: bool = True
    scheduled_for: datetime | None = None


class AnalyticsIngestRequest(BaseModel):
    publication_id: str
    platform: Literal["instagram", "youtube"] = "instagram"
    source_classification: Literal["OBSERVED", "ESTIMATED", "DERIVED", "UNAVAILABLE"] = "OBSERVED"
    views: int | None = Field(default=None, ge=0)
    reach: int | None = Field(default=None, ge=0)
    likes: int | None = Field(default=None, ge=0)
    comments: int | None = Field(default=None, ge=0)
    shares: int | None = Field(default=None, ge=0)
    saves: int | None = Field(default=None, ge=0)
    follower_growth: int | None = None
    avg_watch_time_sec: float | None = Field(default=None, ge=0.0)


class RunPipelineRequest(BaseModel):
    renderer: Literal["ffmpeg", "hyperframes"] = "ffmpeg"
    auto_render: bool = True
