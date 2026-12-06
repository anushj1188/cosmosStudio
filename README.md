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

1. **F5-TTS** narrates the respelled script using your cloned voice
2. **Whisper** extracts word-level timings for caption sync
3. **Remotion** renders scenes (React-based, recipe-driven)
4. **ffmpeg** faststart-remuxes to MP4

Output: `content/<channel>/<episode-id>/remotion.mp4` in ~4–6 min total.

```mermaid
flowchart LR
    A[authored.yaml] --> B[F5-TTS]
    A --> C[recipe.json]
    B --> D[voice.wav]
    D --> E[Whisper]
    E --> F[timings.json]
    C --> G[Remotion]
    F --> G
    G --> H[frames]
    H --> I[ffmpeg mux]
    D --> I
    I --> J[final.mp4]
```

---

## Example: `authored.yaml`

Lives at `content/<channel>/<episode-id>/authored.yaml`. **The `content/` directory is gitignored** — a fresh clone has no examples checked in, so the full example is reproduced here.

```yaml
# content/gita/bg-01-02/authored.yaml
topic: "Bhagavad Gita 1.2"
opener: "Bhagavad Gita. Chapter one, verse two."

facts:
  - claim: "Verse 1.2 is spoken by Sanjaya, narrating to Dhritarashtra."
    source: "Bhagavad Gita 1.2 (Sanskrit text)"
    verified: true
  - claim: "Duryodhana approached Drona under the pretense of respect, but actually to palliate his own nervousness."
    source: "Swami Mukundananda commentary on BG 1.2"
    verified: true

script:
  hook_variants:
    - {text: "The king who demanded war now walks to his teacher afraid.", score: 8.7}
    - {text: "Duryodhana saw the Pandava army — and his courage cracked.", score: 8.5}
  setup: >-
    Sanjay answers the blind king. On the battlefield, Duryodhana has seen
    the Pandava army drawn up for war — and it is larger than he expected.
  beats:
    - >-
      He is the cruel prince who demeaned the Pandavas since childhood.
      Now, standing before their massed troops, his certainty breaks.
    - >-
      He walks to Dronacharya, his teacher, under the pretense of respect.
    - >-
      But the move is confession.
  payoff: "The next nine verses of the Gita come from a frightened king trying to look brave."
  loop_line: "The war he insisted on is already testing him."
  keywords: [Sanjay, Duryodhana, Drona, Pandava, army, teacher, afraid, fear]

metadata:
  title: "The King Who Was Afraid — Bhagavad Gita 1.2"
  description: |
    Sanjay tells the blind king what his son did on the battlefield.
    Duryodhana — the prince who demanded this war — walks to his teacher
    Drona the moment he sees the Pandava army.
  tags: [bhagavad gita 1.2, duryodhana, dronacharya, mahabharata]
```

