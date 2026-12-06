"""Indic Parler-TTS adapter (ai4bharat, Apache-2.0 weights -> publishable).

The model needs torch, so it runs in a separate venv via providers/parler_worker.py; this
side (project .venv) only builds the job, then trims and stitches the clips at 48 kHz.
Text is synthesised one sentence at a time: Parler is most stable on short prompts, and a
fixed seed + the same description keeps the voice consistent across sentences.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

from providers.base import ProviderNotConfigured

SR = 48000
WORKER = Path(__file__).with_name("parler_worker.py")


def _read(path: Path) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "1",
                          "-ar", str(SR), "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def trim(x: np.ndarray, rel_db: float = -38.0) -> np.ndarray:
    thr = np.abs(x).max() * 10 ** (rel_db / 20)
    idx = np.nonzero(np.abs(x) > thr)[0]
    return x[max(idx[0] - 480, 0): idx[-1] + 3600] if len(idx) else x


def _frames(x: np.ndarray, n: int = 1920, hop: int = 960) -> np.ndarray:
    k = max(1, 1 + (len(x) - n) // hop)
    return np.stack([x[i * hop:i * hop + n] for i in range(k)]) if len(x) >= n else x[None, :]


def rms_voiced(x: np.ndarray) -> float:
    """RMS over the louder half of 40 ms frames (ignores pauses)."""
    e = np.sqrt((_frames(x) ** 2).mean(axis=1))
    return float(np.sqrt(np.mean(np.sort(e)[len(e) // 2:] ** 2)))


def voice_features(x: np.ndarray) -> tuple[float, float]:
    """(median pitch Hz, mean spectral centroid Hz) over voiced frames — a cheap voice fingerprint."""
    fr = _frames(x)
    e = np.sqrt((fr ** 2).mean(axis=1))
    fr = fr[e > np.percentile(e, 50)]
    lo, hi = SR // 300, SR // 60                                  # 60-300 Hz
    f0, cen = [], []
    freqs = np.fft.rfftfreq(fr.shape[1], 1 / SR)
    for f in fr:
        f = f - f.mean()
        ac = np.correlate(f, f, "full")[len(f) - 1:]
        if ac[0] <= 0:
            continue
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] / ac[0] > 0.3:
            f0.append(SR / lag)
        mag = np.abs(np.fft.rfft(f * np.hanning(len(f))))
        cen.append(float((freqs * mag).sum() / max(mag.sum(), 1e-9)))
    return float(np.median(f0)) if f0 else 0.0, float(np.mean(cen)) if cen else 0.0


def voice_print(x: np.ndarray) -> tuple[float, np.ndarray]:
    """(median pitch Hz, long-term average log spectrum in 32 bands) — pitch + timbre."""
    f0, _ = voice_features(x)
    fr = _frames(x)
    e = np.sqrt((fr ** 2).mean(axis=1))
    fr = fr[e > np.percentile(e, 50)]
    nfft = 8192                                                        # ~6 Hz bins
    spec = np.abs(np.fft.rfft(fr * np.hanning(fr.shape[1]), n=nfft, axis=1)).mean(axis=0)
    edges = np.geomspace(100, 8000, 25)
    freqs = np.fft.rfftfreq(nfft, 1 / SR)
    bands = np.array([spec[(freqs >= a) & (freqs < b)].mean() for a, b in zip(edges[:-1], edges[1:])])
    lt = 20 * np.log10(bands + 1e-9)
    return f0, lt - lt.mean()


def voice_distance(a, b) -> float:
    semis = abs(12 * np.log2(max(a[0], 1) / max(b[0], 1)))
    return semis + float(np.sqrt(np.mean((a[1] - b[1]) ** 2))) / 2


def split_passages(sents: list[list], max_words: int) -> list[list]:
    """Fewest passages <= max_words, cutting only between sentences, preferring the longest
    pauses (then a tone change). Dynamic programming over cut points."""
    n = len(sents)
    w = [len(x[0].split()) for x in sents]
    INF = float("inf")
    cost, back = [0.0] + [INF] * n, [0] * (n + 1)
    for j in range(1, n + 1):
        for i in range(j - 1, -1, -1):
            if sum(w[i:j]) > max_words and j - i > 1:
                break
            if any(sents[k][1] != sents[i][1] for k in range(i, j)):
                continue
            # each cut costs 10 (fewest passages first) minus how long the pause there is
            c = cost[i] + (10 - 4 * sents[i][2] if i else 0)
            if c < cost[j]:
                cost[j], back[j] = c, i
    cuts, j = [], n
    while j:
        cuts.append((back[j], j))
        j = back[j]
    return [sents[a:b] for a, b in reversed(cuts)]


def insert_pauses_at(x: np.ndarray, word_times: list[tuple[float, float]], sent_words: list[int],
                     pauses: list[float]) -> np.ndarray:
    """Insert pauses[j] s of silence midway between the last word of sentence j-1 and the first
    word of sentence j, using Whisper word times (seconds, one per script word)."""
    cuts, k = [], 0
    for j, nw in enumerate(sent_words):
        if j and pauses[j] > 0 and 0 < k < len(word_times):
            at = (word_times[k - 1][1] + word_times[k][0]) / 2
            cuts.append((int(at * SR), pauses[j]))
        k += nw
    for at, p in sorted(cuts, reverse=True):
        x = np.concatenate([x[:at], np.zeros(int(p * SR), np.float32), x[at:]])
    return x


def pitch_shift(x: np.ndarray, semis: float) -> np.ndarray:
    """Small pitch correction, duration kept (asetrate + atempo; fine below ~1 semitone)."""
    if abs(semis) < 0.05:
        return x
    r = 2 ** (semis / 12)
    p = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", "-",
                        "-af", f"asetrate={SR * r:.3f},aresample={SR},atempo={1 / r:.6f}",
                        "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       input=x.astype(np.float32).tobytes(), capture_output=True, check=True)
    return np.frombuffer(p.stdout, np.float32).copy()


def match_eq(x: np.ndarray, ref_lt: np.ndarray, max_db: float = 6.0) -> np.ndarray:
    """Zero-phase EQ so x's long-term spectrum (voice_print bands) matches the reference."""
    _, lt = voice_print(x)
    diff = np.clip(ref_lt - lt, -max_db, max_db)
    edges = np.geomspace(100, 8000, 25)
    centers = np.sqrt(edges[:-1] * edges[1:])
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g_db = np.interp(np.log(np.maximum(f, 1)), np.log(centers), diff, left=diff[0], right=diff[-1])
    return np.fft.irfft(X * 10 ** (g_db / 20), n=len(x)).astype(np.float32)


