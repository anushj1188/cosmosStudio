"""Kokoro-82M local TTS via kokoro-onnx (MIT) — weights Apache-2.0, so output is publishable."""
from __future__ import annotations

import logging
import re
import wave
from pathlib import Path

import numpy as np

from agent.util import ffmpeg
from providers.base import ProviderNotConfigured

log = logging.getLogger("forge")

MODEL_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"


class KokoroTTS:
    name = "kokoro"
    publishable = True

    def __init__(self, model: Path, voices: Path, voice: str, lang: str, speed: float = 1.0,
                 ipa: dict[str, str] | None = None):
        missing = [p for p in (model, voices) if not p.exists()]
        if missing:
            raise ProviderNotConfigured(f"Kokoro model files missing ({', '.join(p.name for p in missing)}); "
                                        "see setup.md (Kokoro model files)")
        self.model, self.voices, self.voice, self.lang, self.speed = model, voices, voice, lang, speed
        self._k = None
        self.ipa = {w.lower(): p for w, p in (ipa or {}).items()}
        self.last_phonemes: str | None = None

    def _engine(self):
        if self._k is None:
            from kokoro_onnx import Kokoro
            self._k = Kokoro(str(self.model), str(self.voices))
        return self._k

    def phonemes(self, ph: str, speed: float, lang: str = "hi", voice: str | None = None) -> tuple[np.ndarray, int]:
        """Speak hand-written IPA (used for Sanskrit, which the Hindi phonemizer mis-reads)."""
        return self._engine().create(ph, voice=voice or self.voice, speed=speed, lang=lang, is_phonemes=True)

    def synthesize_cast(self, segments: list[tuple[str, float, str]], out: Path,
                        gap: float = 0.22) -> tuple[Path, float]:
        """Several voices in one take: [(voice, speed, text)] joined with short breaths."""
        parts, phs, sr = [], [], 24000
        for voice, speed, text in segments:
            ph = self.to_phonemes(text) if self.ipa else self._engine().tokenizer.phonemize(text, self.lang)
            phs.append(ph)
            audio, sr = self._engine().create(ph, voice=voice, speed=speed, lang=self.lang, is_phonemes=True)
            if parts:
                parts.append(np.zeros(int(gap * sr), np.float32))
            parts.append(audio)
        self.last_phonemes = " | ".join(phs)
        return self._write(np.concatenate(parts), sr, out), 0.0

    def _write(self, audio: np.ndarray, sr: int, out: Path) -> Path:
        raw = out.with_suffix(".raw.wav")
        with wave.open(str(raw), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(sr)
            f.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
        ffmpeg("-i", str(raw), "-ar", "48000", "-ac", "1", str(out))
        raw.unlink()
        return out

    def to_phonemes(self, text: str) -> str:
        """English phonemizer for ordinary words; the channel's IPA lexicon for names it gets
        wrong (Kurukshetra, Sanjaya...). Possessive 's adds /z/; punctuation is kept."""
        out, plain = [], []
        def flush() -> None:
            if plain:
                out.append(self._engine().tokenizer.phonemize(" ".join(plain), self.lang))
                plain.clear()
        for tok in text.split():
            m = re.match(r"^(\W*)([\w-]+?)(['’]s)?(\W*)$", tok)
            if m and m.group(2).lower() in self.ipa:
                flush()
                out.append(f"{m.group(1)}{self.ipa[m.group(2).lower()]}{'z' if m.group(3) else ''}{m.group(4)}")
            else:
                plain.append(tok)
        flush()
        return " ".join(o for o in out if o)

    def synthesize(self, text: str, out: Path) -> tuple[Path, float]:
        if self.ipa:
            self.last_phonemes = self.to_phonemes(text)
            audio, sr = self._engine().create(self.last_phonemes, voice=self.voice, speed=self.speed,
                                              lang=self.lang, is_phonemes=True)
        else:
            audio, sr = self._engine().create(text, voice=self.voice, speed=self.speed, lang=self.lang)
        raw = out.with_suffix(".raw.wav")
        with wave.open(str(raw), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(sr)
            f.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
        ffmpeg("-i", str(raw), "-ar", "48000", "-ac", "1", str(out))
        raw.unlink()
        return out, 0.0
