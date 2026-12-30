#!/usr/bin/env python3
"""Fit a character's recorded voice to the lips of a talking clip, sound by sound (free, no API calls).

The video model speaks the quoted line itself while it animates the mouth. That speech is the exact timing of the
lips, but its voice changes from clip to clip. This tool keeps our own cast voice and bends its timing onto the
clip's speech (dynamic time warping of the sound, then a pitch-true stretch), like studio dubbing software.

  dub.py STORY [--lang te] [--only s04,s15]

Works on scenes with "lines" and "dub": true (optional "lips": {"te": [0.5, 3.2]} = when the mouth is seen speaking;
[[0.4, 1.0], [1.4, 2.6]] = phrase by phrase, when the clip's own sound misleads; "dubTail": 0.4 = a short scene end). Needs the raw take (run gen_voice.py first) and the clip.
Writes audio/<lang>/<scene>.mp3 + .json, timed to the clip after its "clipFrom". Run it again after gen_voice.py.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from mutagen.mp3 import MP3

from common import ENGINE_DIR, die, load_story, story_dir, story_formats, story_langs, write_json
from gen_voice import PAUSE, SPEECH_DB, ffmpeg_cmd, spread_words

SR, HOP = 24000, 240  # 10 ms steps
SLOW, FAST = 0.62, 1.7  # limits for bending a voice; beyond them it stops sounding natural
RENDER_DELAY = 0.12  # render.py starts a voice 3 frames into its scene, mp3 decoding adds ~20 ms


def read(path: Path) -> np.ndarray:
    with tempfile.TemporaryDirectory() as tmp:
        w = Path(tmp) / "a.wav"
        subprocess.run([*ffmpeg_cmd(), "-v", "error", "-y", "-i", str(path.resolve()), "-vn", "-ac", "1", "-ar", str(SR), str(w)],
                       cwd=ENGINE_DIR, check=True)
        with wave.open(str(w)) as h:
            return np.frombuffer(h.readframes(h.getnframes()), "<i2").astype(float) / 32768


def features(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """13 cepstral values per 10 ms (what is said, not who says it) and the loudness in dB."""
    n = 1024
    x = np.pad(x, (n // 2, n))
    k = (len(x) - n) // HOP
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::HOP][:k] * np.hanning(n)
    spec = np.abs(np.fft.rfft(fr)) ** 2
    mel = lambda f: 1127 * np.log(1 + f / 700)
    pts = np.linspace(mel(120), mel(7000), 34)
    f = mel(np.fft.rfftfreq(n, 1 / SR))
    bank = np.array([np.clip(np.minimum((f - a) / (b - a), (c - f) / (c - b)), 0, None) for a, b, c in zip(pts, pts[1:], pts[2:])])
    lm = np.log(spec @ bank.T + 1e-7)
    dct = np.cos(np.pi / 32 * (np.arange(32) + .5)[None] * np.arange(1, 14)[:, None])
    return lm @ dct.T, 10 * np.log10((fr ** 2).mean(1) + 1e-10)


def spans(db: np.ndarray, gap: float = .12, drop: float = 32) -> list[tuple[int, int]]:
    """Runs of speech, in 10 ms steps."""
    on = db > max(np.percentile(db, 97) - drop, np.percentile(db, 8) + 7)
    out: list[list[int]] = []
    for i in np.flatnonzero(on):
        if out and i - out[-1][1] <= gap * 100:
            out[-1][1] = i
        else:
            out.append([i, i])
    return [(a, b + 1) for a, b in out if b - a >= 4]


def warp(ref: np.ndarray, own: np.ndarray, ref_on: np.ndarray, own_on: np.ndarray) -> np.ndarray:
    """For every step of our voice: the matching step in the clip's speech."""
    norm = lambda m, on: (m - m[on].mean(0)) / (m[on].std(0) + 1e-6)
    a, b = norm(ref, ref_on), norm(own, own_on)
    delta = lambda m: np.gradient(m, axis=0) * 2
    a, b = np.hstack([a, delta(a)]), np.hstack([b, delta(b)])
    cost = np.sqrt(np.maximum((a ** 2).sum(1)[:, None] + (b ** 2).sum(1)[None] - 2 * a @ b.T, 0) / a.shape[1])
    cost = np.where(ref_on[:, None] & own_on[None], cost, np.where(ref_on[:, None] | own_on[None], 2.2, .1))
    n, m = cost.shape
    acc, back = np.full((n + 1, m + 1), np.inf), np.zeros((n + 1, m + 1), np.int8)
    acc[0, 0] = 0
    hold_r, hold_o = np.where(own_on, .55, .02), np.where(ref_on, .55, .02)  # waiting is free only in silence
    for i in range(1, n + 1):
        diag, up, c = acc[i - 1, :-1], acc[i - 1, 1:] + hold_r, cost[i - 1]
        best, row, bk = np.minimum(diag, up) + c, acc[i], back[i]
        first = np.where(diag <= up, 0, 1)
        for j in range(1, m + 1):
            left = row[j - 1] + c[j - 1] + hold_o[i - 1]
            row[j], bk[j] = (left, 2) if left < best[j - 1] else (best[j - 1], first[j - 1])
    i, j, hits = n, m, [[] for _ in range(m)]
    while i > 0 and j > 0:
        hits[j - 1].append(i - 1)
        k = back[i, j]
        i, j = (i - 1, j - 1) if k == 0 else (i - 1, j) if k == 1 else (i, j - 1)
    last, out = 0.0, np.zeros(m)
    for j, h in enumerate(hits):
        last = float(np.mean(h)) if h else last
        out[j] = last
    return out


