<p align="center">
  <img src="style/gita/brand/logo.svg" width="200" alt="cosmosStudio logo" />
</p>

# cosmosStudio

A **channel-agnostic** pipeline for vertical animated short-form videos. Write a script, write a scene plan, render.

**Voice**: your own cloned voice via F5-TTS. **Timing**: Whisper (word-level sync). **Picture**: Remotion renders every scene from a recipe JSON + rigged SVG characters you drew in Figma. **No LLM in the render loop. No per-episode code edits.**

The first shipped channel is **Gita** — a Bhagavad Gita verse-by-verse series. The pipeline is not tied to it. Any channel (mythology, history, biography, explainer, kids, a company product series) that needs *narrated voice → character animation → captions → final MP4* fits the same shape.

---

## Quick start

**CLI:**

```bash
./run.sh bg-01-02            # render one episode
./run.sh new  bg-01-04       # scaffold stub authored.yaml + recipe.json
./run.sh list                # list episodes with ✓/A/R status flags
```

**Web dashboard** — browse channels, scaffold new episodes, click Render, watch live log tails, play the finished MP4 inline:

```bash
./run.sh web                 # http://localhost:3000
```

The dashboard is the same pipeline — it just spawns `./run.sh <id>` under the hood and streams the log back. First launch auto-installs `fastapi + uvicorn` via `uv`.

Produces `content/gita/<episode-id>/remotion.mp4`. See [setup.md](setup.md) first to install deps and record your voice.

---

## What it does

One episode = one file pair:

- `content/<channel>/<episode-id>/authored.yaml` — script, facts, metadata (you write this)
- `remotion/public/recipes/<episode-id>.json` — scene plan + props (you write this)

Then `bin/render-verse <episode-id>` orchestrates:

1. **Parler** narrates the script; an optional recited opener (from `authored.recitation.padas`) is prepended in the same voice bed
2. **Whisper** extracts word-level timings for caption sync
3. **Remotion** renders scenes (React-based, recipe-driven)
4. **ffmpeg** faststart-remuxes to MP4, then concats the recurring `_outro/subscribe_cta.mp4`

Output: `content/<channel>/<episode-id>/final.mp4` (with the subscribe CTA) and `remotion.mp4` (without it) in ~5–8 min total.

```mermaid
flowchart LR
    A[authored.yaml] --> B[Parler narration + optional recited opener]
    A --> C[recipe.json]
    B --> D[voice.wav]
    D --> E[Whisper]
    E --> F[timings.json]
    C --> G[Remotion]
    F --> G
    G --> H[remotion.mp4]
    H --> I[concat subscribe CTA]
    I --> J[final.mp4]
```

---

## Episode files

Each episode ships two files. `authored.yaml` is the words (script, optional recited opener, metadata). `recipe.json` is the visuals (scenes, chip text, backgrounds). The pipeline won't render until both exist.

For the full shape with every field explained, see [development.md](development.md). For channel-specific conventions (e.g. Sanskrit recitation padas), see the channel docs under `docs/<channel>/`.

---

## Scene types

Nine scene types ship. Each is a React component in `remotion/src/GitaShort.tsx`; props are typed in [`remotion/src/recipe.ts`](remotion/src/recipe.ts).

| Type | What it renders |
|---|---|
| `title` | Scroll plaque with multi-line opener text + chip + orbiting lamp |
| `hook` | Dark spotlit backdrop + eyebrow + big pulsing headline + chip |
| `two_armies` | Silhouettes split by a dashed divider + keyword chip |
| `dialogue` | Two rigged characters + tag chips + background |
| `verse_plaque` | Card with primary + secondary text, counter chips, caption |
| `emphasis` | One big pulse, other greys out |
| `reflection` | Glyph (lotus/tree/…) + two characters + optional dividing line |
| `spotlight` | One character large and centred under a soft light, slow push-in |
| `outro` | Two characters rise + halo + headline + chip stack |

Every scene may also carry `"cue": "<first words spoken in it>"` — `bin/mix-audio.py` snaps `from`/`to` to the voice timings, so scenes stay in sync no matter how long the narration ends up. A separate 6 s **subscribe CTA** is concat'd after every render from `content/<channel>/_outro/subscribe_cta.mp4` — not a scene type, a post-step.

---

## Project structure

