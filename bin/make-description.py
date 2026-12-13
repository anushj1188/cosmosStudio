"""Generate YouTube + Instagram descriptions for a Gita verse.

    python bin/make-description.py <VERSE_ID> [--translation "custom english translation"]

Reads content/gita/<VERSE_ID>/authored.yaml. Writes:
  content/gita/<VERSE_ID>/description-yt.txt
  content/gita/<VERSE_ID>/description-ig.txt

Fields pulled from authored.yaml:
  - script.payoff         → narrative recap paragraph
  - script.hook_variants[0].text  → fallback if payoff is short
  - recitation.padas[*].deva + .words[*].iast → Sanskrit + transliteration block
  - metadata.title       → NOT used in the description body (title is a separate upload field)

The English translation is optional: pass --translation "..." or leave the
placeholder for you to fill in after reading the verse."""

from __future__ import annotations

import argparse
import re
import sys
import unicodedata
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
TAG = re.compile(r"\{\w+(?:\s+[\d.]+)?\}")


def _plain(text: str) -> str:
    return TAG.sub("", text).replace("  ", " ").strip()


def _ascii(text: str) -> str:
    return unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")


def _verse_range(vid: str) -> tuple[str, str]:
    """bg-01-04-06 -> ('Verses 4-6', '7'); bg-01-03 -> ('Verse 3', '4')."""
    m = re.match(r"^bg-(\d+)-(\d+)(?:-(\d+))?$", vid)
    if not m:
        return ("Verse ?", "?")
    _ch, start, end = m.groups()
    if end:
        return (f"Verses {int(start)}-{int(end)}", str(int(end) + 1))
    return (f"Verse {int(start)}", str(int(start) + 1))


def _recap(script: dict) -> str:
    parts = [script.get("setup", ""), *script.get("beats", []), script.get("payoff", "")]
    full = " ".join(_plain(p) for p in parts if p)
    # Keep it to ~3 sentences max for description readability
    sents = re.split(r"(?<=[.!?])\s+", full)
    return " ".join(sents[:3]).strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("vid")
    ap.add_argument("--translation", default="", help="override the English translation line")
    args = ap.parse_args()

    job = REPO / "content/gita" / args.vid
    yp = job / "authored.yaml"
    if not yp.exists():
        sys.exit(f"missing: {yp}")

    a = yaml.safe_load(yp.read_text())
    script = a.get("script") or {}
    padas = (a.get("recitation") or {}).get("padas") or []

    label, next_v = _verse_range(args.vid)
    recap = _recap(script)
    deva = "\n".join(pd["deva"] for pd in padas if pd.get("deva"))
    translit = "\n".join(
        " ".join(_ascii(w["iast"]) for w in pd.get("words", [])) for pd in padas
    ).strip()
    translation = args.translation or "<fill in English translation>"

    body = f"""Bhagavad Gita Chapter 1, {label}, explained in 60 seconds. 🪷

{recap}

{deva}

{translit}

"{translation}"

📖 {label} of 700
▶️ Next: Verse {next_v}
"""

    yt_tail = """
⏱️ No time to read the Gita? Subscribe to @cosmicRitham: one verse at a time, in 60 seconds.
📷 Instagram: @cosmic.ritham

#BhagavadGita #Gita #Shorts #cosmicRitham
"""

    ig_tail = """
⏱️ No time to read the Gita? Follow @cosmic.ritham for one verse at a time, in 60 seconds.
🎬 Full series on YouTube: cosmicRitham

#BhagavadGita #Gita #Krishna #Mahabharata #Sanskrit #cosmicRitham
"""

    (job / "description-yt.txt").write_text(body + yt_tail)
    (job / "description-ig.txt").write_text(body + ig_tail)
    print(f"  wrote {job}/description-yt.txt")
    print(f"  wrote {job}/description-ig.txt")


if __name__ == "__main__":
    main()