def stretch(x: np.ndarray, src: np.ndarray, dst: np.ndarray) -> np.ndarray:
    """Pitch-true stretch: input second src[k] lands on output second dst[k] (overlap-add with best-fitting grains)."""
    n, hop, seek = 720, 360, 200
    win = np.hanning(n + 1)[:n]
    total = int(dst[-1] * SR) + n
    out, gain = np.zeros(total + n), np.zeros(total + n)
    x = np.pad(x, (n, 3 * n))
    follow = None
    for at in range(0, total, hop):
        p = int(np.interp(at / SR, dst, src) * SR) + n
        if follow is not None:
            lo, hi = max(0, p - seek), min(len(x) - n, p + seek)
            if hi > lo:
                want = x[follow:follow + n]
                cand = np.lib.stride_tricks.sliding_window_view(x[lo:hi + n], n)[::4]
                p = lo + 4 * int(np.argmax(cand @ want / (np.sqrt((cand ** 2).sum(1)) + 1e-6)))
        p = min(p, len(x) - 2 * n)
        out[at:at + n] += x[p:p + n] * win
        gain[at:at + n] += win
        follow = p + hop
    return out[:total] / np.maximum(gain[:total], .3)


def fit(own: np.ndarray, ref: np.ndarray, lips: list | None = None) -> tuple[np.ndarray, list[str], float]:
    """Try the clip's sounds with and without the first and last ones: steps, cloth or a thud are not speech.
    "lips" (first and last second the mouth is seen speaking) settles it where the sound alone misleads."""
    fo, fr = features(own), features(ref)
    so, sr = spans(fo[1]), spans(fr[1])
    if not so or not sr:
        raise RuntimeError("no speech found")
    if lips and isinstance(lips[0], list):  # one span per phrase, read from the mouth: used exactly as given
        return lay(own, fo, fr, so, [(round(p * 100), round(q * 100)) for p, q in lips])
    if lips:
        lo, hi = (round(v * 100) for v in lips)
        sr = [[max(a, lo), min(b, hi)] for a, b in sr if min(b, hi) - max(a, lo) >= 4] or [[lo, hi]]
        sr[0][0], sr[-1][1] = (lo if sr[0][0] - lo < 60 else sr[0][0]), (hi if hi - sr[-1][1] < 60 else sr[-1][1])
        return lay(own, fo, fr, so, [tuple(q) for q in sr])
    need = sum(b - a for a, b in so)
    tries = [sr[i:len(sr) - j] for i in range(min(3, len(sr))) for j in range(min(3, len(sr) - i))]
    tries = [q for q in tries if sum(b - a for a, b in q) > .55 * need] or [sr]
    return max((lay(own, fo, fr, so, q) for q in tries), key=lambda r: r[2])


