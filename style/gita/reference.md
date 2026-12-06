# Style Reference — Gita, Verse by Verse

Blocks between `<!-- prompt:... -->` markers are injected verbatim into every image prompt.

## Art style
<!-- prompt:style -->
Modern 2D animated storybook in the Studio Ghibli tradition — hand-painted with soft watercolour
washes, clean gentle outlines (not bold ink), warm cinematic lighting, normal human proportions,
expressive painterly faces with wind-touched hair and quiet wonder, flat background planes with
soft atmospheric depth. Vertical 9:16 framing. Warm devotional palette: cream faces, saffron and
maroon cloth, indigo nights, oil-lamp gold. Dignified, contemplative tone.
<!-- /prompt:style -->

## Palette
| name    | hex     | use                                  |
|---------|---------|--------------------------------------|
| night   | #141833 | skies, palace shadows, card panels   |
| indigo  | #1F2A5A | mid-tones, armies at a distance      |
| saffron | #F28C28 | lamp light, banners, caption keywords|
| gold    | #D4A72C | ornament, crowns, titles             |
| cream   | #F5E6C8 | faces, cloth, card text              |
| maroon  | #7A1F2B | active-word box, royal drapery       |

## Character asset rules (for generating transparent character PNGs)
<!-- prompt:character_asset_rules -->
Standalone full-body figure on a solid flat chroma-key green background (#00FF66), head to toe
visible, centred, no scenery, no floor, no cast shadow, no props beyond what the character
personally carries. Same design across every shot of the character: same face, same cloth, same
jewellery.
<!-- /prompt:character_asset_rules -->

## Backdrop rules (for generating standalone scene PNGs, no characters)
<!-- prompt:backdrop -->
Standalone scene backdrop with no characters and no text. Wide 9:16 vertical composition: clear
foreground, midground and sky, warm cinematic Ghibli lighting, soft painterly atmosphere, flat
layered depth. Leave the central lower half visually open — characters are composited there in
post.
<!-- /prompt:backdrop -->

## Recurring characters
<!-- prompt:character:dhritarashtra -->
Dhritarashtra — an elderly blind king, long white beard, eyes gently closed, ornate gold crown
and maroon-and-gold robes; posture heavy with worry. Same design in every shot.
<!-- /prompt:character:dhritarashtra -->

<!-- prompt:character:sanjaya -->
Sanjaya — calm counsellor and charioteer, middle-aged, neatly bearded, cream and saffron
garments, a soft golden glow in his eyes showing his divine sight; calm gaze into the distance.
Same design in every shot.
<!-- /prompt:character:sanjaya -->

## Rules
- Traditional, respectful iconography; no caricature, no humour at the figures' expense.
- War is shown through banners, conch shells, dust and distant ranks — never blood or gore.
- No text, letters or Devanagari inside generated images; all text is added in post.
- No real people's likenesses; no logos or modern objects.

## Negative prompt
<!-- prompt:negative -->
photorealistic, 3d render, text, letters, devanagari script, watermark, logo, blood, gore,
weapons striking bodies, extra limbs, deformed hands, extra fingers, distorted face, open
eyes on the blind king, modern clothing, neon colours, chibi proportions, big-head cartoon,
cel-shading, hard black ink outlines
<!-- /prompt:negative -->
