# Development — generate a new episode

Pre-req: [setup.md](setup.md) done.

cosmosStudio is channel-agnostic. The examples below use the `gita` channel (Bhagavad Gita verses) since that's what ships; anywhere you see `gita` or `bg-01-02`, substitute your own `<channel>` + `<episode-id>` when you fork the pipeline for a different series.

---

## TL;DR

```bash
# 1. Scaffold stubs
./run.sh new <episode-id>

# 2. Write the script
$EDITOR content/<channel>/<episode-id>/authored.yaml

# 3. Write the scene plan
$EDITOR remotion/public/recipes/<episode-id>.json

# 4. Render
./run.sh <episode-id>
```

Result: `content/<channel>/<episode-id>/remotion.mp4`.

**Prefer a GUI?** `./run.sh web` opens the dashboard at `http://localhost:3000` — pick a channel, click **➕ New episode**, enter the id in the modal, edit the two scaffolded files in your editor, then click **Render**. The dashboard streams the live log and plays the finished MP4 inline.

**`content/` is gitignored**, so a fresh clone has no `authored.yaml` examples checked in. Full examples are reproduced below.

---

## 1. `authored.yaml` — the script

Full working example. Copy, edit, save as `content/<channel>/<episode-id>/authored.yaml`:

```yaml
# content/gita/bg-01-02/authored.yaml
topic: "Bhagavad Gita 1.2"
opener: "Bhagavad Gita. Chapter one, verse two."

facts:
  - claim: "Verse 1.2 is spoken by Sanjaya, narrating to Dhritarashtra."
    source: "Bhagavad Gita 1.2 (Sanskrit text); Mahabharata, Bhishma Parva"
    verified: true
  - claim: "Duryodhana approached Drona under the pretense of respect, but actually to palliate his own nervousness at the Pandava army's size."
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
      But the move is confession. The guru is the one person he can lean on
      without losing face.
  payoff: "The next nine verses of the Gita come from a frightened king trying to look brave."
  loop_line: "The war he insisted on is already testing him."
  keywords: [Sanjay, Duryodhana, Drona, Pandava, army, teacher, afraid, fear, nine, verses]

metadata:
  title: "The King Who Was Afraid — Bhagavad Gita 1.2"
  description: |
    Sanjay tells the blind king what his son did on the battlefield.
    Duryodhana — the prince who demanded this war — walks to his teacher
    Drona the moment he sees the Pandava army.
  tags: [bhagavad gita 1.2, duryodhana, dronacharya, mahabharata]
```

### Hard rules

- **Total 120–160 words spoken** (≈ 45–60 s at F5-TTS pacing).
- **Hook under 12 words, period at end.**
- **Every claim in `facts:` cited or marked `verified: false`.**
- **Proper nouns the TTS mispronounces** → add to `config/channels/<channel>.yaml` → `voice.pronunciations` (one token per entry, hyphens for syllable breaks). Captions always show the real spelling.

### What the pipeline reads

Only `topic`, `opener`, `script.*`, and `keywords` are consumed by the renderer. `facts` and `metadata` are for your records + future publishing — not animated.

---

## 2. `recipe.json` — the scene plan

Full working example. Copy, edit, save as `remotion/public/recipes/<episode-id>.json`:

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

To change visuals only, without regenerating the voice: `./run.sh --keep-voice <verse>`.

`from`/`to` are seconds. Keep them within the voice duration — `timings.json → .duration` after `render-verse` runs.

### Available in the `gita` channel

Any value you put in `char:` / `left_char:` / `right_char:` / `glyph_svg:` must exist as `remotion/public/svg/<name>.svg`.

**Characters** (rigged): `krishna, arjuna, dhritarashtra, sanjaya, duryodhana, drona, karna, yudhishthira, bhima, nakula_sahadeva, vyasa, krishna_vishvarupa, draupadi, dushasana, kunti, gandhari, shakuni, abhimanyu, bhishma`

**Backgrounds**: `bg_battlefield, bg_battlefield_dusk, bg_palace, bg_sabha_court, bg_celestial, bg_ashram, bg_chariot_interior`

**Props / overlays**: `army_kaurava, army_pandava, god_rays, dust_haze, mist, lotus, inverted_tree, oil_lamp, gandiva_bow, panchajanya_conch, pandava_conches, sudarshana_chakra, gada_mace, saree_cloth, lamp_flame_variants, celestial_halo, child_silhouettes, horse_silhouettes, audience_silhouettes, banners_flags, fire_flames, fire_torch, devanagari_plaque_frame, plaque_dharmakshetre, plaque_chapter, plaque_sloka_wide`

**Poses for `dialogue` / `reflection`**: `idle, sanjaya_reporting, dhrit_grieving, dhrit_listening` — new poses go in `GitaShort.tsx` (one-time, channel-level code).

---

## 3. Render

```bash
./run.sh <episode-id>
```

(equivalently `bin/render-verse <episode-id>`, or click **Render** in `./run.sh web`.)

The script, in order:

1. F5-TTS the respelled narration → `content/<channel>/<episode-id>/voice.wav`
2. Whisper → `timings.json` (captions always show real spellings — the respell lives only inside the TTS input)
3. Copies both into `remotion/public/<episode-id>/`
4. Patches `remotion/src/Root.tsx` to register the new episode (idempotent)
5. `npx remotion render` with 4 Chrome workers
6. ffmpeg faststart remux → `content/<channel>/<episode-id>/remotion.mp4`

Total: ~4–6 minutes (F5-TTS 2–3 min + render 1–2 min).

---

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

### Devanagari rendering wrong

Remotion uses Chrome which handles Devanagari natively; no libraqm needed. If a character still looks wrong, check the SVG's font-family — it should be `Noto Sans Devanagari, FreeSerif, serif`.

---

**Back**: [setup.md](setup.md) · [README.md](README.md)
