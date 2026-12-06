"""F5-TTS + Whisper for any verse. Called by bin/render-verse.

Usage:  python bin/regen-voice.py <VERSE_ID>
Expects content/gita/<VERSE_ID>/authored.yaml; writes voice.wav, timings.json,
and tts_input.txt into the same dir."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))
os.environ.setdefault("PYTHONHASHSEED", "0")

from providers.f5_tts import F5TTS  # noqa: E402
from providers.whisper_stt import WhisperSTT  # noqa: E402


def ensure_tls() -> None:
    """Route Python's ssl through the macOS keychain via truststore, so
    HuggingFace downloads work behind corporate TLS-inspection proxies."""
    try:
        import truststore
        truststore.inject_into_ssl()
    except ImportError:
        pass


def write_json(path: Path, obj) -> Path:
    data = obj.model_dump(mode="json") if hasattr(obj, "model_dump") else obj
    path.write_text(json.dumps(data, indent=2))
    return path


def respell(text: str, lexicon: dict) -> str:
    """TTS-only respellings, one token per word so timings map back 1:1."""
    if not lexicon:
        return text
    low = {k.lower(): v for k, v in lexicon.items()}
    out = []
    for w in text.split():
        m = re.match(r"^(\W*)([\w'’-]+?)('s|’s)?(\W*)$", w)
        if m and m.group(2).lower() in low:
            rep = low[m.group(2).lower()]
            if len(rep.split()) != 1:
                raise ValueError(
                    f"pronunciation for {m.group(2)!r} must be one token (use hyphens): {rep!r}"
                )
            w = f"{m.group(1)}{rep}{m.group(3) or ''}{m.group(4)}"
        out.append(w)
    return " ".join(out)


ensure_tls()

if len(sys.argv) != 2:
    sys.exit("usage: python bin/regen-voice.py <VERSE_ID>")
verse_id = sys.argv[1]
JOB = REPO / "content/gita" / verse_id
if not (JOB / "authored.yaml").exists():
    sys.exit(f"missing: {JOB}/authored.yaml")

ch = yaml.safe_load((REPO / "config/channels/gita.yaml").read_text())
voice_cfg = ch["voice"]
lex = voice_cfg.get("pronunciations") or {}
speed = float(voice_cfg.get("speed", 1.0))
ref_text = voice_cfg["sample_text"]

prov = yaml.safe_load((REPO / "config/providers.yaml").read_text())
tts_free = prov["tts"]["free"]
sample = REPO / tts_free["sample"]
device = tts_free.get("device", "mps")

authored = yaml.safe_load((JOB / "authored.yaml").read_text())
s = authored["script"]
parts = [
    authored.get("opener", ""),
    s["hook_variants"][0]["text"],
    s["setup"],
    *s["beats"],
    s["payoff"],
    s["loop_line"],
]
original = re.sub(r"\s+", " ", " ".join(p.strip().replace("\n", " ") for p in parts if p)).strip()

spoken = respell(original, lex)
(JOB / "tts_input.txt").write_text(spoken + "\n")
print(f"    [respell] {len(spoken.split())} tokens; preview: {spoken[:200]}...")

if len(original.split()) != len(spoken.split()):
    sys.exit(f"    token drift: original={len(original.split())} spoken={len(spoken.split())}")

print(f"    [tts] F5-TTS device={device} speed={speed}")
tts = F5TTS(sample=sample, ref_text=ref_text, device=device, speed=speed)
voice_path, _ = tts.synthesize(spoken, JOB / "voice.wav")
print("    [tts] voice.wav written")

print("    [stt] Whisper small.en int8")
stt = WhisperSTT(model="small.en", compute_type="int8", min_match=0.70)
timings, _ = stt.word_timings(voice_path, spoken)
print(f"    [stt] {len(timings.words)} word timings, {timings.duration:.3f}s")

original_words = original.split()
if len(timings.words) == len(original_words):
    timings.words = [
        w.model_copy(update={"word": sw})
        for w, sw in zip(timings.words, original_words, strict=True)
    ]
else:
    n_t, n_o = len(timings.words), len(original_words)
    print(f"    [captions] WARN: {n_t} vs {n_o} words — captions keep respellings")

write_json(JOB / "timings.json", timings)
print(f"    [done] {JOB}")