def lay(own: np.ndarray, fo, fr, so: list, sr: list) -> tuple[np.ndarray, list[str], float]:
    (fo, do), (fr, dr) = fo, fr
    on = lambda sp, n: np.isin(np.arange(n), np.concatenate([np.arange(a, b) for a, b in sp]))
    a0, a1, b0, b1 = sr[0][0], sr[-1][1], so[0][0], so[-1][1]
    path = warp(fr[a0:a1], fo[b0:b1], on(sr, len(dr))[a0:a1], on(so, len(do))[b0:b1]) + a0
    phrases = [[a, b] for a, b in spans(do, .16)]
    out, notes, free, bends = np.zeros(int((a1 / 100 + 1.5) * SR)), [], 0.0, []
    for k, (a, b) in enumerate(phrases):
        knots = np.unique(np.linspace(a, b - 1, max(2, round((b - a) / 14) + 1)).astype(int))
        dst = np.array([np.median(path[max(0, j - b0 - 4):j - b0 + 5]) for j in knots]) / 100
        dst[0], dst[-1] = path[a - b0] / 100, path[b - 1 - b0] / 100
        src = knots / 100
        for _ in range(60):  # smooth and keep every stretch within what sounds natural
            step = np.clip(np.diff(dst), np.diff(src) / FAST, np.diff(src) / SLOW)
            mid = (dst[0] + dst[-1]) / 2
            dst = np.concatenate([[0], np.cumsum(step)])
            dst += mid - dst[-1] / 2
            if len(dst) > 2:
                dst[1:-1] = .7 * dst[1:-1] + .15 * (dst[:-2] + dst[2:])
        dst += max(0, free - dst[0])
        pre = min(.09, a / 100 - (phrases[k - 1][1] / 100 if k else 0), dst[0] - (free if k else 0))
        pre = max(pre, .01)
        post = min(.16, (phrases[k + 1][0] / 100 if k < len(phrases) - 1 else len(own) / SR) - b / 100)
        post = max(post, .02)
        s2, d2 = np.concatenate([[src[0] - pre], src, [src[-1] + post]]), np.concatenate([[dst[0] - pre], dst, [dst[-1] + post]])
        seg = stretch(own[max(0, int(s2[0] * SR)):int(s2[-1] * SR) + 1], s2 - s2[0], d2 - d2[0])[:int((d2[-1] - d2[0]) * SR)]
        i, o = min(len(seg) // 3, int(pre * SR)) or 1, min(len(seg) // 3, int(post * SR)) or 1
        seg[:i] *= np.linspace(0, 1, i)
        seg[-o:] *= np.linspace(1, 0, o)
        at = max(0, int(d2[0] * SR))
        out = np.pad(out, (0, max(0, at + len(seg) - len(out))))
        out[at:at + len(seg)] += seg
        free = dst[-1] + .02
        speed = np.diff(src) / np.diff(dst)
        bends += list(speed)
        notes.append(f"{dst[0]:.2f}-{dst[-1]:.2f}s x{(src[-1] - src[0]) / (dst[-1] - dst[0]):.2f}")
    env = lambda q, n: np.convolve(np.pad(np.clip(q, np.percentile(q, 97) - 32, None), (0, max(0, n - len(q))), "edge")[:n], np.ones(5) / 5, "same")
    n = min(a1 + 20, len(dr))
    only = np.where(on(sr, n + 400)[:n], dr[:n], dr.min())
    match = float(np.corrcoef(env(features(out)[1], n)[max(0, a0 - 20):], env(only, n)[max(0, a0 - 20):])[0, 1]) - .15 * sum(x > FAST - .05 or x < SLOW + .03 for x in bends) / len(bends)
    return out, notes, match


def level(x: np.ndarray) -> np.ndarray:
    w = SR // 20
    rms = np.sqrt((x[:len(x) // w * w].reshape(-1, w) ** 2).mean(1))
    v = np.abs(x) * 10 ** (SPEECH_DB / 20) / np.sqrt((rms[rms > rms.max() * .08] ** 2).mean())
    return np.sign(x) * np.where(v <= .6, v, .6 + .3 * np.tanh((v - .6) / .3))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang")
    ap.add_argument("--only")
    a = ap.parse_args()
    d = story_dir(a.story)
    s = load_story(d)
    only = set(a.only.split(",")) if a.only else None
    jobs = [(sc, l) for l in (a.lang.split(",") if a.lang else story_langs(s)) for sc in s["scenes"]
            if sc.get("dub") and (sc.get("lines") or {}).get(l) and (not only or sc["id"] in only)]
    if not jobs:
        die('no scenes with "dub": true and "lines"')

    def one(job):
        sc, lang = job
        meta = d / "audio" / lang / f"{sc['id']}.json"
        clip = next((p for p in (d / "clips" / sub / f"{name}_{lang}.mp4" for name in (sc["id"], f"{sc['id']}_1") for sub in ("raw", story_formats(s)[0])) if p.exists()), None)
        if not meta.exists() or not clip:
            return f"{lang}/{sc['id']}: skipped (needs gen_voice.py and gen_clips.py first)"
        key = json.loads(meta.read_text(encoding="utf-8"))["key"]
        raw = d / "build" / "voice_raw" / f"{lang}_{sc['id']}_{key}.wav"
        out, notes, match = fit(read(raw), read(clip), (sc.get("lips") or {}).get(lang))
        start = sc.get("clipFrom") or 0
        start = float(start.get(lang, 0) if isinstance(start, dict) else start) + RENDER_DELAY
        out = level(out[int(start * SR):])
        end = np.flatnonzero(np.abs(out) > .01)[-1] / SR
        if sc.get("dubTail"):  # seconds kept after the last word; the scene lasts as long as this recording
            out = out[:int((end + float(sc["dubTail"])) * SR)]
        with tempfile.TemporaryDirectory() as tmp:
            w = Path(tmp) / "o.wav"
            with wave.open(str(w), "wb") as h:
                h.setnchannels(1), h.setsampwidth(2), h.setframerate(SR)
                h.writeframes((np.clip(out, -1, 1) * 32767).astype("<i2").tobytes())
            mp3 = meta.with_suffix(".mp3")
            subprocess.run([*ffmpeg_cmd(), "-y", "-v", "error", "-i", str(w), "-b:a", "128k", str(mp3.resolve())], cwd=ENGINE_DIR, check=True)
        text = sc["narration"][lang]
        write_json(meta, {**json.loads(meta.read_text(encoding="utf-8")), "duration": round(MP3(mp3).info.length, 3), "dub": round(match, 2),
                          "speechEnd": round(end + .1, 3), "words": spread_words(PAUSE.sub(" ", text), end)})
        return f"{lang}/{sc['id']}: match {match:.2f}  " + "  ".join(notes)

    with ThreadPoolExecutor(3) as ex:
        for line in ex.map(one, jobs):
            print(line, flush=True)


if __name__ == "__main__":
    main()
