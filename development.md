# Development — generate a new episode

Pre-req: [setup.md](setup.md) done.

cosmosStudio is channel-agnostic. Everything below is generic; for the `gita` channel's specifics (Sanskrit recitation shape, shipped character/background library, Parler voice descriptions), see [docs/gita/README.md](docs/gita/README.md).

---

## TL;DR

**Authoring an episode = writing BOTH files.** The pipeline won't render an episode until both are in place:
- `content/<channel>/<episode-id>/authored.yaml` — the words (script, optional recited opener, metadata)
- `remotion/public/recipes/<episode-id>.json` — the visuals (scenes, chips, backgrounds)

```bash
# 1. Scaffold stubs (creates BOTH files)
./run.sh new <episode-id>

# 2. Write the script + optional recited opener + CTA question
$EDITOR content/<channel>/<episode-id>/authored.yaml

# 3. Write the scene plan with cues that match words in the script
$EDITOR remotion/public/recipes/<episode-id>.json

# 4. Render — Parler narrates, Remotion renders, ffmpeg concats the recurring subscribe CTA
./run.sh <episode-id>
```

Result: `content/<channel>/<episode-id>/final.mp4` (with subscribe outro) and `remotion.mp4` (without).

**Prefer a GUI?** `./run.sh web` opens the dashboard at `http://localhost:3000` — pick a channel, click **➕ New episode**, enter the id in the modal, edit the two scaffolded files in your editor, then click **Render**. The dashboard streams the live log and plays the finished MP4 inline.

**`content/` is gitignored**, so a fresh clone has no `authored.yaml` examples checked in. Full examples are reproduced below.

---

## 1. `authored.yaml` — the script

Shape (fields the pipeline consumes):

```yaml
topic: "<episode title>"
opener: "<spoken over the title card, ~2 sec>"

facts:
  - claim: "<one-sentence claim>"
    source: "<citation / URL>"
    verified: true

script:
  hook_variants:
    - {text: "<under 12 words, period at end>", score: 8.5}
  setup: >-
    <2–3 sentences setting the scene>
  beats:
    - >-
      <sentence 1 of the argument>
    - >-
      <sentence 2 — the twist>
    - >-
      <sentence 3 — the implication>
  payoff: "<one-sentence conclusion>"
  loop_line: "<~8-word callback>. <CTA question for the viewer>?"
  keywords: [kw1, kw2, kw3]

# Optional: chanted opener prepended to the narration. Shape is per-channel —
# see docs/<channel>/README.md for the schema this channel expects.
recitation: {}

metadata:
  youtube:
    title: "<YouTube title under 60 chars>"
    hashtags: ["#tag1", "#tag2"]
    pinned_comment: "<CTA question for the viewer>"
```

For a full working example (with real content), see any committed `content/<channel>/<episode>/authored.yaml`.

### Hard rules

- **Total 120–160 words spoken** (≈ 45–60 s narration; add more if a recited opener is included).
- **Hook under 12 words, period at end.**
- **Every claim in `facts:` cited or marked `verified: false`.**
- **`loop_line` ends with a question.** Same question goes in `metadata.*.pinned_comment` so what the narrator asks and what gets pinned match. That's the on-screen CTA and the comment hook.
- **`recitation:` is optional** — any channel that opens with a chanted/recited line can use it. Shape and examples live in each channel's doc (e.g. [docs/gita/README.md](docs/gita/README.md) for Sanskrit padas). Drop a pre-rendered clip at `content/<channel>/_slokas/<episode>-sloka-*.wav` to splice that instead of regenerating.
- **Proper nouns the TTS mispronounces** → add to `config/channels/<channel>.yaml` → `voice.pronunciations` (one token per entry, hyphens for syllable breaks). Captions always show the real spelling.

### What the pipeline reads

Only `topic`, `opener`, `script.*`, and `keywords` are consumed by the renderer. `facts` and `metadata` are for your records + future publishing — not animated.

---

## 2. `recipe.json` — the scene plan

Minimum shape — top-level metadata + a `scenes[]` array of typed blocks. Scene types and their props are declared in [`remotion/src/recipe.ts`](remotion/src/recipe.ts).

```json
{
  "verse_id": "<episode-id>",
  "channel_bug": "<letter or ignored if brand_logo.svg is set>",
  "audio": "<episode-id>/voice.wav",
  "timings": "<episode-id>/timings.json",
  "scenes": [
    { "type": "title", "from": 0.0, "to": 4.0, "props": { /* per-type */ } },
    { "type": "hook",  "cue": "<first words spoken>", "from": 4.0, "to": 8.0, "props": { /* ... */ } }
  ],
  "sfx_cues": [],
  "caption_keywords": { "hot": [], "cool": [] }
}
```

For working recipes with every scene type populated, see any `remotion/public/recipes/<episode>.json`.

### Scene types

Only the `scenes[]` array affects the look. Each scene is one of 8 types (typed in [`remotion/src/recipe.ts`](remotion/src/recipe.ts)):

| Type | Props |
|---|---|
| `title` | `book_chip`, `deva[]`, `latin` → scroll plaque with full verse text |
| `hook` | `eyebrow`, `headline`, `chip` → giant pulsing text over spotlit backdrop |
| `two_armies` | `left_army`, `right_army`, `keyword`, `background` → silhouettes + keyword chip |
| `dialogue` | `left`, `right`, `background` → two rigged characters with tag chips |
| `verse_plaque` | `deva[]`, `latin`, `highlighted_words`, `caption` → verse card + counter chips |
| `emphasis` | `big_text`, `sub_text`, `halo_color` → one big pulse, other greys out |
| `reflection` | `glyph_svg`, `left`, `right`, `dividing_line` → symbolic glyph + two characters |
| `outro` | `left_char`, `right_char`, `halo_svg`, `headline`, `chips[]` → two characters rise |
| `spotlight` | `char`, `pose`, `background?`, `eyebrow?`, `headline`, `glow?` → one character large and centred under a soft light, slow push-in |

