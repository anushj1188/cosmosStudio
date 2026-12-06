# Gita SVG assets

All character rigs, backgrounds, and props for the `gita` channel. Pivots for every joint of every character live in `pivots.json`.

## How the character rig works

Every limb is a nested SVG group. Rotating a parent moves its children.
Each joint group carries `data-pivot="x y"` in SVG user units (600×1066 canvas).
Rotate with `transform="rotate(angle x y)"` using that pivot.

**R is the viewer's left**, **L is the viewer's right** — labels follow the character.

### Hierarchy
```
torso
  upper_arm_R > forearm_R > hand_R
  upper_arm_L > forearm_L > hand_L
  head > brows, eyes, mouth (inside face)
upper_leg_R > lower_leg_R
upper_leg_L > lower_leg_L
```

Back layers (quiver, long hair, trailing cloth) are drawn as separate groups that match their front partner's rotation:
- Arjuna: `torso_back` follows `torso`
- Krishna: `head_back` follows `head`

### Blink / talk
- `eyes` → scale Y about its pivot
- `mouth` → scale Y or swap
- `brows` → translate Y

Dhritarashtra's eyes are drawn as closed lines (blind king) — blink has no visible effect.

### Rest-angle offsets
Some joints are drawn in a posed position; your animation angle adds to the rest:
- Sanjaya `forearm_R`: `data-rest="-152"`

Always read `data-rest` before applying rotation.

### Krishna Vishvarupa (Ch 11 hero)
Extra groups beyond the standard rig: `halo`, `flames`, `extra_heads` (`extra_head_1`–`extra_head_5`), `extra_arm_R1`–`extra_arm_R4`, `extra_arm_L1`–`extra_arm_L4`, `chakra_top_R`, `chakra_top_L`.

### Known rig limits
- Joints are cut with clip paths → **keep bends under ~100°** for clean seams.
- Krishna's arms share artwork at the shoulder → large shoulder swings show a faint cut.
- Hands have no separate fingers.

## Roster

### Characters (rigged, 600×1066)
**Core (every verse)**: krishna, arjuna, dhritarashtra, sanjaya.
**Chapter 1 battlefield**: duryodhana, bhishma, drona, karna, yudhishthira, bhima, nakula_sahadeva (mirror the SVG for the twin), vyasa.
**Mahabharata backstory** (Vastraharan, dice-game, flashbacks): draupadi, dushasana, shakuni, kunti, gandhari, abhimanyu.
**Specialty**: krishna_vishvarupa (Ch 11 universal form).

### Props held in hands
| Character | Prop | Group inside |
|---|---|---|
| Arjuna | bow | hand_L |
| Krishna | flute | hand_R |
| Krishna | peacock_feather | head |
| Dhritarashtra | staff | hand_L |
| Sanjaya | scroll | hand_L |
| Bhishma | bow | hand_L |
| Drona | bow | hand_L |
| Karna | bow | hand_L |
| Bhima | mace | hand_R |
| Duryodhana | mace | hand_L |
| Yudhishthira | staff | hand_L |
| Vyasa | staff | hand_L |
| Dushasana | saree (red cloth) | hand_R (the Vastraharan shot) |

### Backgrounds (1080×1920)
- `bg_battlefield` — Kurukshetra at dawn
- `bg_battlefield_dusk` — same place, emotional/ominous
- `bg_palace` — Dhritarashtra's private hall (intimate, lamp-lit)
- `bg_sabha_court` — Hastinapura royal assembly (public, many thrones, Vastraharan scene)
- `bg_chariot_interior` — over-the-shoulder-from-behind-Krishna POV, 4 white horses + battlefield banners in sunset. For "riding into battle" shots.
- `bg_celestial` — stars + mandala + cloud-lotus for Ch 11/15
- `bg_ashram` — hermitage for flashback / mythic references

### Standalone props
- `chariot` (1200×800) — side profile with wheels as separate groups
- `oil_lamp` (600×700) — groups: `halo`, `base`, `body`, `rim`, `spout`, `wick`, `flame`
- `gandiva_bow` (600×1000)
- `panchajanya_conch` (600×600) — Krishna's conch
- `pandava_conches` (1500×600) — groups: `devadatta` (Arjuna), `paundra` (Bhima), `anantavijaya` (Yudhishthira), `sughosha` (Nakula), `manipushpaka` (Sahadeva)
- `sudarshana_chakra` (600×600)
- `gada_mace` (400×1000)
- `lotus` (600×600)
- `inverted_tree` (600×1000) — Ch 15 ashvattha
- `devanagari_plaque_frame` (1000×500) — reusable carved border for Sanskrit text

## Sanity-check an SVG after Figma re-export

```bash
chrome="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
f=krishna.svg
w=$(grep -oE 'width="[0-9]+"' "$f" | head -1 | tr -d 'width="')
h=$(grep -oE 'height="[0-9]+"' "$f" | head -1 | tr -d 'height="')
"$chrome" --headless --disable-gpu --screenshot=/tmp/preview.png --window-size=$w,$h "file://$(pwd)/$f"
open /tmp/preview.png
```
