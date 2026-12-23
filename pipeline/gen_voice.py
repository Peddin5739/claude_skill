"""Generate narration with Edge TTS (free) + word timings for karaoke captions.

python pipeline/gen_voice.py stories/<slug> [--lang en,hi,te,ta] [--only s01] [--force]
"""
from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
from pathlib import Path

import edge_tts
from mutagen.mp3 import MP3

from common import DEFAULT_VOICES, LANGS, load_story, parse_list, story_dir, story_langs, write_json

TICKS = 10_000_000  # edge-tts offsets are in 100 ns units


def spread_words(text: str, duration: float) -> list[dict]:
    """Fallback timings when the voice returns no word boundaries."""
    words = text.split()
    total = sum(len(w) for w in words) or 1
    t, out = 0.05, []
    usable = max(duration - 0.1, 0.1)
    for w in words:
        dt = usable * len(w) / total
        out.append({"text": w, "start": round(t, 3), "end": round(t + dt, 3)})
        t += dt
    return out


async def synth(text: str, voice: str, rate: str, pitch: str, mp3: Path) -> list[dict]:
    try:
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    except TypeError:  # edge-tts < 7
        comm = edge_tts.Communicate(text, voice, rate=rate, pitch=pitch)
    words = []
    mp3.parent.mkdir(parents=True, exist_ok=True)
    with open(mp3, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / TICKS
                words.append({"text": chunk["text"], "start": round(start, 3),
                              "end": round(start + chunk["duration"] / TICKS, 3)})
    return words


async def job(sem, text, voice, rate, pitch, base: Path, force: bool, label: str) -> None:
    key = hashlib.sha1(f"{text}|{voice}|{rate}|{pitch}".encode()).hexdigest()[:12]
    meta_path, mp3 = base.with_suffix(".json"), base.with_suffix(".mp3")
    if not force and meta_path.exists() and mp3.exists():
        if json.loads(meta_path.read_text(encoding="utf-8")).get("key") == key:
            return
    async with sem:
        for attempt in range(3):
            try:
                words = await synth(text, voice, rate, pitch, mp3)
                break
            except Exception as e:  # network hiccups are common
                if attempt == 2:
                    raise SystemExit(f"TTS failed for {label}: {e}")
                await asyncio.sleep(2 * (attempt + 1))
    duration = MP3(mp3).info.length
    if not words:
        words = spread_words(text, duration)
    # Edge TTS pads ~0.5-1s of silence at the end; time scenes on the last spoken word instead
    speech_end = min(duration, words[-1]["end"] + 0.25)
    write_json(meta_path, {"key": key, "voice": voice, "text": text, "duration": round(duration, 3),
                           "speechEnd": round(speech_end, 3), "words": words})
    print(f"  {label}: {duration:.1f}s ({len(words)} words)")


async def run(a) -> None:
    d = story_dir(a.story)
    s = load_story(d)
    langs = parse_list(a.lang, LANGS, story_langs(s))
    only = set(a.only.split(",")) if a.only else None
    rate, pitch = s.get("voiceRate", "+0%"), s.get("voicePitch", "+0Hz")
    sem = asyncio.Semaphore(4)
    tasks = []
    for lang in langs:
        voice = s.get("voices", {}).get(lang) or DEFAULT_VOICES[lang]
        out = d / "audio" / lang
        for sc in s["scenes"]:
            if only and sc["id"] not in only:
                continue
            text = sc["narration"][lang].strip()
            tasks.append(job(sem, text, voice, rate, pitch, out / sc["id"], a.force, f"{lang}/{sc['id']}"))
        if not only:
            tasks.append(job(sem, s["moral"][lang].strip(), voice, rate, pitch, out / "moral", a.force,
                             f"{lang}/moral"))
    await asyncio.gather(*tasks)
    print("Done")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang", default=None, help="comma-separated (default: story languages)")
    ap.add_argument("--only", default=None, help="comma-separated scene ids")
    ap.add_argument("--force", action="store_true")
    asyncio.run(run(ap.parse_args()))


if __name__ == "__main__":
    main()
