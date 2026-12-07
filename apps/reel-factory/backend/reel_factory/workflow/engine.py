"""Durable, persisted workflow engine with explicit local executor (Temporal-ready interface)."""
from __future__ import annotations

import abc
import time
from pathlib import Path
from typing import Any

from ceh_catalog import CEHIntegrationService
from sqlalchemy.orm import Session

from ..agents import (
    run_caption_agent,
    run_editorial_critic_agent,
    run_hook_agent,
    run_research_agent,
    run_script_agent,
    run_strategy_agent,
    run_visual_director_agent,
)
from ..config import settings
from ..media import FFmpegRendererAdapter, HyperFramesRendererAdapter, RenderSpec
from ..models import (
    Approval,
    AuditEvent,
    CaptionRecord,
    ContentBrief,
    ContentIdea,
    CreatorProfile,
    HookVariant,
    QualityReport,
    Render,
    ResearchSource,
    ScriptVersion,
    Storyboard,
    WorkflowRun,
    WorkflowStage,
    compute_content_digest,
    new_id,
    utcnow,
)
from ..qa import QualityGateEngine

PIPELINE_STAGES: list[tuple[str, bool]] = [
    ("intake", False),
    ("research", False),
    ("brief", False),
    ("hooks", False),
    ("script", False),
    ("editorial_critique", False),
    ("storyboard", False),
    ("render", False),
    ("quality_gates", False),
    ("caption", False),
    ("creator_approval", True),
]


class WorkflowEngine(abc.ABC):
    @abc.abstractmethod
    def start_production_run(
        self,
        db: Session,
        *,
        idea_id: str,
        renderer: str = "ffmpeg",
        auto_render: bool = True,
    ) -> WorkflowRun:
        ...

    @abc.abstractmethod
    def resume_run(self, db: Session, *, run_id: str, renderer: str = "ffmpeg") -> WorkflowRun:
        ...


def invalidate_approvals_for_idea(db: Session, *, idea_id: str, target_type: str | None = None, reason: str = "content_edited") -> int:
    """Invalidate prior approvals whenever underlying content is edited."""
    q = db.query(Approval).filter(Approval.idea_id == idea_id, Approval.decision == "APPROVED")
    if target_type:
        q = q.filter(Approval.target_type == target_type)
    approvals = q.all()
    for apr in approvals:
        apr.decision = "INVALIDATED"
        db.add(
            AuditEvent(
                actor="system",
                action="approval.invalidated",
                entity_type="approval",
                entity_id=apr.id,
                details={"idea_id": idea_id, "reason": reason, "previous_digest": apr.content_digest},
            )
        )
    db.flush()
    return len(approvals)


