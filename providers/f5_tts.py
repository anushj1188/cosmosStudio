"""F5-TTS (Chen et al., CC-BY-NC 4.0 model weights) — zero-shot voice clone with a
reference audio + its transcript. Non-commercial weights; publishable=False."""
from __future__ import annotations

import logging
from pathlib import Path

from agent.util import ffmpeg
from providers.base import ProviderNotConfigured

log = logging.getLogger("forge")


class F5TTS:
    name = "f5_tts"
    publishable = False  # F5-TTS v1 weights are CC-BY-NC — non-commercial only

    def __init__(self, sample: Path, ref_text: str, device: str = "mps", speed: float = 1.0):
        if not sample.exists():
            raise ProviderNotConfigured(f"F5-TTS reference sample missing: {sample}")
        if not ref_text.strip():
            raise ProviderNotConfigured("F5-TTS needs `voice.sample_text` — the transcript of the sample.")
        self.sample, self.ref_text, self.device, self.speed = sample, ref_text, device, speed
        self._m = None

    def synthesize(self, text: str, out: Path) -> tuple[Path, float]:
        if self._m is None:
            from f5_tts.api import F5TTS as _F
            log.info("loading F5-TTS on %s — first run downloads ~1.5 GB", self.device)
            self._m = _F(device=self.device)
        raw = out.with_suffix(".raw.wav")
        self._m.infer(ref_file=str(self.sample), ref_text=self.ref_text, gen_text=text,
                      speed=self.speed, remove_silence=True, file_wave=str(raw))
        ffmpeg("-i", str(raw), "-ar", "48000", "-ac", "1", str(out))
        raw.unlink()
        return out, 0.0
