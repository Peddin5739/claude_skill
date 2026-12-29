"""One character = one voice, in every line of every video. voices.json (project folder) holds the locked voices of each series.

  voice_lock.py STORY [--lang te,hi]         free: is every line spoken by the locked voice, and at its usual pitch?
  voice_lock.py STORY --fix                  free: lines that drifted are moved back to the locked pitch, same length, same words

Gemini voices have no "stability" setting: the same voice can speak a friendly line three semitones higher than a serious one, and
then sounds like somebody else. So the lock is the voice name, the speed and the usual pitch ("pitch_hz", middle of a normal line).
The untouched recording stays in build/voice_unlocked. A line that is recorded again has to be checked again."""
from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import tempfile
import wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

from common import ENGINE_DIR, ROOT, load_story, parse_list, story_dir, story_langs, write_json
from common import LANGS

SR = 24000


def locked(story: dict) -> dict:
    f = ROOT / "voices.json"
    return json.loads(f.read_text(encoding="utf-8")).get(story.get("series") or "", {}) if f.exists() else {}


def read(mp3: Path) -> np.ndarray:
    from gen_voice import ffmpeg_cmd
    with tempfile.TemporaryDirectory() as t:
        subprocess.run([*ffmpeg_cmd(), "-y", "-v", "error", "-i", str(mp3), "-ac", "1", "-ar", str(SR), f"{t}/a.wav"], cwd=ENGINE_DIR, check=True)
        with wave.open(f"{t}/a.wav") as w:
            return np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768