class LocalWorkflowEngine(WorkflowEngine):
    """Persistent SQL-backed workflow executor supporting idempotent resume and stage retries."""

    def __init__(self, ceh_service: CEHIntegrationService | None = None) -> None:
        self.ceh_service = ceh_service or CEHIntegrationService(
            enabled=settings.ceh_enabled,
            catalog_path=settings.ceh_catalog_path,
            trusted_digest=settings.ceh_trusted_digest,
        )
        self.qa_engine = QualityGateEngine()

    def _get_renderer(self, name: str):
        if name == "hyperframes":
            return HyperFramesRendererAdapter()
        return FFmpegRendererAdapter()

    def start_production_run(
        self,
        db: Session,
        *,
        idea_id: str,
        renderer: str = "ffmpeg",
        auto_render: bool = True,
    ) -> WorkflowRun:
        idea = db.get(ContentIdea, idea_id)
        if not idea:
            raise ValueError(f"Idea not found: {idea_id}")

        ceh_snapshot = self.ceh_service.resolve_for_job(task=f"reel {idea.title}", renderer=renderer)
        run = WorkflowRun(
            idea_id=idea.id,
            status="RUNNING",
            current_stage="intake",
            ceh_snapshot=ceh_snapshot,
        )
        db.add(run)
        db.flush()

        for order, (stage_name, approval_req) in enumerate(PIPELINE_STAGES, start=1):
            db.add(
                WorkflowStage(
                    run_id=run.id,
                    stage_name=stage_name,
                    stage_order=order,
                    status="PENDING",
                    approval_required=approval_req,
                )
            )
        db.commit()
        return self._execute_pending_stages(db, run, renderer=renderer, auto_render=auto_render)

    def resume_run(self, db: Session, *, run_id: str, renderer: str = "ffmpeg") -> WorkflowRun:
        run = db.get(WorkflowRun, run_id)
        if not run:
            raise ValueError(f"WorkflowRun not found: {run_id}")
        run.status = "RUNNING"
        run.error = None
        db.commit()
        return self._execute_pending_stages(db, run, renderer=renderer, auto_render=True)

    def _execute_pending_stages(
        self,
        db: Session,
        run: WorkflowRun,
        *,
        renderer: str,
        auto_render: bool,
    ) -> WorkflowRun:
        idea = db.get(ContentIdea, run.idea_id)
        assert idea is not None
        profile = db.get(CreatorProfile, idea.creator_profile_id) if idea.creator_profile_id else None
        niche = profile.niche if profile else "creator economy"
        audience = profile.target_audience if profile else "short-form builders"
        palette = profile.brand_palette if profile else {"bg": "#0F172A", "fg": "#F8FAFC", "accent": "#38BDF8"}

        stages = (
            db.query(WorkflowStage)
            .filter(WorkflowStage.run_id == run.id)
            .order_by(WorkflowStage.stage_order.asc())
            .all()
        )

        for stage in stages:
            if stage.status == "SUCCEEDED":
                continue
            if stage.stage_name == "render" and not auto_render:
                stage.status = "SKIPPED"
                db.commit()
                continue
            if stage.stage_name == "creator_approval":
                stage.status = "AWAITING_APPROVAL"
                stage.logs = [*stage.logs, "Ready for human review in Approval Queue."]
                run.status = "AWAITING_APPROVAL"
                run.current_stage = stage.stage_name
                idea.status = "awaiting_approval"
                db.commit()
                return run

            run.current_stage = stage.stage_name
            stage.status = "RUNNING"
            stage.attempts += 1
            stage.started_at = utcnow()
            t0 = time.perf_counter()
            db.commit()

            try:
                outputs = self._run_stage(
                    db,
                    run=run,
                    idea=idea,
                    stage_name=stage.stage_name,
                    niche=niche,
                    audience=audience,
                    palette=palette,
                    renderer=renderer,
                )
                stage.outputs_json = outputs
                stage.status = "SUCCEEDED"
                stage.logs = [*stage.logs, f"Completed stage '{stage.stage_name}' successfully."]
                stage.finished_at = utcnow()
                stage.duration_ms = int((time.perf_counter() - t0) * 1000)
                db.commit()
            except Exception as exc:
                stage.status = "FAILED"
                stage.error = str(exc)
                stage.finished_at = utcnow()
                stage.duration_ms = int((time.perf_counter() - t0) * 1000)
                run.status = "FAILED"
                run.error = f"Stage '{stage.stage_name}' failed: {exc}"
                run.finished_at = utcnow()
                db.commit()
                return run

        run.status = "SUCCEEDED"
        run.finished_at = utcnow()
        db.commit()
        return run

    def _run_stage(
        self,
        db: Session,
        *,
        run: WorkflowRun,
        idea: ContentIdea,
        stage_name: str,
        niche: str,
        audience: str,
        palette: dict[str, Any],
        renderer: str,
    ) -> dict[str, Any]:
        if stage_name == "intake":
            idea.status = "in_production"
            return {"idea_id": idea.id, "title": idea.title, "language": idea.language}

        if stage_name == "research":
            res = run_research_agent(db, idea_id=idea.id, title=idea.title, raw_input=idea.raw_input, run_id=run.id)
            created_ids = []
            for src in res["sources"]:
                rec = ResearchSource(
                    idea_id=idea.id,
                    title=src["title"],
                    url=src["url"],
                    source_kind=src["source_kind"],
                    summary=src["summary"],
                    verified=src["verified"],
                )
                db.add(rec)
                db.flush()
                created_ids.append(rec.id)
            return {"source_ids": created_ids, "count": len(created_ids)}

        if stage_name == "brief":
            sources = db.query(ResearchSource).filter(ResearchSource.idea_id == idea.id).all()
            res = run_strategy_agent(
                db,
                idea_id=idea.id,
                title=idea.title,
                raw_input=idea.raw_input,
                niche=niche,
                audience=audience,
                evidence_ids=[s.id for s in sources],
                run_id=run.id,
            )
            brief = ContentBrief(
                idea_id=idea.id,
                core_angle=res["core_angle"],
                audience_need=res["audience_need"],
                key_points=res["key_points"],
                recommended_format=res["recommended_format"],
                evidence_ids=res["evidence_ids"],
            )
            db.add(brief)
            db.flush()
            return {"brief_id": brief.id, "core_angle": brief.core_angle}

        if stage_name == "hooks":
            brief = (
                db.query(ContentBrief)
                .filter(ContentBrief.idea_id == idea.id)
                .order_by(ContentBrief.created_at.desc())
                .first()
            )
            res = run_hook_agent(
                db,
                idea_id=idea.id,
                title=idea.title,
                core_angle=brief.core_angle if brief else idea.title,
                run_id=run.id,
            )
            hook_ids = []
            for idx, h in enumerate(res["hooks"]):
                hv = HookVariant(
                    idea_id=idea.id,
                    pattern=h["pattern"],
                    text=h["text"],
                    diagnostic_score=h["diagnostic_score"],
                    dimensions=h["dimensions"],
                    weaknesses=h["weaknesses"],
                    selected=(idx == 0),
                )
                db.add(hv)
                db.flush()
                hook_ids.append(hv.id)
            return {"hook_ids": hook_ids, "selected_hook_id": hook_ids[0] if hook_ids else None}

        if stage_name == "script":
            brief = (
                db.query(ContentBrief)
                .filter(ContentBrief.idea_id == idea.id)
                .order_by(ContentBrief.created_at.desc())
                .first()
            )
            hook = (
                db.query(HookVariant)
                .filter(HookVariant.idea_id == idea.id, HookVariant.selected.is_(True))
                .first()
            )
            res = run_script_agent(
                db,
                idea_id=idea.id,
                title=idea.title,
                hook_text=hook.text if hook else idea.title,
                key_points=brief.key_points if brief else [idea.raw_input],
                target_duration_sec=idea.target_duration_sec,
                run_id=run.id,
            )
            prev_count = db.query(ScriptVersion).filter(ScriptVersion.idea_id == idea.id).count()
            digest_val = compute_content_digest(
                {
                    "hook_text": res["hook_text"],
                    "context_text": res["context_text"],
                    "main_message": res["main_message"],
                    "cta_text": res["cta_text"],
                    "beats": res["beats"],
                }
            )
            script = ScriptVersion(
                idea_id=idea.id,
                version=prev_count + 1,
                hook_text=res["hook_text"],
                context_text=res["context_text"],
                main_message=res["main_message"],
                cta_text=res["cta_text"],
                beats=res["beats"],
                full_narration=res["full_narration"],
                estimated_duration_sec=res["estimated_duration_sec"],
                content_digest=digest_val,
                provenance={
                    "agent": "ScriptAgent",
                    "ceh_catalog_digest": run.ceh_snapshot.get("catalog_digest"),
                },
            )
            db.add(script)
            db.flush()
            return {"script_version_id": script.id, "version": script.version, "content_digest": digest_val}

        if stage_name == "editorial_critique":
            script = (
                db.query(ScriptVersion)
                .filter(ScriptVersion.idea_id == idea.id)
                .order_by(ScriptVersion.version.desc())
                .first()
            )
            assert script is not None
            src_count = db.query(ResearchSource).filter(ResearchSource.idea_id == idea.id).count()
            critique = run_editorial_critic_agent(
                db,
                idea_id=idea.id,
                script_payload={
                    "hook_text": script.hook_text,
                    "cta_text": script.cta_text,
                    "full_narration": script.full_narration,
                },
                source_count=src_count,
                run_id=run.id,
            )
            script.critic_feedback = critique
            db.flush()
            return {"verdict": critique["verdict"], "editorial_score": critique["editorial_score"]}

        if stage_name == "storyboard":
            script = (
                db.query(ScriptVersion)
                .filter(ScriptVersion.idea_id == idea.id)
                .order_by(ScriptVersion.version.desc())
                .first()
            )
            assert script is not None
            sb_res = run_visual_director_agent(
                db,
                idea_id=idea.id,
                beats=script.beats,
                palette=palette,
                run_id=run.id,
            )
            sb = Storyboard(
                idea_id=idea.id,
                script_version_id=script.id,
                visual_style=sb_res["visual_style"],
                scenes=sb_res["scenes"],
                safe_zone_profile=sb_res["safe_zone_profile"],
            )
            db.add(sb)
            db.flush()
            return {"storyboard_id": sb.id, "scene_count": len(sb.scenes)}

        if stage_name == "render":
            script = (
                db.query(ScriptVersion)
                .filter(ScriptVersion.idea_id == idea.id)
                .order_by(ScriptVersion.version.desc())
                .first()
            )
            sb = (
                db.query(Storyboard)
                .filter(Storyboard.idea_id == idea.id)
                .order_by(Storyboard.created_at.desc())
                .first()
            )
            assert script is not None
            adapter = self._get_renderer(renderer)
            render_id = new_id("rnd")
            media_root = Path(settings.media_root).resolve()
            project_dir = (media_root / "renders" / idea.id / render_id).resolve()
            if not project_dir.is_relative_to(media_root):
                raise ValueError("Path traversal blocked for render project directory")

            spec = RenderSpec(
                idea_id=idea.id,
                render_id=render_id,
                title=idea.title,
                narration=script.full_narration,
                scenes=sb.scenes if sb else [],
                language=idea.language,
                ceh_catalog_digest=run.ceh_snapshot.get("catalog_digest"),
            )
            adapter.create_project(spec, project_dir)
            output_mp4 = adapter.render_final(spec, project_dir)
            preview_mp4 = adapter.render_preview(project_dir, output_mp4)
            inspection = adapter.inspect_output(output_mp4)
            cover_png = project_dir / "cover.png"
            subtitles_srt = project_dir / "subtitles.srt"
            manifest = adapter.generate_manifest(
                spec=spec,
                project_dir=project_dir,
                output_mp4=output_mp4,
                preview_mp4=preview_mp4,
                cover_png=cover_png if cover_png.exists() else None,
                subtitles_srt=subtitles_srt if subtitles_srt.exists() else None,
                inspection=inspection,
                render_log={"renderer": adapter.renderer_id},
            )
            render_rec = Render(
                id=render_id,
                idea_id=idea.id,
                script_version_id=script.id,
                storyboard_id=sb.id if sb else None,
                renderer=adapter.renderer_id,
                status="SUCCEEDED",
                project_dir=str(project_dir),
                output_mp4_path=str(output_mp4),
                preview_mp4_path=str(preview_mp4) if preview_mp4.exists() else None,
                cover_png_path=str(cover_png) if cover_png.exists() else None,
                subtitles_srt_path=str(subtitles_srt) if subtitles_srt.exists() else None,
                manifest_json=manifest,
                duration_sec=inspection["duration_sec"],
                width=inspection["width"],
                height=inspection["height"],
                artifact_digest=inspection["sha256"],
                ceh_catalog_digest=run.ceh_snapshot.get("catalog_digest"),
            )
            db.add(render_rec)
            db.flush()
            return {
                "render_id": render_rec.id,
                "artifact_digest": render_rec.artifact_digest,
                "duration_sec": render_rec.duration_sec,
            }

        if stage_name == "quality_gates":
            render_rec = (
                db.query(Render)
                .filter(Render.idea_id == idea.id)
                .order_by(Render.created_at.desc())
                .first()
            )
            script = (
                db.query(ScriptVersion)
                .filter(ScriptVersion.idea_id == idea.id)
                .order_by(ScriptVersion.version.desc())
                .first()
            )
            assert render_rec is not None
            qa_result = self.qa_engine.evaluate(
                mp4_path=Path(render_rec.output_mp4_path),
                expected_width=1080,
                expected_height=1920,
                script_narration=script.full_narration if script else "",
                sources=[{"licence": "ORIGINAL"}],
            )
            report = QualityReport(
                idea_id=idea.id,
                render_id=render_rec.id,
                overall_status=qa_result["overall_status"],
                blocks_approval=qa_result["blocks_approval"],
                checks=qa_result["checks"],
            )
            db.add(report)
            db.flush()
            # Also write quality-report.json into the ceh-artifact/1 project dir
            import json

            (Path(render_rec.project_dir) / "quality-report.json").write_text(
                json.dumps(qa_result, indent=2), encoding="utf-8"
            )
            return {
                "quality_report_id": report.id,
                "overall_status": report.overall_status,
                "blocks_approval": report.blocks_approval,
            }

        if stage_name == "caption":
            script = (
                db.query(ScriptVersion)
                .filter(ScriptVersion.idea_id == idea.id)
                .order_by(ScriptVersion.version.desc())
                .first()
            )
            assert script is not None
            cap_res = run_caption_agent(
                db,
                idea_id=idea.id,
                title=idea.title,
                hook_text=script.hook_text,
                cta_text=script.cta_text,
                niche=niche,
                run_id=run.id,
            )
            cap = CaptionRecord(
                idea_id=idea.id,
                script_version_id=script.id,
                body=cap_res["body"],
                preview_first_125=cap_res["preview_first_125"],
                hashtags=cap_res["hashtags"],
                disclosure=cap_res["disclosure"],
                lint_report=cap_res["lint_report"],
            )
            db.add(cap)
            db.flush()
            return {"caption_id": cap.id, "lint_passed": cap.lint_report.get("passed", False)}

        raise ValueError(f"Unknown workflow stage: {stage_name}")