```
bin/                        render-verse (bash) + regen-voice.py (F5-TTS / Whisper worker)
remotion/               Remotion React renderer (channel-generic)
  src/                      GitaShort.tsx, recipe.ts, RiggedSvg.tsx, Captions.tsx
  public/
    svg/                    character + background + prop library (mirrored from style/)
    recipes/                per-episode scene plans (gitignored output OK; recipes checked in)
    <episode>/              per-episode voice.wav + timings.json (gitignored)
    brand_logo.svg          channel watermark
config/
  channels/<channel>.yaml   voice ref, pronunciations lexicon, palette
  providers.yaml            F5-TTS + Whisper adapter config
style/<channel>/
  svg/                      master SVG asset library
  reference.md              art direction for the channel
  brand/logo.svg            channel logo
content/<channel>/<ep>/     authored.yaml + rendered output   (entire directory gitignored)
agent/, providers/          minimal Python (F5-TTS, Whisper wrappers)
```

---

## Adding a new channel

The `gita` channel is one example. To add another — say `rumi` (Rumi quatrains with a different cast) or `startup` (founder-story shorts):

1. **Channel config**: `config/channels/<channel>.yaml` — copy `config/channels/gita.yaml` as a starting point. Edit: voice settings, pronunciations lexicon, palette, `art_style.name`.
2. **Art library**: `style/<channel>/svg/` — new characters, backgrounds, props as SVGs. Each character SVG has named joint groups (`head`, `torso`, `upper_arm_R`, etc.); pivots in `style/<channel>/svg/pivots.json`. Use `style/gita/svg/` as the structural reference.
3. **Brand logo**: `style/<channel>/brand/logo.svg` → also copy into `remotion/public/brand_logo.svg` for render (one-time per channel setup).
4. **Voice reference**: record 10–15 s of the narrator's voice, place at `content/tts_auditions/ref_<name>.wav`, point `config/channels/<channel>.yaml → voice.sample` at it.
5. **Mirror SVGs**: `cp style/<channel>/svg/*.svg remotion/public/svg/`.
6. **Episodes**: write `content/<channel>/<ep-id>/authored.yaml` + `remotion/public/recipes/<ep-id>.json`.
7. **Render**: `bin/render-verse <ep-id>`. *(Script is named for the first channel but is channel-agnostic.)*

The React renderer file is called `GitaShort.tsx` for historical reasons — it is **channel-agnostic**. Rename it to `Episode.tsx` on the day the second channel ships.

---

## Documentation

- **[setup.md](setup.md)** — install Python + Node deps, record your voice (one-time machine setup)
- **[development.md](development.md)** — write and render a new episode end-to-end
- **[docs/gita/](docs/gita/README.md)** — the Bhagavad Gita channel's conventions (recitation shape, shipped characters/backgrounds/props, voice descriptions)
- **[CLAUDE.md](CLAUDE.md)** — technical repo guide for agents / Claude Code

---

## Tech stack

- [**Indic Parler-TTS**](https://huggingface.co/ai4bharat/indic-parler-tts) — default English narrator (Apache-2.0, publishable); description-driven voices like "Raghav" and "Aman" from `config/channels/<channel>.yaml`
- [**Kokoro-82M**](https://github.com/thewh1teagle/kokoro-onnx) — alternative narrator (Apache-2.0, publishable); IPA-driven, supports a speaker cast
- [**F5-TTS**](https://github.com/SWivid/F5-TTS) — optional zero-shot voice clone (CC-BY-NC, non-commercial); kept behind the `.[f5]` extra
- [**faster-whisper**](https://github.com/SYSTRAN/faster-whisper) — speech-to-text + word-level timings for caption sync
- [**Remotion 4**](https://www.remotion.dev) — React-based video framework; one generic composition dispatches scene types from the recipe
- **Rigged SVG characters** — drawn in Figma, pivot-driven joint rotations
- **ffmpeg** — mux, loudnorm, concat (subscribe CTA stitched after every render)

---

## Principles

- **No LLM in the render loop.** Every episode is data only — script + scene plan + voice timings. Zero code changes per episode.
- **Data-driven scenes.** One generic React component dispatches scene types from the recipe.
- **Reusable assets.** Characters, backgrounds, props live in `style/<channel>/svg/`; Remotion mirrors them. Draw once, use in every episode.
- **Privacy by design.** Voice-reference WAVs, generated voice.wavs, and rendered MP4s are all gitignored. Models cache locally.

---

**License**: [MIT](LICENSE) — anyone can use, modify, and ship. · **Built with**: F5-TTS, Whisper, Remotion, React, TypeScript, Python