Every scene may also carry `"cue": "<first words spoken in it>"` (bin/mix-audio.py sets `from`/`to` from the voice's word timings),
`"music": "drop" | "low" | "swell"`, and `"sfx": "<kind>" | null`. Recipe top level: `"sfx_cues": [{"cue", "kind", "db"}]` places an
effect on a spoken phrase, and `"caption_keywords": {"hot": [...], "cool": [...]}` sets the highlighted caption words. `recitation`
(the chant's pada spans, for the title plaque highlight) is written by mix-audio.

**Cue strings must appear in the narration.** Each scene's `cue` is the literal first few words of that scene, normalised to lowercase/alphanumeric (`"The Gita's very first"` matches `"the gitas very first"`). If a cue isn't found in `timings.json`, the mixer stops with `cue not found` — fix by trimming the cue or picking different words from your script. Cue strings reference your *narration*, not the chip labels on screen; the two are independent.

To change visuals only, without regenerating the voice: `./run.sh --keep-voice <verse>`.

`from`/`to` are seconds. Keep them within the voice duration — `timings.json → .duration` after `render-verse` runs.

### Channel assets

Any value you put in `char:` / `left_char:` / `right_char:` / `glyph_svg:` / `left_army:` / `right_army:` must exist as `remotion/public/svg/<name>.svg`. Each channel ships its own SVG library under `style/<channel>/svg/` (mirror to `remotion/public/svg/`). For the `gita` channel's full character / background / prop / pose inventory, see [docs/gita/README.md](docs/gita/README.md).

---

## 3. Render

```bash
./run.sh <episode-id>
```

(equivalently `bin/render-verse <episode-id>`, or click **Render** in `./run.sh web`.)

The script, in order:

1. **Parler** narrates the respelled script → `content/<channel>/<episode-id>/voice.wav`. If `authored.recitation` is set, the chanted opener is prepended with a 0.45 s gap (either from the pre-rendered clip at `_slokas/<id>-sloka-*.wav` or generated fresh via Parler's reciter voice).
2. **Whisper** → `timings.json` (captions always show real spellings — the respell lives only inside the TTS input).
3. Mix: music bed + SFX + -14 LUFS loudnorm → `mix.wav` (also copies `mix.wav` + `timings.json` into `remotion/public/<episode-id>/`).
4. Patches `remotion/src/Root.tsx` to register the new episode (idempotent).
5. `npx remotion render` with 4 Chrome workers (1080×1920 @ 30 fps).
6. ffmpeg faststart remux → `content/<channel>/<episode-id>/remotion.mp4`.
7. ffmpeg concat: appends `content/<channel>/_outro/subscribe_cta.mp4` → `content/<channel>/<episode-id>/final.mp4`.

Total: ~5–8 minutes (Parler narration 2–4 min + Remotion render 1–2 min + concat <5 s).

---

## Subscribe outro

Every verse ends with the same recurring subscribe clip (lotus centers → "SUBSCRIBE" → bell SFX → "🔔 NEW VERSE EVERY DAY" / "NEXT · VERSE X.Y") auto-stitched by `bin/render-verse` step 7. The clip lives at `content/<channel>/_outro/subscribe_cta.mp4` and comes from the `SubscribeCTA` Remotion composition in `remotion/src/SubscribeCTA.tsx`. To tweak the wording or the bell, edit that component and re-render:

```bash
cd remotion
npx remotion render src/index.tsx SubscribeCTA \
  ../content/<channel>/_outro/subscribe_cta.mp4 --scale=1.5
```

Then the next `./run.sh <id>` picks up the new clip automatically.

## Add a new character / background / prop

1. Draw it in Figma at the convention:
   - Character: 600×1066, named joint groups (`head`, `torso`, `upper_arm_R/L`, `forearm_R/L`, `hand_R/L`, `upper_leg_R/L`, `lower_leg_R/L`, `eyes`, `brows`, `mouth`).
   - Background: 1080×1920.
   - Prop: fit-to-content.
2. Export as SVG → `style/<channel>/svg/<name>.svg`.
3. Mirror into Remotion: `cp style/<channel>/svg/<name>.svg remotion/public/svg/`.
4. **For a character**, append its joint pivots to `style/<channel>/svg/pivots.json`. See the existing entries for shape.
5. Reference the new name in your recipe's `char:` / `glyph_svg:` / `left_army:` field.

---

## Add a whole new channel

See the "Adding a new channel" section in the main [README.md](README.md#adding-a-new-channel). Summary: new `config/channels/<channel>.yaml`, new `style/<channel>/svg/` library, voice reference, and you're off. No renderer code changes.

---

## Troubleshooting

### `"token drift"` from `regen-voice.py`

A lexicon entry has multiple tokens. One token per entry, use hyphens.

### First few seconds of the MP4 stuck in QuickTime

The faststart remux step should prevent this; if it still happens, re-run `bin/render-verse` once more (idempotent).

### `"missing: style/<channel>/svg/<name>.svg"`

A recipe references an SVG that doesn't exist. Either draw it (see above) or change the recipe to use an existing name.

### Non-Latin scripts rendering wrong

Remotion uses Chrome which handles most scripts natively; no libraqm needed. If a character looks wrong, check the SVG's `font-family` — fall back fonts should include a script-appropriate face (e.g. `Noto Sans Devanagari, FreeSerif, serif`).

---

**Back**: [setup.md](setup.md) · [README.md](README.md)
