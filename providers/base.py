"""Capability interfaces. Every adapter returns (value, cost_usd)."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol

from agent.models import Timings


class LLM(Protocol):
    name: str
    def generate(self, task: str, context: dict[str, Any]) -> tuple[dict[str, Any], float]: ...
    def vision_check(self, image: Path, prompt: str) -> tuple[dict[str, Any], float]: ...


class ImageGen(Protocol):
    name: str
    def generate(self, prompt: str, negative: str, out: Path, *, seed: int,
                 width: int, height: int, refs: list[Path]) -> tuple[Path, float]: ...


class VideoGen(Protocol):
    name: str
    est_cost_per_clip: float
    def animate(self, image: Path, out: Path, *, seconds: float, fps: int,
                motion: str, width: int, height: int) -> tuple[Path, float]: ...


class TTS(Protocol):
    name: str
    publishable: bool
    def synthesize(self, text: str, out: Path) -> tuple[Path, float]: ...


class STT(Protocol):
    name: str
    def word_timings(self, audio: Path, text: str) -> tuple[Timings, float]: ...


class Music(Protocol):
    name: str
    def pick(self, mood: str, seconds: float, out: Path) -> tuple[Path, float]: ...


class Uploader(Protocol):
    name: str
    def publish(self, video: Path, thumb: Path, meta: dict[str, Any], when: str | None) -> tuple[dict[str, Any], float]: ...


class ProviderNotConfigured(RuntimeError):
    pass
