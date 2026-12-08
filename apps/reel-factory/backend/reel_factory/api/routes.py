"""REST + SSE API routes for Reel Factory."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from ceh_catalog import CEHIntegrationService
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from ..analytics import compute_analytics_summary, compute_engagement_rate
from ..config import redact_secrets, settings
from ..db import get_db
from ..media import HyperFramesRendererAdapter
from ..models import (
    AnalyticsSnapshot,
    Approval,
    AuditEvent,
    CaptionRecord,
    ContentBrief,
    ContentIdea,
    ContentPillar,
    CreatorProfile,
    HookVariant,
    Publication,
    QualityReport,
    Render,
    ResearchSource,
    ScriptVersion,
    SocialAccount,
    Storyboard,
    WorkflowRun,
    WorkflowStage,
    Workspace,
    compute_content_digest,
    utcnow,
)
from ..publishing import InstagramPlatformAdapter, PublishPayload
from ..schemas import (
    AnalyticsIngestRequest,
    ApprovalRequest,
    ContentPillarCreate,
    CreatorProfileCreate,
    IdeaCreate,
    PublishRequest,
    ResearchSourceCreate,
    RunPipelineRequest,
    ScriptUpdateRequest,
    SocialAccountCreate,
    WorkspaceCreate,
)
from ..workflow import LocalWorkflowEngine, invalidate_approvals_for_idea

router = APIRouter(prefix="/api/v1", tags=["reel-factory"])


def _row_dict(obj: Any) -> dict[str, Any]:
    out = {}
    for col in obj.__table__.columns:
        val = getattr(obj, col.name)
        out[col.name] = val.isoformat() if hasattr(val, "isoformat") else val
    return out


def _get_ceh_service() -> CEHIntegrationService:
    return CEHIntegrationService(
        enabled=settings.ceh_enabled,
        catalog_path=settings.ceh_catalog_path,
        trusted_digest=settings.ceh_trusted_digest,
    )


def _get_workflow_engine() -> LocalWorkflowEngine:
    return LocalWorkflowEngine(ceh_service=_get_ceh_service())


def _get_instagram_adapter() -> InstagramPlatformAdapter:
    return InstagramPlatformAdapter()


# --- Health & Overview ---


@router.get("/health")
def health() -> dict[str, Any]:
    ceh = _get_ceh_service().status()
    return {
        "status": "ok",
        "service": "reel-factory",
        "env": settings.env,
        "ceh_mode": ceh.mode,
    }


@router.get("/overview")
def overview(db: Session = Depends(get_db)) -> dict[str, Any]:
    ideas = db.query(ContentIdea).all()
    runs = db.query(WorkflowRun).order_by(WorkflowRun.started_at.desc()).limit(10).all()
    pubs = db.query(Publication).order_by(Publication.created_at.desc()).limit(10).all()
    ready_for_review = [i for i in ideas if i.status == "awaiting_approval"]
    failed_runs = db.query(WorkflowRun).filter(WorkflowRun.status == "FAILED").count()
    ceh_status = _get_ceh_service().status().to_dict()
    analytics = compute_analytics_summary(db)
    return {
        "counts": {
            "total_ideas": len(ideas),
            "ready_for_review": len(ready_for_review),
            "total_runs": db.query(WorkflowRun).count(),
            "failed_runs": failed_runs,
            "published": db.query(Publication).filter(Publication.status.in_(["PUBLISHED", "DRY_RUN"])).count(),
        },
        "recent_runs": [_row_dict(r) for r in runs],
        "recent_publications": [_row_dict(p) for p in pubs],
        "ceh_status": ceh_status,
        "analytics_summary": analytics,
    }


# --- Workspaces, Profiles, Pillars, Social Accounts ---


@router.post("/workspaces", status_code=status.HTTP_201_CREATED)
def create_workspace(payload: WorkspaceCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    existing = db.query(Workspace).filter(Workspace.slug == payload.slug).first()
    if existing:
        raise HTTPException(status_code=409, detail="Workspace slug already exists")
    ws = Workspace(name=payload.name, slug=payload.slug)
    db.add(ws)
    db.commit()
    db.refresh(ws)
    return _row_dict(ws)


@router.get("/workspaces")
def list_workspaces(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_row_dict(w) for w in db.query(Workspace).all()]


@router.post("/profiles", status_code=status.HTTP_201_CREATED)
def create_profile(payload: CreatorProfileCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(Workspace, payload.workspace_id):
        raise HTTPException(status_code=404, detail="Workspace not found")
    prof = CreatorProfile(**payload.model_dump())
    db.add(prof)
    db.commit()
    db.refresh(prof)
    return _row_dict(prof)


@router.get("/profiles")
def list_profiles(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_row_dict(p) for p in db.query(CreatorProfile).all()]


@router.post("/pillars", status_code=status.HTTP_201_CREATED)
def create_pillar(payload: ContentPillarCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(Workspace, payload.workspace_id):
        raise HTTPException(status_code=404, detail="Workspace not found")
    pil = ContentPillar(**payload.model_dump())
    db.add(pil)
    db.commit()
    db.refresh(pil)
    return _row_dict(pil)


@router.get("/pillars")
def list_pillars(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_row_dict(p) for p in db.query(ContentPillar).all()]


@router.post("/social-accounts", status_code=status.HTTP_201_CREATED)
def create_social_account(payload: SocialAccountCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(Workspace, payload.workspace_id):
        raise HTTPException(status_code=404, detail="Workspace not found")
    acc = SocialAccount(
        workspace_id=payload.workspace_id,
        platform=payload.platform,
        handle=payload.handle,
        external_account_id=payload.external_account_id,
        connection_status="configured" if payload.external_account_id else "disconnected",
        capabilities=_get_instagram_adapter().capabilities() if payload.platform == "instagram" else {},
    )
    db.add(acc)
    db.commit()
    db.refresh(acc)
    return _row_dict(acc)


@router.get("/social-accounts")
def list_social_accounts(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return [_row_dict(a) for a in db.query(SocialAccount).all()]


# --- Ideas & Research ---


@router.post("/ideas", status_code=status.HTTP_201_CREATED)
def create_idea(payload: IdeaCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(Workspace, payload.workspace_id):
        raise HTTPException(status_code=404, detail="Workspace not found")
    idea = ContentIdea(**payload.model_dump())
    db.add(idea)
    db.commit()
    db.refresh(idea)
    return _row_dict(idea)


@router.get("/ideas")
def list_ideas(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    ideas = db.query(ContentIdea).order_by(ContentIdea.created_at.desc()).all()
    return [_row_dict(i) for i in ideas]


@router.post("/ideas/{idea_id}/sources", status_code=status.HTTP_201_CREATED)
def add_research_source(idea_id: str, payload: ResearchSourceCreate, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(ContentIdea, idea_id):
        raise HTTPException(status_code=404, detail="Idea not found")
    src = ResearchSource(idea_id=idea_id, **payload.model_dump())
    db.add(src)
    db.commit()
    db.refresh(src)
    return _row_dict(src)


@router.get("/ideas/{idea_id}/studio")
def get_idea_studio(idea_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    idea = db.get(ContentIdea, idea_id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")
    sources = db.query(ResearchSource).filter(ResearchSource.idea_id == idea_id).all()
    briefs = db.query(ContentBrief).filter(ContentBrief.idea_id == idea_id).order_by(ContentBrief.version.desc()).all()
    hooks = db.query(HookVariant).filter(HookVariant.idea_id == idea_id).order_by(HookVariant.diagnostic_score.desc()).all()
    scripts = db.query(ScriptVersion).filter(ScriptVersion.idea_id == idea_id).order_by(ScriptVersion.version.desc()).all()
    storyboards = db.query(Storyboard).filter(Storyboard.idea_id == idea_id).order_by(Storyboard.created_at.desc()).all()
    renders = db.query(Render).filter(Render.idea_id == idea_id).order_by(Render.created_at.desc()).all()
    qa_reports = db.query(QualityReport).filter(QualityReport.idea_id == idea_id).order_by(QualityReport.created_at.desc()).all()
    captions = db.query(CaptionRecord).filter(CaptionRecord.idea_id == idea_id).order_by(CaptionRecord.created_at.desc()).all()
    approvals = db.query(Approval).filter(Approval.idea_id == idea_id).order_by(Approval.created_at.desc()).all()
    publications = db.query(Publication).filter(Publication.idea_id == idea_id).order_by(Publication.created_at.desc()).all()
    return {
        "idea": _row_dict(idea),
        "sources": [_row_dict(s) for s in sources],
        "briefs": [_row_dict(b) for b in briefs],
        "hooks": [_row_dict(h) for h in hooks],
        "scripts": [_row_dict(s) for s in scripts],
        "storyboards": [_row_dict(sb) for sb in storyboards],
        "renders": [_row_dict(r) for r in renders],
        "quality_reports": [_row_dict(q) for q in qa_reports],
        "captions": [_row_dict(c) for c in captions],
        "approvals": [_row_dict(a) for a in approvals],
        "publications": [_row_dict(p) for p in publications],
    }


@router.put("/ideas/{idea_id}/script")
def update_script_version(idea_id: str, payload: ScriptUpdateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Create a new immutable ScriptVersion and invalidate any prior approvals."""
    idea = db.get(ContentIdea, idea_id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")

    prev_count = db.query(ScriptVersion).filter(ScriptVersion.idea_id == idea_id).count()
    beats = payload.beats or [
        {"index": 1, "label": "Hook", "duration_sec": 4.0, "on_screen_text": payload.hook_text, "narration": payload.hook_text},
        {"index": 2, "label": "Main", "duration_sec": 12.0, "on_screen_text": payload.main_message[:60], "narration": payload.main_message},
        {"index": 3, "label": "CTA", "duration_sec": 4.0, "on_screen_text": payload.cta_text, "narration": payload.cta_text},
    ]
    full_narration = " ".join(
        p.strip() for p in (payload.hook_text, payload.context_text, payload.main_message, payload.cta_text) if p.strip()
    )
    digest_val = compute_content_digest(
        {
            "hook_text": payload.hook_text,
            "context_text": payload.context_text,
            "main_message": payload.main_message,
            "cta_text": payload.cta_text,
            "beats": beats,
        }
    )
    new_script = ScriptVersion(
        idea_id=idea_id,
        version=prev_count + 1,
        hook_text=payload.hook_text,
        context_text=payload.context_text,
        main_message=payload.main_message,
        cta_text=payload.cta_text,
        beats=beats,
        full_narration=full_narration,
        estimated_duration_sec=round(max(8.0, len(full_narration.split()) / 2.5), 1),
        content_digest=digest_val,
        provenance={"editor": "creator_manual_edit"},
    )
    db.add(new_script)
    invalidated = invalidate_approvals_for_idea(db, idea_id=idea_id, reason="script_edited")
    db.commit()
    db.refresh(new_script)
    return {"script": _row_dict(new_script), "invalidated_approvals": invalidated}


# --- Production Workflow Runs ---


@router.post("/ideas/{idea_id}/run")
def run_idea_pipeline(idea_id: str, payload: RunPipelineRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    engine = _get_workflow_engine()
    try:
        run = engine.start_production_run(
            db,
            idea_id=idea_id,
            renderer=payload.renderer,
            auto_render=payload.auto_render,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    stages = db.query(WorkflowStage).filter(WorkflowStage.run_id == run.id).order_by(WorkflowStage.stage_order.asc()).all()
    return {"run": _row_dict(run), "stages": [_row_dict(s) for s in stages]}


@router.get("/workflows")
def list_workflows(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    runs = db.query(WorkflowRun).order_by(WorkflowRun.started_at.desc()).all()
    out = []
    for run in runs:
        stages = db.query(WorkflowStage).filter(WorkflowStage.run_id == run.id).order_by(WorkflowStage.stage_order.asc()).all()
        out.append({"run": _row_dict(run), "stages": [_row_dict(s) for s in stages]})
    return out


@router.get("/workflows/{run_id}")
def get_workflow(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    run = db.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    stages = db.query(WorkflowStage).filter(WorkflowStage.run_id == run.id).order_by(WorkflowStage.stage_order.asc()).all()
    return {"run": _row_dict(run), "stages": [_row_dict(s) for s in stages]}


@router.post("/workflows/{run_id}/resume")
def resume_workflow(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    engine = _get_workflow_engine()
    try:
        run = engine.resume_run(db, run_id=run_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    stages = db.query(WorkflowStage).filter(WorkflowStage.run_id == run.id).order_by(WorkflowStage.stage_order.asc()).all()
    return {"run": _row_dict(run), "stages": [_row_dict(s) for s in stages]}


@router.get("/workflows/{run_id}/events")
def workflow_events_sse(run_id: str, db: Session = Depends(get_db)):
    run = db.get(WorkflowRun, run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Workflow run not found")
    stages = db.query(WorkflowStage).filter(WorkflowStage.run_id == run.id).order_by(WorkflowStage.stage_order.asc()).all()

    def _stream():
        payload = {"run": _row_dict(run), "stages": [_row_dict(s) for s in stages]}
        yield f"event: workflow_state\ndata: {json.dumps(payload)}\n\n"

    return StreamingResponse(_stream(), media_type="text/event-stream")


# --- Approvals & Publishing ---


@router.get("/approvals/queue")
def approval_queue(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    ideas = db.query(ContentIdea).filter(ContentIdea.status == "awaiting_approval").all()
    items = []
    for idea in ideas:
        latest_render = db.query(Render).filter(Render.idea_id == idea.id).order_by(Render.created_at.desc()).first()
        latest_qa = (
            db.query(QualityReport).filter(QualityReport.render_id == latest_render.id).order_by(QualityReport.created_at.desc()).first()
            if latest_render
            else None
        )
        latest_caption = db.query(CaptionRecord).filter(CaptionRecord.idea_id == idea.id).order_by(CaptionRecord.created_at.desc()).first()
        items.append(
            {
                "idea": _row_dict(idea),
                "render": _row_dict(latest_render) if latest_render else None,
                "quality_report": _row_dict(latest_qa) if latest_qa else None,
                "caption": _row_dict(latest_caption) if latest_caption else None,
            }
        )
    return items


@router.post("/ideas/{idea_id}/approvals", status_code=status.HTTP_201_CREATED)
def submit_approval(idea_id: str, payload: ApprovalRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    idea = db.get(ContentIdea, idea_id)
    if not idea:
        raise HTTPException(status_code=404, detail="Idea not found")

    if payload.target_type == "final_publish" and payload.decision == "APPROVED":
        render = db.get(Render, payload.target_id)
        if not render or render.idea_id != idea_id:
            raise HTTPException(status_code=404, detail="Target render not found for this idea")
        if render.artifact_digest != payload.content_digest:
            raise HTTPException(status_code=409, detail="Content digest mismatch; render has changed since review")
        qa = (
            db.query(QualityReport)
            .filter(QualityReport.render_id == render.id)
            .order_by(QualityReport.created_at.desc())
            .first()
        )
        if not qa or qa.blocks_approval:
            raise HTTPException(
                status_code=422,
                detail="Cannot approve render: missing QA report or critical QA gate failed/unknown.",
            )
    elif payload.target_type == "script" and payload.decision == "APPROVED":
        script = db.get(ScriptVersion, payload.target_id)
        if not script or script.idea_id != idea_id:
            raise HTTPException(status_code=404, detail="Target script version not found")
        if script.content_digest != payload.content_digest:
            raise HTTPException(status_code=409, detail="Script content digest mismatch")

    apr = Approval(
        idea_id=idea_id,
        target_type=payload.target_type,
        target_id=payload.target_id,
        content_digest=payload.content_digest,
        decision=payload.decision,
        actor=payload.actor,
        note=payload.note,
    )
    db.add(apr)
    if payload.target_type == "final_publish":
        idea.status = "approved" if payload.decision == "APPROVED" else "changes_requested"
    db.add(
        AuditEvent(
            actor=payload.actor,
            action=f"approval.{payload.decision.lower()}",
            entity_type=payload.target_type,
            entity_id=payload.target_id,
            details={"idea_id": idea_id, "content_digest": payload.content_digest},
        )
    )
    db.commit()
    db.refresh(apr)
    return _row_dict(apr)


@router.post("/ideas/{idea_id}/publish", status_code=status.HTTP_201_CREATED)
def publish_reel(idea_id: str, payload: PublishRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    # Idempotency check
    existing = db.query(Publication).filter(Publication.idempotency_key == payload.idempotency_key).first()
    if existing:
        return {"publication": _row_dict(existing), "idempotent_replay": True}

    idea = db.get(ContentIdea, idea_id)
    render = db.get(Render, payload.render_id)
    approval = db.get(Approval, payload.approval_id)
    if not idea or not render or render.idea_id != idea_id:
        raise HTTPException(status_code=404, detail="Idea or render not found")
    if not approval or approval.idea_id != idea_id or approval.decision != "APPROVED":
        raise HTTPException(status_code=403, detail="Valid APPROVED human approval required before publishing")
    if approval.target_id != render.id or approval.content_digest != render.artifact_digest:
        raise HTTPException(status_code=409, detail="Approval does not match this immutable render version")

    qa = (
        db.query(QualityReport)
        .filter(QualityReport.render_id == render.id)
        .order_by(QualityReport.created_at.desc())
        .first()
    )
    if not qa or qa.blocks_approval:
        raise HTTPException(status_code=422, detail="Critical QA gate blocks publication")

    caption_text = ""
    if payload.caption_id:
        cap = db.get(CaptionRecord, payload.caption_id)
        if cap:
            caption_text = cap.body

    adapter = _get_instagram_adapter()
    pub_payload = PublishPayload(
        render_id=render.id,
        media_path=render.output_mp4_path,
        caption=caption_text,
        artifact_digest=render.artifact_digest,
        width=render.width,
        height=render.height,
        duration_sec=render.duration_sec,
        idempotency_key=payload.idempotency_key,
        account_id=payload.social_account_id,
        dry_run=payload.dry_run,
    )
    result = adapter.publish(pub_payload)
    payload_digest = compute_content_digest(
        {
            "render_id": render.id,
            "artifact_digest": render.artifact_digest,
            "caption": caption_text,
            "platform": payload.platform,
        }
    )
    pub = Publication(
        idea_id=idea_id,
        render_id=render.id,
        caption_id=payload.caption_id,
        approval_id=approval.id,
        social_account_id=payload.social_account_id,
        platform=payload.platform,
        idempotency_key=payload.idempotency_key,
        status=result["status"],
        remote_post_id=result.get("remote_post_id"),
        remote_permalink=result.get("remote_permalink"),
        payload_digest=payload_digest,
        scheduled_for=payload.scheduled_for,
        published_at=utcnow() if result["status"] in ("PUBLISHED", "DRY_RUN") else None,
        response_json=redact_secrets(result),
    )
    db.add(pub)
    db.flush()
    if result["status"] in ("PUBLISHED", "DRY_RUN"):
        idea.status = "published"
    db.add(
        AuditEvent(
            actor=approval.actor,
            action="publication.executed",
            entity_type="publication",
            entity_id=pub.id,
            details={"platform": payload.platform, "status": result["status"], "dry_run": payload.dry_run},
        )
    )
    db.commit()
    db.refresh(pub)
    return {"publication": _row_dict(pub), "idempotent_replay": False}


# --- Analytics & Learning ---


@router.post("/analytics/ingest", status_code=status.HTTP_201_CREATED)
def ingest_analytics(payload: AnalyticsIngestRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    if not db.get(Publication, payload.publication_id):
        raise HTTPException(status_code=404, detail="Publication not found")
    er = compute_engagement_rate(
        reach=payload.reach,
        views=payload.views,
        likes=payload.likes,
        comments=payload.comments,
        shares=payload.shares,
        saves=payload.saves,
    )
    snap = AnalyticsSnapshot(
        publication_id=payload.publication_id,
        platform=payload.platform,
        source_classification=payload.source_classification,
        views=payload.views,
        reach=payload.reach,
        likes=payload.likes,
        comments=payload.comments,
        shares=payload.shares,
        saves=payload.saves,
        follower_growth=payload.follower_growth,
        avg_watch_time_sec=payload.avg_watch_time_sec,
        engagement_rate=er,
    )
    db.add(snap)
    db.commit()
    db.refresh(snap)
    return _row_dict(snap)


@router.get("/analytics/summary")
def analytics_summary(db: Session = Depends(get_db)) -> dict[str, Any]:
    return compute_analytics_summary(db)


@router.get("/analytics/snapshots")
def list_analytics_snapshots(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    snaps = db.query(AnalyticsSnapshot).order_by(AnalyticsSnapshot.captured_at.desc()).all()
    return [_row_dict(s) for s in snaps]


# --- Integrations, CEH, Skills, Media Serving ---


@router.get("/integrations/ceh")
def ceh_integration_status() -> dict[str, Any]:
    return _get_ceh_service().list_capabilities()


@router.get("/integrations/status")
def all_integrations_status() -> dict[str, Any]:
    return {
        "ceh": _get_ceh_service().status().to_dict(),
        "video_factory": HyperFramesRendererAdapter().detect_video_factory(),
        "instagram": {
            "connection": _get_instagram_adapter().validate_connection(),
            "capabilities": _get_instagram_adapter().capabilities(),
        },
    }


@router.get("/skills")
def list_skills() -> dict[str, Any]:
    manifest_path = Path(__file__).resolve().parents[3] / "skills" / "manifest.json"
    if not manifest_path.exists():
        return {"skills": [], "source": "local_skills_manifest_missing"}
    return json.loads(manifest_path.read_text(encoding="utf-8"))


@router.get("/renders/{render_id}/{artifact}")
def serve_render_artifact(render_id: str, artifact: str, db: Session = Depends(get_db)):
    render = db.get(Render, render_id)
    if not render:
        raise HTTPException(status_code=404, detail="Render not found")
    mapping = {
        "video": (render.output_mp4_path, "video/mp4"),
        "preview": (render.preview_mp4_path, "video/mp4"),
        "cover": (render.cover_png_path, "image/png"),
        "subtitles": (render.subtitles_srt_path, "text/plain"),
    }
    if artifact not in mapping or not mapping[artifact][0]:
        raise HTTPException(status_code=404, detail="Artifact not available")
    target = Path(mapping[artifact][0]).resolve()
    media_root = Path(settings.media_root).resolve()
    if not target.is_relative_to(media_root) or not target.exists():
        raise HTTPException(status_code=404, detail="Artifact file not found")
    return FileResponse(str(target), media_type=mapping[artifact][1])