**Hard rules**:
- Total 120–160 spoken words (~45–60 s at F5-TTS pacing).
- Hook under 12 words, period at end.
- Every claim in `facts:` cited or marked `verified: false`.
- Proper nouns the TTS mispronounces → add to `config/channels/<channel>.yaml` → `voice.pronunciations` (one token per entry, hyphens for syllable breaks).
- Fields the pipeline reads: `topic`, `opener`, `script.hook_variants[0].text`, `script.setup`, `script.beats[]`, `script.payoff`, `script.loop_line`, `script.keywords`. `facts` and `metadata` are not consumed by the renderer (they're for your records + future publishing).

---

## Example: `recipe.json`

Lives at `remotion/public/recipes/<episode-id>.json`. Scene types + their `props` are typed in [`remotion/src/recipe.ts`](remotion/src/recipe.ts).

```json
{
  "verse_id": "bg-01-02",
  "channel_bug": "G",
  "audio": "bg-01-02/voice.wav",
  "timings": "bg-01-02/timings.json",
  "scenes": [
    {
      "type": "title", "from": 0.0, "to": 3.5,
      "props": {
        "book_chip": "BHAGAVAD GITA · 1.2",
        "deva": [
          "सञ्जय उवाच",
          "दृष्ट्वा तु पाण्डवानीकं",
          "व्यूढं दुर्योधनस्तदा",
          "आचार्यमुपसङ्गम्य राजा वचनमब्रवीत् ॥२॥"
        ],
        "latin": "Bhagavad Gita 1.2 · Sanjay said"
      }
    },
    {
      "type": "hook", "from": 3.5, "to": 8.0,
      "props": {
        "eyebrow": "A KING WHO",
        "headline": "DEMANDED WAR",
        "chip": "NOW WALKS AFRAID"
      }
    },
    {
      "type": "two_armies", "from": 8.0, "to": 14.0,
      "props": {
        "left_army": "army_pandava",
        "right_army": "army_pandava",
        "keyword": "PANDAVA ARMY",
        "background": "bg_battlefield_dusk"
      }
    },
    {
      "type": "dialogue", "from": 14.0, "to": 26.0,
      "props": {
        "left":  { "char": "duryodhana", "pose": "idle", "label": "DURYODHANA", "chip_tint": "maroon" },
        "right": { "char": "drona",      "pose": "idle", "label": "DRONA · TEACHER", "chip_tint": "cool" },
        "background": "bg_palace"
      }
    },
    {
      "type": "dialogue", "from": 26.0, "to": 36.0,
      "props": {
        "left":  { "char": "dhritarashtra", "pose": "dhrit_listening",    "label": "BLIND KING",   "chip_tint": "maroon" },
        "right": { "char": "sanjaya",       "pose": "sanjaya_reporting",  "label": "DIVINE SIGHT", "chip_tint": "cool", "icon": "👁" },
        "background": "bg_palace"
      }
    },
    {
      "type": "outro", "from": 36.0, "to": 45.7,
      "props": {
        "left_char": "duryodhana",
        "right_char": "drona",
        "halo_svg": "lotus",
        "headline": "NINE VERSES FOLLOW.",
        "chips": ["BHAGAVAD GITA · 1.3 — 1.11", "ONE SHAKEN KING"]
      }
    }
  ]
}
```

**8 scene types**:

| Type | What it renders |
|---|---|
| `title` | Scroll plaque with full verse text + chip + orbiting lamp |
| `hook` | Dark spotlit backdrop + eyebrow + big pulsing headline + chip |
| `two_armies` | Silhouettes split by a dashed divider + keyword chip |
| `dialogue` | Two rigged characters + tag chips + background |
| `verse_plaque` | Verse card + two counter chips + caption |
| `emphasis` | One big pulse, other greys out |
| `reflection` | Glyph (lotus/tree/…) + two characters + dividing line |
| `outro` | Two characters rise + halo + headline + chip stack |

Props per type are in [`remotion/src/recipe.ts`](remotion/src/recipe.ts). Scene times (`from`/`to`) are seconds; they should add up to (or be ≤) the voice duration in `timings.json`.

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

## What's shipped in the `gita` channel

**19 rigged characters**: Krishna, Arjuna, Dhritarashtra, Sanjaya, Duryodhana, Drona, Bhishma, Karna, Yudhishthira, Bhima, Nakula+Sahadeva, Vyasa, Krishna Vishvarupa, Draupadi, Dushasana, Kunti, Gandhari, Shakuni, Abhimanyu.

**7 backgrounds**: Battlefield (dawn), Battlefield (dusk), Palace, Sabha court, Celestial, Ashram, Chariot interior.

**10 props**: chariot, oil lamp, gandiva bow, panchajanya conch, pandava conches (5 variants), sudarshana chakra, gada mace, lotus, inverted tree, Devanagari plaque frame.

Episodes rendered: `bg-01-01`, `bg-01-02`, `bg-01-03`.

---

## Documentation

- **[setup.md](setup.md)** — install Python + Node deps, record your voice (one-time machine setup)
- **[development.md](development.md)** — write and render a new episode end-to-end
- **[CLAUDE.md](CLAUDE.md)** — technical repo guide for Claude Code

---

## Tech stack

- [**F5-TTS**](https://github.com/SWivid/F5-TTS) — zero-shot voice cloning (CC-BY-NC weights)
- [**faster-whisper**](https://github.com/SYSTRAN/faster-whisper) — speech-to-text + word timings
- [**Remotion 4**](https://www.remotion.dev) — React-based video framework
- **Rigged SVG characters** — drawn in Figma, pivot-driven joint rotations
- **ffmpeg** — video remux

---

## Principles

- **No LLM in the render loop.** Every episode is data only — script + scene plan + voice timings. Zero code changes per episode.
- **Data-driven scenes.** One generic React component dispatches scene types from the recipe.
- **Reusable assets.** Characters, backgrounds, props live in `style/<channel>/svg/`; Remotion mirrors them. Draw once, use in every episode.
- **Privacy by design.** Voice-reference WAVs, generated voice.wavs, and rendered MP4s are all gitignored. Models cache locally.

---

**License**: [MIT](LICENSE) — anyone can use, modify, and ship. · **Built with**: F5-TTS, Whisper, Remotion, React, TypeScript, Python
