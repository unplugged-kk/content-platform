"""Renderer-neutral media production contract (`RendererAdapter`)."""
from __future__ import annotations

import abc
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class RenderSpec:
    idea_id: str
    render_id: str
    title: str
    narration: str
    scenes: list[dict[str, Any]]
    language: str = "en"
    width: int = 1080
    height: int = 1920
    fps: int = 30
    ceh_catalog_digest: str | None = None
    sources: list[dict[str, Any]] = field(default_factory=list)


class RendererAdapter(abc.ABC):
    renderer_id: str = "base"

    @abc.abstractmethod
    def validate_inputs(self, spec: RenderSpec) -> list[str]:
        ...

    @abc.abstractmethod
    def create_project(self, spec: RenderSpec, project_dir: Path) -> Path:
        ...

    @abc.abstractmethod
    def render_preview(self, project_dir: Path, final_mp4: Path) -> Path:
        ...

    @abc.abstractmethod
    def render_final(self, spec: RenderSpec, project_dir: Path) -> Path:
        ...

    @abc.abstractmethod
    def inspect_output(self, mp4_path: Path) -> dict[str, Any]:
        ...

    @abc.abstractmethod
    def generate_manifest(
        self,
        spec: RenderSpec,
        project_dir: Path,
        output_mp4: Path,
        preview_mp4: Path | None,
        cover_png: Path | None,
        subtitles_srt: Path | None,
        inspection: dict[str, Any],
        render_log: dict[str, Any],
    ) -> dict[str, Any]:
        ...