def pitch(x: np.ndarray, hop: int = SR // 200) -> np.ndarray:
    """Pitch in Hz every 5 ms, 0 where nothing is sung by the voice (s, t, breath, silence)."""
    n, lo, hi = int(.04 * SR), SR // 330, SR // 65
    out = np.zeros(max(1, (len(x) - n) // hop))
    win = np.hanning(n)
    norm = np.fft.irfft(np.abs(np.fft.rfft(win, 2 * n)) ** 2)[:n]
    for k in range(len(out)):
        f = x[k * hop:k * hop + n]
        if f.std() < .012:
            continue
        a = np.fft.irfft(np.abs(np.fft.rfft((f - f.mean()) * win, 2 * n)) ** 2)[:n]
        a = a / (a[0] + 1e-12) * norm[0] / (norm + 1e-9)
        top = a[lo:hi].max()
        if top < .55:
            continue
        good = [j for j in range(lo + 1, hi - 1) if a[j] > .88 * top and a[j] >= a[j - 1] and a[j] >= a[j + 1]]
        if good:
            out[k] = SR / good[0]  # the shortest period that fits: never an octave too low
    calm = np.array([np.median(out[max(0, k - 3):k + 4]) for k in range(len(out))])
    return np.where((out > 0) & (np.abs(out - calm) < .25 * calm), out, calm)


def middle(x: np.ndarray) -> float:
    p = pitch(x)
    return float(np.median(p[p > 0])) if (p > 0).sum() > 280 else 0.0  # under 1.4 seconds of voice (a title) tells nothing


def shift(x: np.ndarray, factor: float) -> np.ndarray:
    """Lower or higher voice with the same length and the same mouth sound (PSOLA: single waves are moved closer or further apart)."""
    hop, f0 = SR // 200, pitch(x)
    off = int(.02 * SR)
    at = lambda i: f0[min(max(0, (i - off) // hop), len(f0) - 1)]  # noqa: E731
    sign = 1 if x.max() > -x.min() else -1
    marks, i, was = [], 0, False
    while i < len(x):
        f = at(i)
        if f > 0:
            T = int(SR / f)
            a, b = (i - T // 5, i + T // 5 + 1) if was else (i, i + T)
            part = x[max(0, a):max(0, b)] * sign
            i = max(0, a) + int(part.argmax()) if len(part) else i
            if marks and i <= marks[-1][0]:
                i = marks[-1][0] + T
            marks.append((i, T, True))
        else:
            T = int(.006 * SR)
            marks.append((i, T, False))
        was = f > 0
        i += T
    pos = np.array([m[0] for m in marks])
    out, weight = np.zeros(len(x) + SR), np.zeros(len(x) + SR)
    t = float(pos[0])
    while t < len(x):
        k = int(np.searchsorted(pos, t))
        if k == len(pos) or (k and t - pos[k - 1] < pos[k] - t):
            k -= 1
        p, T, sung = marks[k]
        a, b = max(0, p - T), min(len(x), p + T)
        w = np.hanning(2 * T + 2)[1 + a - (p - T):][:b - a]
        s = int(t) - (p - a)
        c = max(0, -s)
        out[s + c:s + b - a] += (x[a:b] * w)[c:]
        weight[s + c:s + b - a] += w[c:]
        t += T / factor if sung else T
    return (out / np.maximum(weight, .35))[:len(x)]


def write(x: np.ndarray, mp3: Path) -> None:
    from gen_voice import ffmpeg_cmd
    with tempfile.TemporaryDirectory() as t:
        with wave.open(f"{t}/a.wav", "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(SR)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        subprocess.run([*ffmpeg_cmd(), "-y", "-v", "error", "-i", f"{t}/a.wav", "-b:a", "128k", str(mp3)], cwd=ENGINE_DIR, check=True)


def measure(mp3: Path) -> float:
    return middle(read(mp3))


def check(d: Path, s: dict, langs: list[str], fix: bool = False) -> list[str]:
    """Problems as text; prints one line per recording."""
    lock, bad = locked(s), []
    if not lock:
        return []
    cast = {c["id"]: c for c in s.get("characters", [])}
    files = [f for lang in langs for sc in s["scenes"] if (f := d / "audio" / lang / f"{sc['id']}.mp3").exists()]
    with ProcessPoolExecutor(5) as ex:
        heard = dict(zip(files, ex.map(measure, files)))
    for lang in langs:
        for sc in s["scenes"]:
            f = d / "audio" / lang / f"{sc['id']}.mp3"
            if not ((sc.get("narration") or {}).get(lang) or "").strip() or not f.exists():
                continue
            who = (sc.get("speaker") or "narrator").upper()
            want, meta = lock.get(who), json.loads(f.with_suffix(".json").read_text(encoding="utf-8"))
            if not want:
                bad.append(f"{lang}/{sc['id']}: {who} has no locked voice - add it to voices.json")
                continue
            for name, voice in (("the recording", meta.get("voice")),
                                ("the story", (cast.get(who.lower()) or {}).get("voice") if sc.get("speaker") else (s.get("voices") or {}).get(lang))):
                if voice != want["voice_id"]:
                    bad.append(f"{lang}/{sc['id']}: {name} has {voice} for {who}, locked is {want['voice_id']}")
            hz = heard[f]
            drift = 12 * math.log2(hz / want["pitch_hz"]) if hz else 0.0
            limit, note = want.get("max_drift_semitones", 2.0), ""
            if fix and abs(drift) > limit * .75:
                keep = d / "build" / "voice_unlocked" / lang / f.name
                keep.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(f, keep)
                x = read(f)
                y = shift(x, want["pitch_hz"] / hz)
                y *= np.sqrt((x ** 2).mean() / ((y ** 2).mean() + 1e-12))
                write(y * min(1, .97 / np.abs(y).max()), f)
                meta["pitchLock"] = round(-drift, 2)
                write_json(f.with_suffix(".json"), meta)
                now = middle(read(f)) or want["pitch_hz"]
                note, drift, hz = f"  moved by {-drift:+.1f} semitones", 12 * math.log2(now / want["pitch_hz"]), now
            if abs(drift) > limit:
                bad.append(f"{lang}/{sc['id']}: {who} speaks {drift:+.1f} semitones away from the usual pitch - voice_lock.py --fix")
            print(f"  {lang}/{sc['id']} {who:9s} {meta.get('voice', '?'):15s} "
                  + (f"{hz:4.0f} Hz ({drift:+.1f}){note}" if hz else "too short to measure"))
    return bad


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang", default=None)
    ap.add_argument("--fix", action="store_true")
    a = ap.parse_args()
    d = story_dir(a.story)
    s = load_story(d)
    bad = check(d, s, parse_list(a.lang, LANGS, story_langs(s)), a.fix)
    print("\n".join(["PROBLEMS:", *bad]) if bad else "voices OK")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
