"""The last gate before a video is sent: tests the finished files against the series' fixed rules (vasistha-multiverse, section 6).

  qa.py STORY [--lang te,hi] [--format landscape] [--no-ask]     exit code 1 = do not send this video

letters  known wrong spellings; a reader who does not know the script text reads the golden words back
marks    every character has a forehead mark in series.json/story.json, early in the description; every picture is looked at
voices   the locked voice and its usual pitch in every line (voices.json)
sound    no quick "ta ta ta" sounds in the background (plucked runs, chimes, drum rolls, beeps): the owner hates them
ending   2 seconds after the last word, then a fade to black and to silence
--no-ask: only the free tests, without reading back, listening and looking at pictures (together well under a cent)."""
from __future__ import annotations

import argparse
import difflib
import io
import json
import subprocess
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from google import genai
from google.genai import types
from PIL import Image

import render
import titles
import voice_lock
from check import MODEL, listen, plain
from common import ENGINE_DIR, FORMATS, LANGS, load_story, parse_list, scene_shots, story_dir, story_formats, story_langs


def letters(d: Path, s: dict, lang: str, fmt: str, ask: bool) -> list[str]:
    bad = []
    titles.choose(s)
    for sc in s["scenes"]:
        said, shown = (sc.get("narration") or {}).get(lang) or "", (sc.get("text") or {}).get(lang) or ""
        bad += [f"{lang}/{sc['id']}: wrong letters {w}" for w in titles.misspelled(said) + titles.misspelled(shown)]
        if not shown or s.get("titleStyle") != "gold":
            continue
        f = d / (titles.draw(d, sc, lang, fmt) or "")
        if ask and f.is_file():
            im = Image.open(f)
            sheet = Image.new("RGB", im.size, (30, 28, 66))
            sheet.paste(im, (0, 0), im)
            buf = io.BytesIO()
            sheet.resize((im.width // 2, im.height // 2), Image.LANCZOS).save(buf, "PNG")  # as small as on a phone
            seen = listen(buf.getvalue(), "image/png", "Write down exactly the words in this picture, letter by letter, in their own script. Only the words.")
            same = difflib.SequenceMatcher(None, plain(shown), plain(seen)).ratio()
            print(f"  {lang}/{sc['id']} words read back: {same:.2f}")
            if same < .97:
                bad.append(f"{lang}/{sc['id']}: the words were read as {seen!r}, meant is {shown!r}")
    return bad


def marks(d: Path, s: dict, fmt: str, ask: bool) -> list[str]:
    bad, cast, jobs = [], {c["id"]: c for c in s.get("characters", [])}, []
    for c in cast.values():
        if not c.get("mark"):
            bad.append(f"{c['id']}: no \"mark\" (forehead mark) in the character")
        elif not any(w in " ".join(c["description"].lower().split()[:25]) for w in ("tilak", "vibhuti", "bottu", "kumkum")):
            bad.append(f"{c['id']}: the forehead mark must stand in the first 25 words of the description")
    for sc in s["scenes"]:
        for sh in scene_shots(sc):
            who = [cast[c] for c in sh["characters"] if c in cast and cast[c].get("mark")]
            f = d / "images" / fmt / f"{sh['id']}.png"
            if ask and who and not sh["of"] and f.exists():
                jobs.append((sh["id"], f, who))

    def look(job):
        i, f, who = job
        im = Image.open(f).convert("RGB")
        w, h = im.size
        parts = [im.resize((1280, round(1280 * h / w)), Image.LANCZOS)]  # the whole picture, then enlarged parts: small marks get lost otherwise
        cols, rows = (4, 2) if w > h else (2, 4)
        parts += [im.crop((round(x * w * .92 / cols), round(y * h * .85 / rows), round((x * .92 + 1.3) * w / cols), round((y * .85 + 1.15) * h / rows)))
                  .resize((1000, round(1000 * 1.15 * h * cols / (1.3 * w * rows))), Image.LANCZOS) for y in range(rows) for x in range(cols)]
        blobs = []
        for q in parts:
            buf = io.BytesIO()
            q.save(buf, "JPEG", quality=92)
            blobs.append(types.Part.from_bytes(data=buf.getvalue(), mime_type="image/jpeg"))
        want = "; ".join(f"{c['id']} must have {c['mark']}" for c in who)
        ask_ = (f"A quality check of one drawing: first the whole picture, then enlarged parts of it. {want}. For each of them (also when seen twice) "
                "answer on one line: name, then one word: OK (the mark is there; its smallest dot may be hard to see), HIDDEN (seen from behind, a silhouette, "
                "or that part of the face is outside the picture) or MISSING (the forehead is visible and bare, or the mark or the skin colour is a "
                "different one), then a few words why. Look at the enlarged parts, wrinkles are not a mark.")
        client = genai.Client()
        return i, (client.models.generate_content(model=MODEL, contents=[*blobs, ask_]).text or "").strip()
    with ThreadPoolExecutor(6) as ex:
        for i, said in ex.map(look, jobs):
            print(f"  picture {i}: " + " | ".join(said.split("\n")))
            if "MISSING" in said:
                bad.append(f"picture {i}: {said}")
    return bad


def span(d: Path, s: dict, lang: str, first: str, last: str) -> tuple[float, float]:
    """Seconds in the finished video from the start of one scene to the end of another."""
    p = json.loads((d / "build" / f"{d.name}_{lang}_landscape.props.json").read_text(encoding="utf-8"))
    t, at, end = 0.0, {}, {}
    for sc in p["scenes"]:
        at[sc["id"]] = t
        t += (sc["durationInFrames"] - sc["transitionFrames"]) / p["fps"]
        end[sc["id"]] = t
    return at[first], end[last]


def sound(d: Path, s: dict, lang: str, ask: bool) -> list[str]:
    """Listens to the background alone, louder than in the video: sfx_<lang>.wav, or the story's "music".
    One BAD can be a false alarm: then it listens twice more, two of three count."""
    from gen_voice import ffmpeg_cmd
    f = next((x for x in (d / f"sfx_{lang}.wav", d / str(s.get("music") or "-").replace("{lang}", lang)) if x.is_file()), None)
    if not ask or not f:
        return []
    quiet, war = "", s.get("warDrums")  # a battle the owner's script asks for: ["first scene", "last scene"] is not judged, the rest is
    if war:
        a, z = span(d, s, lang, *war)
        quiet = f",volume=0:enable='between(t,{a:.2f},{z:.2f})'"
        print(f"  {lang} background: war drums wanted at {a:.0f}-{z:.0f} s, not judged there")
    with tempfile.TemporaryDirectory() as t:
        m = Path(t) / "a.mp3"
        subprocess.run([*ffmpeg_cmd(), "-y", "-v", "error", "-i", str(f), "-af", "volume=10dB" + quiet, "-ac", "2", "-b:a", "128k", str(m)], cwd=ENGINE_DIR, check=True)
        ask_once = lambda: listen(m.read_bytes(), "audio/mpeg",  # noqa: E731
                      "This is only the background track of a calm sacred video; silent parts are wanted. The client rejects quick repeated short sounds, like 'ta ta ta': "
                      "plucked runs, chime or bell runs, drum rolls and drum loops, ticking, crackling, chirps, stutter, synthetic beeps. Allowed: long flute, string "
                      "and drone notes, a flute's own ornaments, one single deep soft boom, gong, conch or glass break at a time, a soft low choir humming, a slow heartbeat "
                      "drum of at most one soft deep stroke a second for a few seconds. First word of your answer: CLEAN or BAD. "
                      "After BAD: what, at which second. One line.").strip()
        said = [ask_once()]
        clean = lambda x: x.upper().lstrip("*# ").startswith("CLEAN")  # noqa: E731
        if not clean(said[0]):
            said += [ask_once(), ask_once()]
    print(f"  {lang} background: {' | '.join(said)}")
    return [] if sum(map(clean, said)) * 2 > len(said) else [f"{lang} background: {' | '.join(said)}"]


def ending(d: Path, s: dict, lang: str, fmt: str) -> list[str]:
    from gen_voice import ffmpeg_cmd
    f = d / "out" / f"{s['slug']}_{lang}_{fmt}.mp4"
    if not f.exists():
        return [f"{f.name} is missing - run render.py"]
    total = render.clip_duration(f)
    start, _, last = render.timeline(d, s, lang, fmt)[-1]
    spoken = start + last["audioStartFrame"] / int(s.get("fps", 30)) + render.synced_duration(d, [lang], last["id"])
    with tempfile.TemporaryDirectory() as t:
        run = lambda *a: subprocess.run([*ffmpeg_cmd(), "-y", "-v", "error", *map(str, a)], cwd=ENGINE_DIR, check=True)  # noqa: E731
        run("-ss", total - 3, "-i", f, "-vn", "-ac", 1, "-ar", 16000, f"{t}/a.wav")
        run("-ss", total - 1.5, "-i", f, "-r", 10, "-s", "320x180", f"{t}/%02d.png")
        with wave.open(f"{t}/a.wav") as w:
            x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(float) / 32768
        light = [float(np.asarray(Image.open(p).convert("L")).mean()) for p in sorted(Path(t).glob("*.png"))]
    quiet = float(np.abs(x[-1600:]).max())
    print(f"  {lang}: {total:.2f} s, {total - spoken:.2f} s after the last word, sound at the end {quiet:.3f}, picture {light[0]:.0f} -> {light[-1]:.0f}")
    return [f"{lang}: {m}" for ok, m in ((total - spoken >= 1.9, f"only {total - spoken:.2f} s after the last word, needs 2 (\"endPad\": 2)"),
                                         (quiet < .02, "the sound does not fade out (\"endFade\": 1)"),
                                         (light[-1] < 8 < light[0], "the picture does not fade to black (\"endFade\": 1)")) if not ok]


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--lang", default=None)
    ap.add_argument("--format", default=None)
    ap.add_argument("--no-ask", action="store_true")
    a = ap.parse_args()
    d = story_dir(a.story)
    s = load_story(d)
    langs, fmts = parse_list(a.lang, LANGS, story_langs(s)), parse_list(a.format, list(FORMATS), story_formats(s))
    bad = voice_lock.check(d, s, langs)
    with ThreadPoolExecutor(6) as ex:
        jobs = [ex.submit(marks, d, s, fmt, not a.no_ask) for fmt in fmts]
        jobs += [ex.submit(letters, d, s, lang, fmt, not a.no_ask) for fmt in fmts for lang in langs]
        jobs += [ex.submit(sound, d, s, lang, not a.no_ask) for lang in langs]
        jobs += [ex.submit(ending, d, s, lang, fmt) for fmt in fmts for lang in langs]
        for j in jobs:
            bad += j.result()
    print("\n".join(["DO NOT SEND YET:", *(f"  - {b}" for b in bad)]) if bad else "QA OK")
    raise SystemExit(1 if bad else 0)


if __name__ == "__main__":
    main()
