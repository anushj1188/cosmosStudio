"""Voice audition: Indic Parler-TTS (ai4bharat, Apache-2.0) on the bg-01-01 lines.

Run with the separate Parler venv (torch lives there, not in .venv):
    ~/.venvs/parler/bin/python bin/audition-parler.py [OUT_DIR]

Writes one wav per (line, voice) plus all.wav — every clip in order with a spoken-free gap —
so the voices can be compared by ear. Same lines as the Kokoro samples.
"""

from __future__ import annotations

import sys
import time
from pathlib import Path

import truststore

truststore.inject_into_ssl()  # macOS keychain certs: works behind TLS-inspecting proxies

import numpy as np  # noqa: E402
import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from parler_tts import ParlerTTSForConditionalGeneration  # noqa: E402
from transformers import AutoTokenizer  # noqa: E402

OUT = Path(sys.argv[1] if len(sys.argv) > 1 else "content/tts_auditions/parler")
OUT.mkdir(parents=True, exist_ok=True)

QUALITY = (
    "The recording is of very high quality, with very clear audio and the voice sounding close up."
)
NARRATOR = (
    "{n} speaks in a calm, warm, deep voice with an Indian English accent, slightly expressive, "
    "like a storyteller, at a moderate pace with a low pitch. " + QUALITY
)
KING = (
    "{n} speaks in an old, deep, anxious voice, slow and slightly expressive, with a low pitch. "
    + QUALITY
)
RECITE = (
    "{n} recites slowly and reverently in a deep, steady voice with a low pitch, "
    "like a temple chant. " + QUALITY
)

LINES = [  # (tag, text, description template, voices to try)
    (
        "sanjaya",
        "I am Sanjaya. The blind king Dhritarashtra cannot see the battlefield of Kurukshetra, "
        "so I tell him what I see.",
        NARRATOR,
        ["Raghav", "Kabir", "Dinesh", "Vikas", "Thoma"],
    ),
    (
        "king",
        "On the field of dharma, at Kurukshetra, my sons and the sons of Pandu, eager for battle, "
        "what did they do?",
        KING,
        ["Ravi", "Jatin", "Rohit"],
    ),
    (
        "verse",
        "धर्मक्षेत्रे कुरुक्षेत्रे समवेता युयुत्सवः। मामकाः पाण्डवाश्चैव किमकुर्वत सञ्जय॥",
        RECITE,
        ["Aryan", "Rohit", "Aman"],
    ),
]

dev = "mps" if torch.backends.mps.is_available() else "cpu"
t0 = time.time()
model = ParlerTTSForConditionalGeneration.from_pretrained("ai4bharat/indic-parler-tts").to(dev)
tok = AutoTokenizer.from_pretrained("ai4bharat/indic-parler-tts")
dtok = AutoTokenizer.from_pretrained(model.config.text_encoder._name_or_path)
sr = model.config.sampling_rate
print(f"loaded on {dev} in {time.time() - t0:.0f}s, sr={sr}")

reel = []
for tag, text, desc, voices in LINES:
    for v in voices:
        torch.manual_seed(0)
        t = time.time()
        d = dtok(desc.format(n=v), return_tensors="pt").to(dev)
        p = tok(text, return_tensors="pt").to(dev)
        audio = model.generate(
            input_ids=d.input_ids,
            attention_mask=d.attention_mask,
            prompt_input_ids=p.input_ids,
            prompt_attention_mask=p.attention_mask,
        )
        a = audio.cpu().numpy().squeeze().astype(np.float32)
        f = OUT / f"{tag}_{v.lower()}.wav"
        sf.write(f, a, sr)
        reel += [a, np.zeros(int(0.8 * sr), np.float32)]
        print(f"{f.name}: {len(a) / sr:.1f}s audio in {time.time() - t:.0f}s")
sf.write(OUT / "all.wav", np.concatenate(reel), sr)
print(f"done -> {OUT}")
