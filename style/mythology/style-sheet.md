# Mythology — Channel Style Sheet

Reusable pacing, visual, and caption rules for AI-video storytelling shorts (`type: ai_video`).
Copy this file to `style/<new-channel>/style-sheet.md` when launching a new channel and adjust
the cadence, hook rules, and visual anchors from 2–3 reference Reels.

## 1. Format & Pacing
- **Aspect / Canvas**: `9:16` (`1080×1920` Remotion output; LTX renders at `480×832` and upscales cleanly).
- **Target length**: 25–45 seconds (4–6 scenes, ~3.5–5.5 s per scene).
- **Hook rule**: First sentence must create immediate visual curiosity within 3.5 seconds.
- **Cut cadence**: Cut on every sentence/beat using `"cue"` markers so Whisper timings lock scene boundaries to narration.

## 2. Visual Direction
- **Style**: Warm, cinematic 3D animated film look, golden morning/temple light, rich saturated colours, shallow depth of field.
- **Consistency**: Always lock characters with shared textual anchors (or canonical PNGs in `style/<channel>/characters/`) passed as `--image` seeds to `ltx-2-mlx`.
- **Camera**: Gentle push-ins, subtle orbits, or slow pull-backs—avoid fast cuts or erratic camera motion.

## 3. Captions & Safe Zones
- **Captions**: Word-pop captions centered in the lower safe zone (`bottom: 280` in `Captions.tsx`), dark translucent pill with top/bottom gradient scrims over full-bleed video.
- **Top chip**: Short 2–4 word scene badge (`y: 120`, gold pill) when a scene introduces a beat.
- **Watermark**: Channel logo top-right (`brand_logo.svg`), outside Reels/Shorts right-edge button stack.

## 4. Audio & Loudness
- **Narration**: Warm storytelling delivery (`Divya` Parler voice at `1.0x`, configured in `config/channels/mythology.yaml`), plain ASCII spellings for names (`respell:`).
- **Mix**: `-14 LUFS`, `-1.5 dBTP` true peak; ambient AI-video audio muted (`ambient_volume: 0`) so voice + devotional music bed stay clean.

## 5. Script & LTX Directing Rules (Important for Clean Animation)
- **Write short, concrete visual beats (2.5–5s each):** Match each line directly to one visual action rather than cramming two actions into one 10s shot.
- **No prop-to-face travel in one shot:** Never ask I2V to pick up a bowl/object from a table and bring it to a face (causes teleporting props). Cut from *holding the bowl* → a *close-up keyframe where the finger is already touching the forehead*.
- **Keep characters grounded:** Specify *"feet planted firmly on the floor, gentle subtle movement, no jumping or floating"* on multi-character wide shots; save full embraces for a settled hug keyframe.
- **Dialogue vs Narration:** Use `"dialogue_phrase"` (`ltx-2-mlx a2v`) on direct quoted speech so characters lip-sync naturally, and keep 3rd-person narration over establishing/reaction shots.
- **Check keyframes first:** Run `./run.sh clips --images-only --channel <ch> <id>` and inspect generated PNGs before spending GPU time on LTX video clips.