def insert_pauses(x: np.ndarray, sent_chars: list[int], pauses: list[float]) -> np.ndarray:
    """Insert pauses[j] seconds of silence at the natural gap before sentence j (j >= 1),
    located as the quiet run nearest that sentence's expected position by character count."""
    hop = SR // 50                                                     # 20 ms
    e = np.sqrt(np.convolve(x ** 2, np.ones(hop) / hop, mode="same")[::hop])
    quiet = e < e.max() * 10 ** (-32 / 20)
    runs, i = [], 0
    while i < len(quiet):
        if quiet[i]:
            j = i
            while j < len(quiet) and quiet[j]:
                j += 1
            if j - i >= 5:                                             # >= 100 ms
                runs.append(((i + j) / 2) * hop)
            i = j
        else:
            i += 1
    total = sum(sent_chars)
    cuts = []
    for j in range(1, len(pauses)):
        if pauses[j] > 0 and runs:
            want = sum(sent_chars[:j]) / total * len(x)
            at = min(runs, key=lambda r: abs(r - want))
            if abs(at - want) < 1.5 * SR:
                cuts.append((int(at), pauses[j]))
    for at, p in sorted(cuts, reverse=True):
        x = np.concatenate([x[:at], np.zeros(int(p * SR), np.float32), x[at:]])
    return x


TAG = re.compile(r"(\{\w+(?:\s+[\d.]+)?\})")  # {hushed}  {pause 0.6}


def strip_tags(text: str) -> str:
    return re.sub(r"\s+", " ", TAG.sub(" ", text)).strip()


def sentences(text: str) -> list[str]:
    return [s for s in re.split(r"(?<=[.?!।॥])\s+", text.strip()) if s]


