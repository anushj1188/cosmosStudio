# Gita channel

Channel-specific guide for the Bhagavad Gita verse-by-verse series. For the generic pipeline, see the top-level `README.md` / `development.md`.

---

## Episode shape

Each episode = one verse (or a tight cluster like 1.4–1.6).

Four things each `authored.yaml` ships:

1. **Chanted Sanskrit opener** (`recitation.padas`) — 4 padas of the Devanagari verse, chanted by Parler's "Aman" voice before the English narration.
2. **English script** (`script.*`) — hook → setup → beats → payoff → loop_line, narrated by Parler's "Raghav" voice.
3. **CTA question** — the last sentence of `loop_line` is a question; the same question goes in `metadata.*.pinned_comment` so it also pins as the first comment.
4. **Subscribe outro** — added automatically from `content/gita/_outro/subscribe_cta.mp4` by `bin/render-verse` step 7.

---

## Recitation padas — the dict shape

The reciter needs to know how many words each pada has so word-level caption timings line up. Shape:

```yaml
recitation:
  padas:
    - deva: "दृष्ट्वा तु पाण्डवानीकं"
      words:
        - {iast: "dṛiṣhṭvā"}
        - {iast: "tu"}
        - {iast: "pāṇḍavānīkaṁ"}
    - deva: "व्यूढं दुर्योधनस्तदा"
      words:
        - {iast: "vyūḍhaṁ"}
        - {iast: "duryodhanastadā"}
    # 2 more padas …
```

- `deva` is the Devanagari string fed to Parler's reciter.
- `words[].iast` are the romanised words — used only to weight per-word duration inside each pada.
- Verse-end markers (`।`, `॥N॥`) are omitted; they're not spoken.

To skip the chant entirely, leave `recitation:` out.

### Pre-rendered recitation

If a clean recitation already exists (e.g. produced out-of-band and saved as a wav), drop it at `content/gita/_slokas/<episode>-sloka-f5_tts.wav`. `regen-voice.py` splices that file instead of re-generating. The filename includes `-f5_tts-` for historical reasons; the file can come from any TTS.

---

## Voices (Parler descriptions)

`config/channels/gita.yaml → voice.parler`:

- **Raghav** — narrator. *"Indian English, deep and warm, slightly expressive, slow and unhurried."*
- **Aman** — reciter. *"Slow and reverent, deep and steady with a low pitch, like a temple chant."*

Narration tones (`voice.parler.tones`): `calm` (default), `hushed`, `grave`, `warm`, `tense`, `anxious`. Prefix a sentence in the authored script with `{hushed}` or similar to switch tone mid-narration.

Pronunciation lexicon lives at `voice.pronunciations` in the same file — one token per entry, hyphens for syllable breaks (e.g. `Dhritarashtra: "Dree-ta-raash-tra"`). Captions always show the real spelling.

---

## Shipped assets

**Characters (19, all rigged):** `arjuna, bhima, bhishma, dhritarashtra, sanjaya, duryodhana, drona, draupadi, karna, yudhishthira, nakula_sahadeva, kunti, gandhari, shakuni, abhimanyu, dushasana, krishna, krishna_vishvarupa, vyasa`

**Backgrounds (7):** `bg_battlefield, bg_battlefield_dusk, bg_palace, bg_sabha_court, bg_celestial, bg_ashram, bg_chariot_interior`

**Props / overlays:** `army_kaurava, army_pandava, chariot, oil_lamp, gandiva_bow, panchajanya_conch, pandava_conches, sudarshana_chakra, gada_mace, lotus, inverted_tree, saree_cloth, fire_flames, fire_torch, lamp_flame_variants, god_rays, dust_haze, mist, celestial_halo, audience_silhouettes, horse_silhouettes, child_silhouettes, banners_flags, devanagari_plaque_frame, plaque_dharmakshetre, plaque_chapter, plaque_sloka_wide`

**Poses** (used in `dialogue` / `reflection` / `spotlight`): `idle, sanjaya_reporting, dhrit_grieving, dhrit_listening`. New poses go in `remotion/src/GitaShort.tsx` (channel-level code, not per-episode).

---

## Episode id convention

`bg-<chapter>-<verse>` — e.g. `bg-01-02`, `bg-02-47`. Multi-verse episodes use the first verse (`bg-01-04` holds verses 1.4–1.6). `bin/render-verse` derives the Remotion composition id by stripping `bg-`, dropping dashes, and prepending `Bg` → `Bg0102`.
