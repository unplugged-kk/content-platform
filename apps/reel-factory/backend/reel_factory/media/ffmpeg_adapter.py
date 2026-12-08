"""Real FFmpeg 9:16 vertical MP4 renderer producing `ceh-artifact/1` compliant project folders."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from ..providers.local import LocalTTSProvider
from .base import RendererAdapter, RenderSpec


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hrs, rem = divmod(ms, 3_600_000)
    mins, rem = divmod(rem, 60_000)
    secs, millis = divmod(rem, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{millis:03d}"


def _write_srt(scenes: list[dict[str, Any]], srt_path: Path, total_duration: float) -> Path:
    lines: list[str] = []
    if not scenes:
        lines.append(f"1\n00:00:00,000 --> {_format_srt_time(total_duration)}\nReel Factory\n")
    else:
        total_scene_dur = sum(max(1.0, float(s.get("duration_sec", 4.0))) for s in scenes)
        scale = total_duration / total_scene_dur if total_scene_dur > 0 else 1.0
        cursor = 0.0
        for idx, scene in enumerate(scenes, start=1):
            dur = max(1.0, float(scene.get("duration_sec", 4.0))) * scale
            start = cursor
            end = min(total_duration, cursor + dur)
            text = (scene.get("headline") or scene.get("narration") or f"Scene {idx}").strip()
            lines.append(f"{idx}\n{_format_srt_time(start)} --> {_format_srt_time(end)}\n{text}\n")
            cursor = end
    srt_path.write_text("\n".join(lines), encoding="utf-8")
    return srt_path


def _has_drawtext(ffmpeg_bin: str) -> bool:
    res = subprocess.run([ffmpeg_bin, "-hide_banner", "-filters"], capture_output=True, text=True, check=False)
    return "drawtext" in res.stdout


def _probe_duration(ffprobe_bin: str, media_path: Path) -> float:
    res = subprocess.run(
        [
            ffprobe_bin,
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_streams",
            "-show_format",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    info = json.loads(res.stdout)
    fmt_dur = info.get("format", {}).get("duration")
    if fmt_dur is not None:
        return float(fmt_dur)
    for stream in info.get("streams", []):
        if stream.get("duration") is not None:
            return float(stream["duration"])
    raise ValueError(f"Could not determine media duration for {media_path}")


class FFmpegRendererAdapter(RendererAdapter):
    """Native local FFmpeg renderer producing valid 1080x1920 H.264/AAC MP4 reels."""

    renderer_id = "ffmpeg"

    def __init__(self, tts_provider: LocalTTSProvider | None = None) -> None:
        self.tts = tts_provider or LocalTTSProvider()

    def validate_inputs(self, spec: RenderSpec) -> list[str]:
        errors: list[str] = []
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            errors.append("ffmpeg and ffprobe binaries must be installed on PATH")
        if not spec.narration.strip():
            errors.append("narration text must be non-empty")
        if spec.width < 360 or spec.height < 640:
            errors.append("output resolution too small for vertical video")
        if spec.fps < 24 or spec.fps > 60:
            errors.append("fps must be between 24 and 60")
        return errors

    def create_project(self, spec: RenderSpec, project_dir: Path) -> Path:
        project_dir.mkdir(parents=True, exist_ok=True)
        (project_dir / "assets").mkdir(exist_ok=True)
        (project_dir / "spec.json").write_text(
            json.dumps(
                {
                    "idea_id": spec.idea_id,
                    "render_id": spec.render_id,
                    "title": spec.title,
                    "width": spec.width,
                    "height": spec.height,
                    "fps": spec.fps,
                    "language": spec.language,
                    "scenes": spec.scenes,
                },
                indent=2,
            ),
            encoding="utf-8",
        )
        return project_dir

    def render_final(self, spec: RenderSpec, project_dir: Path) -> Path:
        errors = self.validate_inputs(spec)
        if errors:
            raise ValueError("; ".join(errors))

        ffmpeg_bin = shutil.which("ffmpeg")
        ffprobe_bin = shutil.which("ffprobe")
        assert ffmpeg_bin and ffprobe_bin

        t0 = time.perf_counter()
        audio_wav = project_dir / "assets" / "voiceover.wav"
        tts_meta = self.tts.synthesize(text=spec.narration, output_wav=audio_wav, language=spec.language)
        duration = max(3.0, _probe_duration(ffprobe_bin, audio_wav))

        srt_path = _write_srt(spec.scenes, project_dir / "subtitles.srt", duration)
        output_mp4 = project_dir / "output.mp4"

        # Dynamic animated color/gradient background using `geq` or `testsrc2` blended with brand dark canvas
        # Using smooth moving gradient (`geq` can be slow at 1080p, so render a 270x480 moving gradient and scale up cleanly)
        use_drawtext = _has_drawtext(ffmpeg_bin)
        safe_title = spec.title.replace(":", " -").replace("'", "").replace("\\", "")[:48]
        hook_line = (
            spec.scenes[0].get("headline", spec.title) if spec.scenes else spec.title
        ).replace(":", " -").replace("'", "").replace("\\", "")[:56]

        vf_parts = [
            f"scale={spec.width}:{spec.height}:flags=bicubic",
            "format=yuv420p",
        ]
        if use_drawtext:
            vf_parts.insert(
                1,
                f"drawtext=text='{safe_title}':fontcolor=0x38BDF8:fontsize=46:x=(w-text_w)/2:y=360",
            )
            vf_parts.insert(
                2,
                f"drawtext=text='{hook_line}':fontcolor=white:fontsize=54:x=(w-text_w)/2:y=640",
            )
            vf_parts.insert(
                3,
                "drawtext=text='REEL FACTORY':fontcolor=0x94A3B8:fontsize=28:x=(w-text_w)/2:y=1400",
            )

        # Generate animated dark gradient canvas at 270x480 (very fast) then upscale to 1080x1920 so frames are never static/frozen
        lavfi_src = (
            f"color=c=0x0F172A:s=270x480:r={spec.fps}:d={duration:.2f},"
            "geq=r='15+22*sin(2*PI*(T/4+X/270))':g='23+30*sin(2*PI*(T/5+Y/480))':b='42+45*cos(2*PI*(T/6+(X+Y)/750))'"
        )
        cmd = [
            ffmpeg_bin,
            "-y",
            "-f",
            "lavfi",
            "-i",
            lavfi_src,
            "-i",
            str(audio_wav),
            "-vf",
            ",".join(vf_parts),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-pix_fmt",
            "yuv420p",
            "-r",
            str(spec.fps),
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(output_mp4),
        ]
        res = subprocess.run(cmd, capture_output=True, text=True, check=False)
        if res.returncode != 0:
            raise RuntimeError(f"FFmpeg render failed: {res.stderr[-600:]}")

        # Generate cover PNG at t=1s
        cover_png = project_dir / "cover.png"
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-ss",
                "1.0",
                "-i",
                str(output_mp4),
                "-vframes",
                "1",
                str(cover_png),
            ],
            capture_output=True,
            text=True,
            check=False,
        )

        render_log = {
            "renderer": self.renderer_id,
            "duration_sec": duration,
            "elapsed_sec": round(time.perf_counter() - t0, 2),
            "tts": tts_meta,
            "drawtext_enabled": use_drawtext,
            "subtitles_srt": srt_path.name,
            "rendered_at": datetime.now(timezone.utc).isoformat(),
        }
        (project_dir / "render-log.json").write_text(json.dumps(render_log, indent=2), encoding="utf-8")
        return output_mp4

    def render_preview(self, project_dir: Path, final_mp4: Path) -> Path:
        ffmpeg_bin = shutil.which("ffmpeg")
        assert ffmpeg_bin
        preview_mp4 = project_dir / "preview.mp4"
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-i",
                str(final_mp4),
                "-vf",
                "scale=360:640",
                "-c:v",
                "libx264",
                "-preset",
                "ultrafast",
                "-crf",
                "28",
                "-c:a",
                "aac",
                "-b:a",
                "96k",
                "-movflags",
                "+faststart",
                str(preview_mp4),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return preview_mp4

    def inspect_output(self, mp4_path: Path) -> dict[str, Any]:
        ffprobe_bin = shutil.which("ffprobe")
        assert ffprobe_bin
        res = subprocess.run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_streams",
                "-show_format",
                str(mp4_path),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        info = json.loads(res.stdout)
        v_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
        a_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), {})
        num, den = (int(x) for x in v_stream.get("r_frame_rate", "0/1").split("/"))
        fps = round(num / den, 2) if den else 0.0
        return {
            "width": int(v_stream.get("width", 0)),
            "height": int(v_stream.get("height", 0)),
            "fps": fps,
            "video_codec": v_stream.get("codec_name"),
            "audio_codec": a_stream.get("codec_name"),
            "duration_sec": round(float(info.get("format", {}).get("duration", 0.0)), 2),
            "size_bytes": mp4_path.stat().st_size,
            "sha256": _sha256_file(mp4_path),
        }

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
        """Write `ceh-artifact/1` manifest.json and sources.json."""
        sources_doc = {
            "schema": "ceh-sources/1",
            "assets": spec.sources
            or [
                {
                    "id": "native-ffmpeg-canvas",
                    "url": "local://reel-factory/ffmpeg",
                    "licence": "ORIGINAL",
                    "attribution": "Generated locally by Reel Factory FFmpegRendererAdapter",
                }
            ],
        }
        (project_dir / "sources.json").write_text(json.dumps(sources_doc, indent=2), encoding="utf-8")

        manifest = {
            "schema": "ceh-artifact/1",
            "renderer": self.renderer_id,
            "output": output_mp4.name,
            "preview": preview_mp4.name if preview_mp4 and preview_mp4.exists() else None,
            "cover": cover_png.name if cover_png and cover_png.exists() else None,
            "subtitles": subtitles_srt.name if subtitles_srt and subtitles_srt.exists() else None,
            "ceh_catalog_digest": spec.ceh_catalog_digest,
            "inspection": inspection,
            "render_log": render_log,
            "generated_at": datetime.now(timezone.utc).isoformat(),
        }
        (project_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
        return manifest
