"""Provider-neutral AI and Speech interfaces."""
from __future__ import annotations

import abc
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass
class TextGenerationResult:
    text: str
    provider: str
    model: str
    tokens_in: int = 0
    tokens_out: int = 0
    cost_usd: float = 0.0


class TextProvider(abc.ABC):
    provider_name: str = "base"
    model_name: str = "base"

    @abc.abstractmethod
    def generate(self, *, prompt: str, system: str = "", context: dict[str, Any] | None = None) -> TextGenerationResult:
        ...


class TTSProvider(abc.ABC):
    provider_name: str = "base"
    supported_languages: tuple[str, ...] = ("en",)

    @abc.abstractmethod
    def synthesize(self, *, text: str, output_wav: Path, language: str = "en", voice: str | None = None) -> dict[str, Any]:
        """Generate a WAV audio track and return provenance metadata."""
        ...