class ParlerTTS:
    name = "parler"
    publishable = True

    def __init__(self, python: Path, model: str = "ai4bharat/indic-parler-tts", seed: int = 0,
                 cache: Path | None = None):
        if not python.exists():
            raise ProviderNotConfigured(f"Parler venv python not found: {python} (see setup.md)")
        self.python, self.model, self.seed, self.cache = python, model, seed, cache

    def render(self, items: list[tuple[str, str]], seeds: list[int] | None = None) -> list[np.ndarray]:
        """[(text, description)] -> trimmed 48 kHz clips, one model load for the batch.
        With a cache dir, clips already generated for the same (model, text, description, seed)
        are reused, so re-running after a script or mix change only generates what changed."""
        import hashlib
        seeds = seeds or [self.seed] * len(items)
        keys = [hashlib.sha1(json.dumps([self.model, t, d, sd], ensure_ascii=False).encode()).hexdigest()[:16]
                for (t, d), sd in zip(items, seeds)]
        with tempfile.TemporaryDirectory() as td:
            base = self.cache or Path(td)
            base.mkdir(parents=True, exist_ok=True)
            outs = [base / f"{k}.wav" for k in keys]
            todo = [{"text": t, "description": d, "seed": sd, "out": str(o)}
                    for (t, d), sd, o in zip(items, seeds, outs) if not o.exists()]
            if todo:
                (Path(td) / "job.json").write_text(json.dumps({"model": self.model, "items": todo}, ensure_ascii=False))
                r = subprocess.run([str(self.python), "-P", str(WORKER), str(Path(td) / "job.json")],
                                   env={"PYTORCH_ENABLE_MPS_FALLBACK": "1", **os.environ})
                if r.returncode:
                    sys.exit(f"    parler worker failed ({r.returncode})")
            return [trim(_read(o)) for o in outs]

    def narrate(self, segments: list[tuple[str, str]], describe, para_pause: float = 0.35,
                takes: int = 4, max_words: int = 65, scorer=None, log=print) -> np.ndarray:
        """segments: [(tone, text)] -> one take that sounds like ONE speaker.

        Parler can't voice a whole script in one generation (it skips words past ~30 s), and
        every generation is a slightly different performance. So:
          1. split into as few passages as possible, cutting only at the longest {pause} beats
             (where a join is masked by silence);
          2. generate each passage `takes` times; `scorer(text, clip) -> (accuracy, word_times)`
             (Whisper) drops takes that skip, repeat or garble words;
          3. pick the combination of takes most alike in pitch + spectrum;
          4. put each {pause N} exactly into the gap after the sentence Whisper timed;
          5. pull passages 2.. onto passage 1's pitch and long-term spectrum (match EQ), then
             level them to one loudness."""
        sents: list[list] = []                       # [text, tone, pause_before]
        for k, (tone, text) in enumerate(segments):
            pending = para_pause if k else 0.0
            for piece in TAG.split(text):
                m = re.fullmatch(r"\{(\w+)(?:\s+([\d.]+))?\}", piece)
                if m:
                    if m.group(1) == "pause":
                        pending += float(m.group(2) or 0.5)
                    else:
                        tone = m.group(1)
                    continue
                for snt in sentences(piece):
                    sents.append([snt, tone, pending])
                    pending = 0.0
        passages = split_passages(sents, max_words)
        texts = [" ".join(x[0] for x in ps) for ps in passages]
        clips = self.render([(t, describe(ps[0][1])) for t, ps in zip(texts, passages) for _ in range(takes)],
                            [self.seed + j for _ in passages for j in range(takes)])
        cands = [clips[i * takes:(i + 1) * takes] for i in range(len(passages))]
        keep, times = [], []
        for i, cs in enumerate(cands):
            res = [scorer(texts[i], c) if scorer else (1.0, None) for c in cs]
            acc = [r[0] for r in res]
            times.append([r[1] for r in res])
            keep.append([j for j, a in enumerate(acc) if a >= max(acc) - 0.02])
            log(f"    [parler] passage {i + 1}/{len(passages)}: {len(texts[i].split())} words, "
                f"take accuracy {' '.join(f'{a:.0%}' for a in acc)}")
        F = [[voice_print(c) for c in cs] for cs in cands]
        import itertools
        best, best_d = None, float("inf")
        for combo in itertools.product(*keep):
            d = sum(voice_distance(F[a][ja], F[b][jb])
                    for (a, ja), (b, jb) in itertools.combinations(enumerate(combo), 2))
            if best is None or d < best_d:
                best, best_d = combo, d
        chosen = []
        for i, j in enumerate(best):
            c = cands[i][j]
            if times[i][j]:
                c = insert_pauses_at(c, times[i][j], [len(x[0].split()) for x in passages[i]],
                                     [x[2] for x in passages[i]])
            chosen.append(c)
        # Pitch-matching removed: it shifted the CTA passage enough to sound like a
        # different voice. EQ-matching kept — same voice description, same seed; natural
        # pitch variance is tolerable, cross-passage volume still normalised below.
        ref_f0, ref_lt = voice_print(chosen[0])
        for i in range(1, len(chosen)):
            chosen[i] = match_eq(chosen[i], ref_lt)
            log(f"    [parler] passage {i + 1}: natural pitch, EQ matched to passage 1")
        target = np.median([rms_voiced(c) for c in chosen])
        out = []
        for ps, c in zip(passages, chosen):
            if out:
                out.append(np.zeros(int((0.25 + ps[0][2]) * SR), np.float32))
            out.append(c * (target / max(rms_voiced(c), 1e-6)))
        return np.concatenate(out)

    def recite(self, padas: list[dict], desc: str, text: str = "deva", lead: float = 0.3, pada_gap: float = 0.3,
               half_gap: float = 0.55, tail: float = 0.6) -> tuple[np.ndarray, list[dict]]:
        """Verse pada by pada, from `deva` (Devanagari) or `say` (a romanised reading an English
        voice keeps its own timbre on). Word timings inside a pada are proportional to IAST length."""
        clips = self.render([(p[text], desc) for p in padas])
        parts, words, t = [np.zeros(int(lead * SR), np.float32)], [], lead
        for i, (p, clip) in enumerate(zip(padas, clips)):
            d = len(clip) / SR
            weights = [len(re.sub(r"[-\s]", "", w["iast"])) for w in p["words"]]
            acc = t
            for w, wt in zip(p["words"], weights):
                span = d * wt / sum(weights)
                words.append({"word": w["iast"], "start": round(acc, 3), "end": round(acc + span, 3)})
                acc += span
            g = pada_gap if i % 2 == 0 else (half_gap if i < len(padas) - 1 else tail)
            parts += [clip, np.zeros(int(g * SR), np.float32)]
            t += d + g
        return np.concatenate(parts), words
