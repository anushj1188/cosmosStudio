# Setup — one-time machine prep

Install dependencies, verify system tools, record your voice. After this, see [development.md](development.md).

---

## Requirements

- **macOS** (Apple Silicon recommended) or Linux with MPS/CUDA
- **Python 3.11+**
- **Node 18+**
- **ffmpeg** + **ffprobe** on `$PATH`
- **uv** (or `pip`) for Python package management

---

## Step 1: Python environment

```bash
uv venv
uv pip install -e .
```

Installs deps from `pyproject.toml`: kokoro-onnx, faster-whisper, pydantic, pyyaml, numpy, truststore.

Indic Parler-TTS (default TTS: ai4bharat, Apache-2.0 weights, multilingual Indian voices).
It needs torch, so it lives in its own venv, called from `providers/parler_worker.py`:

```bash
uv venv --python 3.12 ~/.venvs/parler
VIRTUAL_ENV=~/.venvs/parler uv pip install "git+https://github.com/huggingface/parler-tts.git" soundfile truststore "protobuf>=5.26"
```

The model is gated: sign in at huggingface.co, click "Agree and access repository" on
https://huggingface.co/ai4bharat/indic-parler-tts, create a Read token, then run
`~/.venvs/parler/bin/hf auth login` in a normal terminal. The 3.6 GB model downloads on the first render.
Voices are descriptions in `config/channels/gita.yaml` → `voice.parler` (narrator Raghav, recitation Aman).

Kokoro model files (alternative TTS, Apache-2.0 weights, fine for a monetised channel):

```bash
mkdir -p data/models && cd data/models
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx
curl -LO https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin
cd ../..
```

Optional voice clone (non-commercial CC-BY-NC weights, pulls torch): `uv pip install -e ".[f5]"` and set
`tts.free.adapter: f5_tts` in `config/providers.yaml`. Step 4 below only applies to F5.

Model weights (~2 GB F5-TTS + ~500 MB Whisper) auto-download on first use into `~/.cache/huggingface/`.

**Optional — web dashboard extras**:

```bash
uv pip install -e ".[web]"
```

Adds `fastapi + uvicorn` so `./run.sh web` can serve the browser dashboard. Skip this if you only use the CLI. The `./run.sh web` command auto-installs these on first launch anyway.

---

## Step 2: Node toolchain (Remotion)

```bash
cd remotion
npm install
cd ..
```

Installs Remotion 4, React, Puppeteer, and build tools.

---

## Step 3: Verify system tools

**macOS:**
```bash
brew install ffmpeg
```

**All platforms:**
```bash
ffmpeg -version | head -1
ffprobe -version | head -1
node --version
python3 --version
```

All should print version info without errors.

---

## Step 4: Record your voice (one-time per channel)

F5-TTS learns to clone your voice from a short clean audio sample.

### Record the sample

- **Length**: 10–15 seconds of clear speech, one person.
- **Format**: mono WAV, 16-bit, 22.05 kHz (Whisper's native rate).
- **Content**: Any text you're comfortable with (e.g., a poem, prayer, or passage you want to narrate).
- **Quiet room.** Minimize background noise.
- **Tools**: Audacity (free), GarageBand, or your phone's voice recorder (export to WAV).

### Register the sample

1. Save the WAV as `content/tts_auditions/ref_<your_name>.wav`.

2. Update `config/providers.yaml`:
   ```yaml
   tts:
     free:
       sample: "content/tts_auditions/ref_<your_name>.wav"
   ```

3. Update `config/channels/gita.yaml`:
   ```yaml
   voice:
     sample_text: "exact text you read in the WAV file, word for word"
   ```

**Privacy note:** Your voice WAV is gitignored and never uploaded. F5-TTS runs locally.

---

## Step 5: Pronunciations lexicon (optional now, essential later)

Proper nouns and loan-words the TTS mispronounces go in `config/channels/<channel>.yaml` → `voice.pronunciations`:

```yaml
pronunciations:
  Yosemite: "Yoh-sem-it-ee"
  Nguyen:   "Ngwen"
```

Channel-specific lexicons (e.g. the Gita channel's cast of Sanskrit names) live in each channel's own config; see `docs/<channel>/README.md`.

**Rules:**
- One token per entry (no spaces, no commas).
- Use hyphens for syllable breaks.
- Captions always show real spelling (e.g., "Kurukshetra"). The TTS reads your respelling (e.g., "Kuruk-shetra").

---

## Step 6: Smoke test

Verify everything works by rendering one of the existing verses (voice + timings already present):

```bash
cd remotion
npx remotion render src/index.tsx Bg0101 out/smoke.mp4
cd ..
```

Should produce `remotion/out/smoke.mp4` in ~2 minutes (Chrome headless rendering 1920×1080 / 30 fps ~90 s).

If the MP4 is playable and looks right, you're set.

---

## Troubleshooting

### "ffmpeg: command not found"

Install via `brew install ffmpeg` (macOS) or your system package manager (Linux).

### "ModuleNotFoundError: No module named 'f5_tts'"

Ensure `uv pip install -e .` completed and your venv is activated.

### "No such file: ref_<name>.wav"

Path is relative to repo root. File must exist at `content/tts_auditions/ref_<name>.wav`.

### "sample_text mismatch"

The `sample_text` in gita.yaml must match your WAV transcript word-for-word (including punctuation). Whisper uses this to align timings.

---

**Next:** [development.md](development.md) — write and render your first verse.  
**Back:** [README.md](README.md)

---

## Tip: launch the dashboard

Once setup is done, you can drive the whole pipeline from a browser instead of the CLI:

```bash
./run.sh web                 # http://localhost:3000
```

Pick a channel, scaffold a new episode from a styled modal, click **Render**, watch the live log tail, play the finished MP4 inline. The dashboard is a thin wrapper — it spawns the same `./run.sh <id>` under the hood.
