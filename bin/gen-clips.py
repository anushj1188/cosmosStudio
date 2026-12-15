"""Generate AI keyframe images and video clips for `ai_video` recipe scenes.

Usage:
    python bin/gen-clips.py <EPISODE_ID> [--channel <ch>] [--force] [--images-only] [--strict]

Runs sequentially to stay within laptop unified memory budgets.
When `ltx-2-mlx` is not installed (and `--strict` is omitted), falls back cleanly
by staging keyframe PNGs under `remotion/public/<episode>/images/` so Remotion
still renders with smooth Ken Burns motion.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from agent.channels import channel_config, resolve_channel  # noqa: E402
from agent.util import ffmpeg  # noqa: E402
from providers.ltx_video import (  # noqa: E402
    find_ltx_runner,
    generate_scene_clip,
    snap_to_ltx_frame_grid,
)
from providers.mflux_image import find_mflux_bin, generate_image  # noqa: E402


def _norm_tok(w: str) -> str:
    return re.sub(r"[^\w]", "", w.lower())


def find_phrase_span(
    words: list[dict], phrase: str, pos: int = 0
) -> tuple[float, float, int] | None:
    """Locate consecutive `phrase` words in Whisper `timings.json` -> `(start, end, next_pos)`."""
    toks = [_norm_tok(w["word"]) for w in words]
    want = [_norm_tok(w) for w in phrase.split() if _norm_tok(w)]
    if not want:
        return None
    hit = next(
        (i for i in range(pos, len(toks) - len(want) + 1) if toks[i : i + len(want)] == want),
        None,
    )
    if hit is None:
        return None
    start = max(0.0, float(words[hit]["start"]) - 0.03)
    end = float(words[hit + len(want) - 1]["end"]) + 0.08
    return (round(start, 3), round(end, 3), hit + len(want))


def _resolve_repo_path(raw: str) -> Path:
    p = Path(raw)
    if p.is_absolute():
        return p
    if (REPO / p).exists():
        return REPO / p
    if (REPO / "remotion" / "public" / p).exists():
        return REPO / "remotion" / "public" / p
    return REPO / p


def _stage_image_to_public(img_path: Path, episode_id: str, scene_id: str) -> str:
    """Copy a workspace keyframe into `remotion/public/<episode>/images/` for staticFile()."""
    rel = f"{episode_id}/images/{scene_id}{img_path.suffix or '.png'}"
    dest = REPO / "remotion" / "public" / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    if img_path.resolve() != dest.resolve():
        shutil.copy2(img_path, dest)
    return rel


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("episode_id")
    ap.add_argument("--channel", default=None)
    ap.add_argument("--force", action="store_true", help="bypass clip/image SHA-256 cache")
    ap.add_argument(
        "--images-only", action="store_true", help="only generate missing keyframe PNGs"
    )
    ap.add_argument("--strict", action="store_true", help="fail if ltx-2-mlx is unavailable")
    args = ap.parse_args()

    recipe_path = REPO / "remotion" / "public" / "recipes" / f"{args.episode_id}.json"
    if not recipe_path.is_file():
        sys.exit(f"missing recipe: {recipe_path}")

    recipe = json.loads(recipe_path.read_text())
    channel = resolve_channel(REPO, args.episode_id, args.channel or recipe.get("channel"))
    ch_cfg = channel_config(REPO, channel)
    ltx_cfg = ch_cfg.get("ltx") or {}

    ai_scenes = [
        (i, sc) for i, sc in enumerate(recipe.get("scenes", [])) if sc.get("type") == "ai_video"
    ]
    if not ai_scenes:
        print(f"    [clips] no ai_video scenes in {args.episode_id}")
        return

    runner, _ = find_ltx_runner()
    stills_only = args.images_only or (ch_cfg.get("visual_mode") == "stills")
    has_ltx = bool(runner) and not stills_only
    if not has_ltx and not stills_only:
        msg = "ltx-2-mlx not found — keeping keyframe image fallback for Remotion"
        if args.strict:
            sys.exit(f"    [clips] {msg}")
        print(f"    [clips] WARN: {msg}")

    job_dir = REPO / "content" / channel / args.episode_id
    voice_wav = job_dir / "voice.wav"
    timings_path = job_dir / "timings.json"
    words = json.loads(timings_path.read_text()).get("words", []) if timings_path.is_file() else []
    word_pos = 0

    changed = False
    for idx, sc in ai_scenes:
        scene_id = sc.get("id") or f"scene_{idx:02d}"
        lp = sc.get("ltx_params") or {}

        # 1. Resolve or generate keyframe image
        img_rel = sc.get("image")
        img_path = _resolve_repo_path(img_rel) if img_rel else None
        end_img_rel = sc.get("end_image")
        end_img_path = _resolve_repo_path(end_img_rel) if end_img_rel else None
        if sc.get("image_prompt") and (not img_path or not img_path.is_file() or args.force):
            if img_path is None:
                img_path = REPO / "style" / channel / "images" / args.episode_id / f"{scene_id}.png"
            model_name = str(lp.get("image_model") or "flux2-klein-4b")
            if find_mflux_bin(model_name) or args.strict:
                print(f"    [image] {scene_id} → {img_path.relative_to(REPO)}")
                generate_image(
                    prompt=sc["image_prompt"],
                    output_path=img_path,
                    model=model_name,
                    seed=int(sc.get("seed") or lp.get("seed") or (100 + idx)),
                    force=args.force,
                )
        if img_path and img_path.is_file():
            public_img = _stage_image_to_public(img_path, args.episode_id, scene_id)
            if sc.get("image_public") != public_img:
                sc["image_public"] = public_img
                changed = True

        if not has_ltx:
            continue

        # 2. Compute scene duration (locked frames or Whisper-snapped span)
        fps = int(lp.get("fps") or ltx_cfg.get("frame_rate") or 24)
        if lp.get("lock_frames") and lp.get("frames"):
            dur = int(lp["frames"]) / fps
        elif sc.get("from") is not None and sc.get("to") is not None:
            dur = max(1.0, float(sc["to"]) - float(sc["from"]))
        else:
            dur = float(sc.get("duration_sec") or 4.0)

        snapped_frames = snap_to_ltx_frame_grid(dur, fps=fps)
        dialogue_wav: Path | None = None
        phrase = sc.get("dialogue_phrase")
        if phrase and words and voice_wav.is_file():
            span = find_phrase_span(words, str(phrase), pos=word_pos)
            if span:
                t0, t1, word_pos = span
                clip_t0 = (
                    max(0.0, min(t0, float(sc["from"]))) if sc.get("from") is not None else t0
                )
                target_audio_dur = round(snapped_frames / fps + 0.15, 3)
                dialogue_wav = (
                    REPO
                    / "remotion"
                    / "public"
                    / args.episode_id
                    / "clips"
                    / f"{scene_id}_dialogue.wav"
                )
                dialogue_wav.parent.mkdir(parents=True, exist_ok=True)
                ffmpeg(
                    "-ss",
                    f"{clip_t0:.3f}",
                    "-t",
                    f"{max(0.5, t1 - clip_t0):.3f}",
                    "-i",
                    str(voice_wav),
                    "-af",
                    f"apad=whole_dur={target_audio_dur:.3f}",
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    str(dialogue_wav),
                )
            else:
                print(f"    [clips] WARN: dialogue_phrase not found for {scene_id}: {phrase!r}")

        prompt = sc.get("motion_prompt") or sc.get("prompt")
        if not prompt:
            print(f"    [clips] WARN: {scene_id} has no prompt/motion_prompt — skipping")
            continue

        clip_rel = f"{args.episode_id}/clips/{scene_id}.mp4"
        clip_out = REPO / "remotion" / "public" / clip_rel
        mode_tag = " [a2v]" if dialogue_wav else (" [start→end]" if end_img_path else "")
        print(f"    [clips] {scene_id}{mode_tag} ({dur:.2f}s) → {clip_rel}")
        generate_scene_clip(
            prompt=prompt,
            output_path=clip_out,
            duration_sec=dur,
            seed=int(sc.get("seed") or lp.get("seed") or (100 + idx)),
            image_path=img_path if (img_path and img_path.is_file()) else None,
            end_image_path=end_img_path if (end_img_path and end_img_path.is_file()) else None,
            audio_path=dialogue_wav,
            model_id=str(lp.get("model") or ltx_cfg.get("model") or "dgrauet/ltx-2.3-mlx-q4"),
            width=int(lp.get("width") or 480),
            height=int(lp.get("height") or 832),
            fps=fps,
            low_ram=bool(lp.get("low_ram", False)),
            force=args.force,
        )
        snapped_frames = snap_to_ltx_frame_grid(dur, fps=fps)
        clip_dur = round(snapped_frames / fps, 3)
        if sc.get("clip_src") != clip_rel:
            sc["clip_src"] = clip_rel
            changed = True
        if sc.get("clip_duration_sec") != clip_dur:
            sc["clip_duration_sec"] = clip_dur
            changed = True

    if changed:
        recipe_path.write_text(json.dumps(recipe, indent=2, ensure_ascii=False) + "\n")
        print(f"    [clips] updated {recipe_path.name}")


if __name__ == "__main__":
    main()
