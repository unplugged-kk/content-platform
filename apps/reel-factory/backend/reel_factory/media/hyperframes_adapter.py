"""Read-only Video Factory / HyperFrames adapter bridge."""
from __future__ import annotations

from pathlib import Path
from typing import Any

from ..config import settings
from .ffmpeg_adapter import FFmpegRendererAdapter


class HyperFramesRendererAdapter(FFmpegRendererAdapter):
    """Detects local Video Factory HyperFrames availability without mutating VF configuration.

    When Video Factory's pinned HyperFrames CLI is not directly invoked for a Reel Factory
    project, falls back cleanly to the native FFmpeg renderer while recording provenance.
    """

    renderer_id = "hyperframes"

    def detect_video_factory(self) -> dict[str, Any]:
        vf_root = Path(settings.video_factory_path).resolve()
        has_cli = (vf_root / "contentos.sh").exists()
        has_hf_renderer = (vf_root / "contentos" / "renderers" / "hyperframes.py").exists()
        return {
            "video_factory_path": str(vf_root),
            "detected": has_cli and has_hf_renderer,
            "read_only": True,
            "note": "Video Factory is never mutated by Reel Factory.",
        }
