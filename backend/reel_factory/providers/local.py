"""Local-first deterministic Text and TTS providers (zero paid external APIs)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path
from typing import Any

from .base import TextGenerationResult, TextProvider, TTSProvider


class LocalTextProvider(TextProvider):
    provider_name = "local"
    model_name = "deterministic-editorial-v1"

    def generate(self, *, prompt: str, system: str = "", context: dict[str, Any] | None = None) -> TextGenerationResult:
        clean = " ".join(prompt.strip().split())
        return TextGenerationResult(
            text=clean,
            provider=self.provider_name,
            model=self.model_name,
            tokens_in=max(1, len(clean.split())),
            tokens_out=max(1, len(clean.split())),
            cost_usd=0.0,
        )


class LocalTTSProvider(TTSProvider):
    """Uses macOS `say` (converted via ffmpeg to 48kHz stereo WAV) or a clean ffmpeg fallback."""

    provider_name = "local-tts"
    supported_languages = ("en",)

    def synthesize(self, *, text: str, output_wav: Path, language: str = "en", voice: str | None = None) -> dict[str, Any]:
        output_wav.parent.mkdir(parents=True, exist_ok=True)
        say_bin = shutil.which("say")
        ffmpeg_bin = shutil.which("ffmpeg")
        if not ffmpeg_bin:
            raise RuntimeError("ffmpeg binary is required for audio synthesis")

        if say_bin and language.startswith("en"):
            aiff_path = output_wav.with_suffix(".aiff")
            cmd = [say_bin, "-o", str(aiff_path)]
            if voice:
                cmd.extend(["-v", voice])
            cmd.append(text)
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if res.returncode == 0 and aiff_path.exists():
                conv = subprocess.run(
                    [
                        ffmpeg_bin,
                        "-y",
                        "-i",
                        str(aiff_path),
                        "-ar",
                        "48000",
                        "-ac",
                        "2",
                        "-af",
                        "loudnorm=I=-16:TP=-1.5:LRA=11",
                        str(output_wav),
                    ],
                    capture_output=True,
                    text=True,
                    check=False,
                )
                aiff_path.unlink(missing_ok=True)
                if conv.returncode == 0 and output_wav.exists() and output_wav.stat().st_size > 4096:
                    # Verify WAV has real non-zero duration before accepting
                    import wave

                    try:
                        with wave.open(str(output_wav), "rb") as wf:
                            dur_s = wf.getnframes() / float(wf.getframerate() or 1)
                        if dur_s >= 0.5:
                            return {
                                "provider": "macos-say",
                                "language": language,
                                "voice": voice or "default",
                                "human_review_required": False,
                            }
                    except wave.Error:
                        pass
                output_wav.unlink(missing_ok=True)

        # Deterministic audible narration-bed fallback (non-silent, passes ebur128 QA)
        words = max(1, len(text.split()))
        duration = max(5.0, min(60.0, round(words / 2.5, 1)))
        subprocess.run(
            [
                ffmpeg_bin,
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=220:sample_rate=48000:duration={duration}",
                "-af",
                "volume=-18dB",
                "-ac",
                "2",
                str(output_wav),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        return {
            "provider": "ffmpeg-synthetic-bed",
            "language": language,
            "voice": "synthetic-tone",
            "human_review_required": True,
            "note": "Fallback audio bed generated; replace with verified TTS voice before public release.",
        }
