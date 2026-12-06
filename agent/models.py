"""Pydantic models used by the voice pipeline (providers/whisper_stt.py).

Trimmed from the original: only the types that providers still need."""
from __future__ import annotations

from pydantic import BaseModel, Field


class WordTiming(BaseModel):
    word: str
    start: float
    end: float


class Timings(BaseModel):
    source: str
    duration: float
    words: list[WordTiming] = Field(default_factory=list)
