"""ffmpeg/ffprobe wrappers + retry helper. Used by providers/f5_tts.py and
providers/whisper_stt.py."""
from __future__ import annotations

import json
import logging
import random
import subprocess
import time
from pathlib import Path
from typing import Any, Callable, TypeVar

T = TypeVar("T")

log = logging.getLogger("forge")


class RetryableError(Exception):
    pass


def with_retries(fn: Callable[[], T], attempts: int = 4, base_delay: float = 1.0,
                 what: str = "") -> T:
    last: Exception | None = None
    for i in range(attempts):
        try:
            return fn()
        except RetryableError as e:
            last = e
            d = base_delay * (2 ** i) * (0.5 + random.random())
            log.warning("retry %d/%d %s: %s (sleep %.1fs)", i + 1, attempts, what, e, d)
            time.sleep(d)
    raise last  # type: ignore[misc]


class FFmpegError(RuntimeError):
    pass


def ffmpeg(*args: str, capture: bool = False) -> str:
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-y", "-loglevel", "error", *args]
    log.debug("$ %s", " ".join(cmd))
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise FFmpegError(f"ffmpeg failed ({r.returncode}): {r.stderr.strip()[:500]}")
    return r.stdout if capture else ""


def ffprobe(path: Path) -> dict[str, Any]:
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", str(path)],
        capture_output=True, text=True, check=True,
    )
    return json.loads(r.stdout)


def media_duration(path: Path) -> float:
    return float(ffprobe(path)["format"]["duration"])
