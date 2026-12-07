"""Relational domain model for Reel Factory."""
from __future__ import annotations

import hashlib
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from .db import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:12]}"


def compute_content_digest(payload: dict[str, Any]) -> str:
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


class Workspace(Base):
    __tablename__ = "workspaces"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("ws"))
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    slug: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CreatorProfile(Base):
    __tablename__ = "creator_profiles"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("cp"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    display_name: Mapped[str] = mapped_column(String(160), nullable=False)
    niche: Mapped[str] = mapped_column(String(200), nullable=False)
    target_audience: Mapped[str] = mapped_column(Text, nullable=False)
    voice_tone: Mapped[str] = mapped_column(String(200), default="clear, grounded, practical")
    languages: Mapped[list[str]] = mapped_column(JSON, default=lambda: ["en"])
    brand_palette: Mapped[dict[str, Any]] = mapped_column(
        JSON, default=lambda: {"bg": "#0F172A", "fg": "#F8FAFC", "accent": "#38BDF8"}
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ContentPillar(Base):
    __tablename__ = "content_pillars"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("pil"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    description: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class SocialAccount(Base):
    __tablename__ = "social_accounts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("acc"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(40), nullable=False)  # instagram, youtube
    handle: Mapped[str] = mapped_column(String(120), nullable=False)
    external_account_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    connection_status: Mapped[str] = mapped_column(String(40), default="disconnected")
    capabilities: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Campaign(Base):
    __tablename__ = "campaigns"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("cmp"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    name: Mapped[str] = mapped_column(String(160), nullable=False)
    goal: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(40), default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ContentIdea(Base):
    __tablename__ = "content_ideas"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("idea"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    creator_profile_id: Mapped[str | None] = mapped_column(ForeignKey("creator_profiles.id"), nullable=True)
    pillar_id: Mapped[str | None] = mapped_column(ForeignKey("content_pillars.id"), nullable=True)
    campaign_id: Mapped[str | None] = mapped_column(ForeignKey("campaigns.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    raw_input: Mapped[str] = mapped_column(Text, nullable=False)
    source_type: Mapped[str] = mapped_column(String(40), default="idea")  # idea, url, topic, transcript
    language: Mapped[str] = mapped_column(String(20), default="en")
    target_platform: Mapped[str] = mapped_column(String(40), default="instagram")
    target_duration_sec: Mapped[int] = mapped_column(Integer, default=30)
    priority_score: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(40), default="intake")
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ResearchSource(Base):
    __tablename__ = "research_sources"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("src"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    source_kind: Mapped[str] = mapped_column(String(40), default="reference")  # observed_fact, assumption, reference
    summary: Mapped[str] = mapped_column(Text, nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ContentBrief(Base):
    __tablename__ = "content_briefs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("brf"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    core_angle: Mapped[str] = mapped_column(Text, nullable=False)
    audience_need: Mapped[str] = mapped_column(Text, nullable=False)
    key_points: Mapped[list[str]] = mapped_column(JSON, default=list)
    recommended_format: Mapped[str] = mapped_column(String(80), default="vertical_explainer_9x16")
    evidence_ids: Mapped[list[str]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class HookVariant(Base):
    __tablename__ = "hook_variants"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("hook"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    pattern: Mapped[str] = mapped_column(String(80), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    diagnostic_score: Mapped[float] = mapped_column(Float, nullable=False)
    dimensions: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    weaknesses: Mapped[list[str]] = mapped_column(JSON, default=list)
    selected: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ScriptVersion(Base):
    __tablename__ = "script_versions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("scr"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    hook_text: Mapped[str] = mapped_column(Text, nullable=False)
    context_text: Mapped[str] = mapped_column(Text, default="")
    main_message: Mapped[str] = mapped_column(Text, nullable=False)
    cta_text: Mapped[str] = mapped_column(Text, default="")
    beats: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    full_narration: Mapped[str] = mapped_column(Text, nullable=False)
    estimated_duration_sec: Mapped[float] = mapped_column(Float, default=30.0)
    critic_feedback: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    content_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    provenance: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Storyboard(Base):
    __tablename__ = "storyboards"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("sb"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    script_version_id: Mapped[str] = mapped_column(ForeignKey("script_versions.id"), nullable=False)
    version: Mapped[int] = mapped_column(Integer, default=1)
    visual_style: Mapped[str] = mapped_column(String(80), default="kinetic_typography")
    scenes: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    safe_zone_profile: Mapped[str] = mapped_column(String(60), default="instagram_reels_9x16_v1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Asset(Base):
    __tablename__ = "assets"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("ast"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    kind: Mapped[str] = mapped_column(String(40), nullable=False)  # video, image, audio, font, cover, template
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    licence_spdx: Mapped[str] = mapped_column(String(80), default="ORIGINAL")
    attribution: Mapped[str] = mapped_column(String(240), default="Creator original")
    commercial_ok: Mapped[bool] = mapped_column(Boolean, default=True)
    tags: Mapped[list[str]] = mapped_column(JSON, default=list)
    metadata_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class CaptionRecord(Base):
    __tablename__ = "captions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("cap"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    script_version_id: Mapped[str | None] = mapped_column(ForeignKey("script_versions.id"), nullable=True)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    preview_first_125: Mapped[str] = mapped_column(String(140), nullable=False)
    hashtags: Mapped[list[str]] = mapped_column(JSON, default=list)
    disclosure: Mapped[str | None] = mapped_column(String(200), nullable=True)
    lint_report: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Render(Base):
    __tablename__ = "renders"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("rnd"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    script_version_id: Mapped[str] = mapped_column(ForeignKey("script_versions.id"), nullable=False)
    storyboard_id: Mapped[str | None] = mapped_column(ForeignKey("storyboards.id"), nullable=True)
    renderer: Mapped[str] = mapped_column(String(60), default="ffmpeg")
    status: Mapped[str] = mapped_column(String(40), default="SUCCEEDED")
    project_dir: Mapped[str] = mapped_column(String(500), nullable=False)
    output_mp4_path: Mapped[str] = mapped_column(String(500), nullable=False)
    preview_mp4_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    cover_png_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    subtitles_srt_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    manifest_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    duration_sec: Mapped[float] = mapped_column(Float, default=0.0)
    width: Mapped[int] = mapped_column(Integer, default=1080)
    height: Mapped[int] = mapped_column(Integer, default=1920)
    artifact_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    ceh_catalog_digest: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class QualityReport(Base):
    __tablename__ = "quality_reports"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("qa"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    render_id: Mapped[str] = mapped_column(ForeignKey("renders.id"), nullable=False)
    overall_status: Mapped[str] = mapped_column(String(20), nullable=False)  # PASS, WARN, FAIL, UNKNOWN
    blocks_approval: Mapped[bool] = mapped_column(Boolean, default=False)
    checks: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class WorkflowRun(Base):
    __tablename__ = "workflow_runs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("run"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="PENDING")
    current_stage: Mapped[str | None] = mapped_column(String(60), nullable=True)
    ceh_snapshot: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    total_cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)


class WorkflowStage(Base):
    __tablename__ = "workflow_stages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("stg"))
    run_id: Mapped[str] = mapped_column(ForeignKey("workflow_runs.id"), nullable=False)
    stage_name: Mapped[str] = mapped_column(String(60), nullable=False)
    stage_order: Mapped[int] = mapped_column(Integer, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="PENDING")
    approval_required: Mapped[bool] = mapped_column(Boolean, default=False)
    attempts: Mapped[int] = mapped_column(Integer, default=0)
    duration_ms: Mapped[int] = mapped_column(Integer, default=0)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    inputs_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    outputs_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    logs: Mapped[list[str]] = mapped_column(JSON, default=list)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class Approval(Base):
    __tablename__ = "approvals"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("apr"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    target_type: Mapped[str] = mapped_column(String(40), nullable=False)  # script, final_publish
    target_id: Mapped[str] = mapped_column(String(32), nullable=False)
    content_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    decision: Mapped[str] = mapped_column(String(30), nullable=False)  # APPROVED, CHANGES_REQUESTED, REJECTED, INVALIDATED
    actor: Mapped[str] = mapped_column(String(120), nullable=False)
    note: Mapped[str] = mapped_column(Text, default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Publication(Base):
    __tablename__ = "publications"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("pub"))
    idea_id: Mapped[str] = mapped_column(ForeignKey("content_ideas.id"), nullable=False)
    render_id: Mapped[str] = mapped_column(ForeignKey("renders.id"), nullable=False)
    caption_id: Mapped[str | None] = mapped_column(ForeignKey("captions.id"), nullable=True)
    approval_id: Mapped[str] = mapped_column(ForeignKey("approvals.id"), nullable=False)
    social_account_id: Mapped[str | None] = mapped_column(ForeignKey("social_accounts.id"), nullable=True)
    platform: Mapped[str] = mapped_column(String(40), default="instagram")
    idempotency_key: Mapped[str] = mapped_column(String(80), unique=True, nullable=False)
    status: Mapped[str] = mapped_column(String(40), default="DRAFT")  # DRAFT, SCHEDULED, PUBLISHED, DRY_RUN, FAILED, UNKNOWN
    remote_post_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    remote_permalink: Mapped[str | None] = mapped_column(String(500), nullable=True)
    payload_digest: Mapped[str] = mapped_column(String(64), nullable=False)
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    response_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AnalyticsSnapshot(Base):
    __tablename__ = "analytics_snapshots"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("anl"))
    publication_id: Mapped[str] = mapped_column(ForeignKey("publications.id"), nullable=False)
    platform: Mapped[str] = mapped_column(String(40), default="instagram")
    source_classification: Mapped[str] = mapped_column(String(20), default="OBSERVED")  # OBSERVED, ESTIMATED, DERIVED, UNAVAILABLE
    views: Mapped[int | None] = mapped_column(Integer, nullable=True)
    reach: Mapped[int | None] = mapped_column(Integer, nullable=True)
    likes: Mapped[int | None] = mapped_column(Integer, nullable=True)
    comments: Mapped[int | None] = mapped_column(Integer, nullable=True)
    shares: Mapped[int | None] = mapped_column(Integer, nullable=True)
    saves: Mapped[int | None] = mapped_column(Integer, nullable=True)
    follower_growth: Mapped[int | None] = mapped_column(Integer, nullable=True)
    avg_watch_time_sec: Mapped[float | None] = mapped_column(Float, nullable=True)
    engagement_rate: Mapped[float | None] = mapped_column(Float, nullable=True)
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Experiment(Base):
    __tablename__ = "experiments"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("exp"))
    workspace_id: Mapped[str] = mapped_column(ForeignKey("workspaces.id"), nullable=False)
    hypothesis: Mapped[str] = mapped_column(Text, nullable=False)
    dimension: Mapped[str] = mapped_column(String(80), nullable=False)  # hook_pattern, duration, pillar, posting_time
    status: Mapped[str] = mapped_column(String(30), default="PROPOSED")
    evidence_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AgentExecution(Base):
    __tablename__ = "agent_executions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("agx"))
    run_id: Mapped[str | None] = mapped_column(ForeignKey("workflow_runs.id"), nullable=True)
    idea_id: Mapped[str | None] = mapped_column(ForeignKey("content_ideas.id"), nullable=True)
    agent_name: Mapped[str] = mapped_column(String(80), nullable=False)
    provider: Mapped[str] = mapped_column(String(60), default="local")
    model: Mapped[str] = mapped_column(String(120), default="deterministic-v1")
    prompt_version: Mapped[str] = mapped_column(String(40), default="v1")
    input_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    output_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    tokens_in: Mapped[int | None] = mapped_column(Integer, nullable=True)
    tokens_out: Mapped[int | None] = mapped_column(Integer, nullable=True)
    cost_usd: Mapped[float] = mapped_column(Float, default=0.0)
    latency_ms: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AuditEvent(Base):
    __tablename__ = "audit_events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=lambda: new_id("aud"))
    actor: Mapped[str] = mapped_column(String(120), default="system")
    action: Mapped[str] = mapped_column(String(120), nullable=False)
    entity_type: Mapped[str] = mapped_column(String(60), nullable=False)
    entity_id: Mapped[str] = mapped_column(String(64), nullable=False)
    details: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
