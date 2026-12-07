"""Independent Quality Gate Engine (Technical, Visual, Audio, Editorial, Factual/Licence).

Never trusts the script or renderer agent to grade its own work.
Statuses: PASS, WARN, FAIL, UNKNOWN.
Any CRITICAL check with FAIL or UNKNOWN blocks approval and publishing.
"""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SILENT_LUFS = -60.0
RESTRICTED_LICENCE_RE = re.compile(
    r"noncommercial|non-commercial|CC-BY-NC|NOASSERTION|^NONE$|unknown|unlicensed",
    re.IGNORECASE,
)


@dataclass
class QACheck:
    check_id: str
    category: str  # technical, visual, audio, editorial, licence
    status: str  # PASS, WARN, FAIL, UNKNOWN
    severity: str  # CRITICAL, WARNING, INFO
    evidence: str
    remediation: str = ""
    tool_version: str = "reel-factory-qa/1"
    timestamp: str = ""

    def __post_init__(self) -> None:
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, capture_output=True, text=True, check=False)


class QualityGateEngine:
    """Runs deterministic technical, visual, audio, editorial, and licence gates."""

    def evaluate(
        self,
        *,
        mp4_path: Path,
        expected_width: int = 1080,
        expected_height: int = 1920,
        min_fps: float = 24.0,
        max_duration_sec: float = 90.0,
        script_narration: str = "",
        sources: list[dict[str, Any]] | None = None,
        safe_zone_profile: str | None = "instagram_reels_9x16_v1",
    ) -> dict[str, Any]:
        checks: list[QACheck] = []
        ffprobe_bin = shutil.which("ffprobe")
        ffmpeg_bin = shutil.which("ffmpeg")

        if not ffprobe_bin or not ffmpeg_bin:
            checks.append(
                QACheck(
                    check_id="tech.toolchain",
                    category="technical",
                    status="UNKNOWN",
                    severity="CRITICAL",
                    evidence="ffprobe or ffmpeg binary not found on PATH",
                    remediation="Install ffmpeg/ffprobe before approving renders.",
                )
            )
            return self._summarize(checks)

        if not mp4_path.exists() or mp4_path.stat().st_size == 0:
            checks.append(
                QACheck(
                    check_id="tech.file_exists",
                    category="technical",
                    status="FAIL",
                    severity="CRITICAL",
                    evidence=f"Missing or empty MP4 at {mp4_path}",
                    remediation="Re-run the render stage to produce a valid MP4.",
                )
            )
            return self._summarize(checks)

        probe = _run(
            [
                ffprobe_bin,
                "-v",
                "error",
                "-print_format",
                "json",
                "-show_streams",
                "-show_format",
                str(mp4_path),
            ]
        )
        if probe.returncode != 0:
            checks.append(
                QACheck(
                    check_id="tech.ffprobe_integrity",
                    category="technical",
                    status="FAIL",
                    severity="CRITICAL",
                    evidence=f"ffprobe failed: {probe.stderr.strip()}",
                    remediation="Inspect encoder logs and re-render.",
                )
            )
            return self._summarize(checks)

        info = json.loads(probe.stdout)
        v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), None)
        a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), None)

        if not v:
            checks.append(
                QACheck(
                    check_id="tech.video_stream",
                    category="technical",
                    status="FAIL",
                    severity="CRITICAL",
                    evidence="No video stream present",
                    remediation="Ensure H.264 video stream is encoded.",
                )
            )
            return self._summarize(checks)

        dur = float(info.get("format", {}).get("duration", 0.0))
        width, height = int(v.get("width", 0)), int(v.get("height", 0))
        num, den = (int(x) for x in v.get("r_frame_rate", "0/1").split("/"))
        fps = round(num / den, 2) if den else 0.0
        v_codec = v.get("codec_name", "unknown")

        checks.append(
            QACheck(
                check_id="tech.resolution",
                category="technical",
                status="PASS" if (width, height) == (expected_width, expected_height) else "FAIL",
                severity="CRITICAL",
                evidence=f"{width}x{height} (expected {expected_width}x{expected_height})",
                remediation="Render at 1080x1920 9:16 vertical resolution.",
                tool_version="ffprobe",
            )
        )
        checks.append(
            QACheck(
                check_id="tech.video_codec",
                category="technical",
                status="PASS" if v_codec == "h264" else "WARN",
                severity="WARNING",
                evidence=f"video codec={v_codec}",
                remediation="Prefer H.264 (libx264) for maximum platform compatibility.",
                tool_version="ffprobe",
            )
        )
        checks.append(
            QACheck(
                check_id="tech.frame_rate",
                category="technical",
                status="PASS" if fps >= min_fps else "FAIL",
                severity="CRITICAL",
                evidence=f"{fps} fps (min {min_fps} fps)",
                remediation="Render at >= 24 fps (recommended 30 fps).",
                tool_version="ffprobe",
            )
        )
        checks.append(
            QACheck(
                check_id="tech.duration",
                category="technical",
                status="PASS" if 1.0 <= dur <= max_duration_sec else "FAIL",
                severity="CRITICAL",
                evidence=f"{dur:.2f}s (allowed 1.0s..{max_duration_sec:.1f}s)",
                remediation="Trim script or adjust pacing to fit vertical Reel duration limits.",
                tool_version="ffprobe",
            )
        )

        # Audio QA
        if not a:
            checks.append(
                QACheck(
                    check_id="audio.stream_present",
                    category="audio",
                    status="FAIL",
                    severity="CRITICAL",
                    evidence="No audio stream found",
                    remediation="Mux voiceover or audio track into the rendered MP4.",
                    tool_version="ffprobe",
                )
            )
        else:
            checks.append(
                QACheck(
                    check_id="audio.stream_present",
                    category="audio",
                    status="PASS",
                    severity="CRITICAL",
                    evidence=f"audio codec={a.get('codec_name')}",
                    tool_version="ffprobe",
                )
            )
            ebur = _run([ffmpeg_bin, "-nostats", "-i", str(mp4_path), "-af", "ebur128=peak=true", "-f", "null", "-"])
            summary_tail = ebur.stderr[ebur.stderr.rfind("Summary") :]
            lufs_m = re.search(r"I:\s+(-?[\d.]+)\s+LUFS", summary_tail)
            peak_m = re.search(r"Peak:\s+(-?[\d.]+|-?inf)\s+dBFS", summary_tail)
            lufs = float(lufs_m.group(1)) if lufs_m else None
            peak = float(peak_m.group(1)) if peak_m else None

            if lufs is None:
                checks.append(
                    QACheck(
                        check_id="audio.loudness",
                        category="audio",
                        status="UNKNOWN",
                        severity="CRITICAL",
                        evidence="Could not parse ebur128 integrated loudness",
                        remediation="Inspect audio track with ffmpeg ebur128.",
                        tool_version="ffmpeg-ebur128",
                    )
                )
            elif lufs <= SILENT_LUFS or (peak is not None and peak <= SILENT_LUFS):
                checks.append(
                    QACheck(
                        check_id="audio.loudness",
                        category="audio",
                        status="FAIL",
                        severity="CRITICAL",
                        evidence=f"Silent audio track ({lufs} LUFS, peak {peak} dBFS)",
                        remediation="Verify TTS synthesis produced audible speech.",
                        tool_version="ffmpeg-ebur128",
                    )
                )
            else:
                in_target = -24.0 <= lufs <= -10.0
                checks.append(
                    QACheck(
                        check_id="audio.loudness",
                        category="audio",
                        status="PASS" if in_target else "WARN",
                        severity="WARNING",
                        evidence=f"Integrated loudness {lufs} LUFS (target -16 LUFS)",
                        remediation="Normalize narration to -16 LUFS.",
                        tool_version="ffmpeg-ebur128",
                    )
                )
            if peak is not None and peak > -60.0:
                checks.append(
                    QACheck(
                        check_id="audio.clipping",
                        category="audio",
                        status="PASS" if peak <= -0.5 else "FAIL",
                        severity="CRITICAL",
                        evidence=f"True peak {peak} dBFS (max -0.5 dBFS)",
                        remediation="Apply true-peak limiter at -1.0 dBTP.",
                        tool_version="ffmpeg-ebur128",
                    )
                )

        # Visual QA (blackdetect & freezedetect & safe-zone profile)
        blk_res = _run(
            [ffmpeg_bin, "-nostats", "-i", str(mp4_path), "-vf", "blackdetect=d=1.0:pix_th=0.10", "-an", "-f", "null", "-"]
        )
        black_segs = re.findall(r"black_duration:([\d.]+)", blk_res.stderr)
        checks.append(
            QACheck(
                check_id="visual.black_frames",
                category="visual",
                status="FAIL" if black_segs else "PASS",
                severity="CRITICAL",
                evidence=f"{len(black_segs)} black segments >1.0s",
                remediation="Remove prolonged black frames from composition.",
                tool_version="ffmpeg-blackdetect",
            )
        )

        frz_res = _run(
            [ffmpeg_bin, "-nostats", "-i", str(mp4_path), "-vf", "freezedetect=n=-60dB:d=2.5", "-an", "-f", "null", "-"]
        )
        freeze_segs = re.findall(r"freeze_start: ([\d.]+)", frz_res.stderr)
        checks.append(
            QACheck(
                check_id="visual.motion_continuity",
                category="visual",
                status="WARN" if freeze_segs else "PASS",
                severity="WARNING",
                evidence=f"{len(freeze_segs)} frozen segments >2.5s",
                remediation="Add subtle background motion or kinetic typography transitions.",
                tool_version="ffmpeg-freezedetect",
            )
        )
        checks.append(
            QACheck(
                check_id="visual.safe_zone_profile",
                category="visual",
                status="PASS" if safe_zone_profile else "WARN",
                severity="WARNING",
                evidence=f"safe_zone_profile={safe_zone_profile or 'unspecified'}",
                remediation="Declare platform safe-zone constraints on storyboard.",
            )
        )

        # Editorial QA
        word_count = len(script_narration.split())
        checks.append(
            QACheck(
                check_id="editorial.script_completeness",
                category="editorial",
                status="PASS" if word_count >= 12 else "WARN",
                severity="WARNING",
                evidence=f"{word_count} spoken words",
                remediation="Ensure script delivers a clear hook, main point, and closing CTA.",
            )
        )

        # Factual & Licence QA
        bad_licences = [
            s.get("licence", "unknown")
            for s in (sources or [])
            if RESTRICTED_LICENCE_RE.search(str(s.get("licence", "")))
        ]
        checks.append(
            QACheck(
                check_id="licence.asset_commercial_clearance",
                category="licence",
                status="FAIL" if bad_licences else "PASS",
                severity="CRITICAL",
                evidence=f"Restricted licences: {bad_licences}" if bad_licences else "All declared asset licences commercially permissible",
                remediation="Replace non-commercial or unverified assets before approval.",
            )
        )

        return self._summarize(checks)

    @staticmethod
    def _summarize(checks: list[QACheck]) -> dict[str, Any]:
        blocks = any(c.severity == "CRITICAL" and c.status in ("FAIL", "UNKNOWN") for c in checks)
        if any(c.status == "FAIL" for c in checks):
            overall = "FAIL"
        elif any(c.status == "UNKNOWN" for c in checks):
            overall = "UNKNOWN"
        elif any(c.status == "WARN" for c in checks):
            overall = "WARN"
        else:
            overall = "PASS"
        return {
            "overall_status": overall,
            "blocks_approval": blocks,
            "checks": [c.to_dict() for c in checks],
        }
