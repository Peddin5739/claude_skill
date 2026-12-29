#!/usr/bin/env python3
"""Measure sound and picture so voices land on the right moment (free, no API calls).

  sync.py speech FILE...                          when somebody speaks in an mp3/wav/mp4 (seconds)
  sync.py mouths STORY s03:.4,.2,.75,.45 ...      close-ups of a clip every 0.2 s (crop = x0,y0,x1,y1 as fractions)
  sync.py frames STORY s05 --at 5,5.4,5.8,6.2     frames of a clip at given times (find a snap, a splash, eyes opening)
  sync.py times STORY [--lang te]                 start time of every scene in the final video (after gen_voice)

Then set `speech {at, end, pause}` and `seconds` in story.json and re-run gen_voice.py (no --force:
the recorded take is reused, only its position changes).
"""
import argparse
import array
import json
import subprocess
import sys
import tempfile
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from common import ENGINE_DIR, load_story, story_dir, story_formats
from gen_voice import ffmpeg_cmd


def ff(*args) -> None:
    subprocess.run([*ffmpeg_cmd(), "-v", "error", "-y", *map(str, args)], cwd=ENGINE_DIR, check=True)


def speech_spans(path: Path, gap: float = 0.1, floor: float = 0.06) -> list[tuple[float, float]]:
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        ff("-i", path.resolve(), "-vn", "-ac", 1, "-ar", 16000, wav)
        with wave.open(str(wav)) as w:
            pcm = array.array("h", w.readframes(w.getnframes()))
    env = [max(map(abs, pcm[i:i + 320])) for i in range(0, len(pcm) - 320, 320)]  # 20 ms steps
    if not env or not max(env):
        return []
    spans: list[list[int]] = []
    for i, x in enumerate(env):
        if x > max(env) * floor:
            if spans and i - spans[-1][1] <= gap * 50:
                spans[-1][1] = i
            else:
                spans.append([i, i])
    return [(round(a / 50, 2), round((b + 1) / 50, 2)) for a, b in spans]


def grab(video: Path, times: list[float], width: int = 300) -> list[Image.Image]:
    """One frame per time, in order."""
    with tempfile.TemporaryDirectory() as tmp:
        def one(i_t):
            i, t = i_t
            out = Path(tmp) / f"{i:03}.png"
            ff("-ss", t, "-i", video.resolve(), "-frames:v", 1, "-vf", f"scale={width}:-1", out)
            return Image.open(out).convert("RGB").copy() if out.exists() else None
        with ThreadPoolExecutor(4) as ex:
            return [m for m in ex.map(one, enumerate(times)) if m]


def strip(images: list[Image.Image], labels: list[str], size: tuple[int, int], cols: int) -> Image.Image:
    rows = -(-len(images) // cols)
    sheet = Image.new("RGB", (cols * size[0], rows * size[1]))
    for i, (m, label) in enumerate(zip(images, labels)):
        x, y = i % cols * size[0], i // cols * size[1]
        sheet.paste(m.resize(size), (x, y))
        ImageDraw.Draw(sheet).text((x + 4, y + 4), label, fill="yellow", stroke_width=2, stroke_fill="black")
    return sheet


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("speech")
    p.add_argument("files", nargs="+")
    for name in ("mouths", "frames"):
        p = sub.add_parser(name)
        p.add_argument("story")
        p.add_argument("shots", nargs="+")
        p.add_argument("--format", default=None, help="default: portrait when the story has it, otherwise its own format")
        p.add_argument("--out")
        if name == "frames":
            p.add_argument("--at", required=True, help="comma-separated seconds")
    p = sub.add_parser("times")
    p.add_argument("story")
    p.add_argument("--lang", default="te")
    p.add_argument("--format", default=None, help="default: portrait when the story has it, otherwise its own format")
    a = ap.parse_args()

    if a.cmd == "speech":
        for f in a.files:
            print(Path(f).name, speech_spans(Path(f)))
        return
    d = story_dir(a.story)
    s = load_story(d)
    a.format = a.format or ("portrait" if "portrait" in story_formats(s) else story_formats(s)[0])
    if a.cmd == "times":
        from render import timeline
        spans = timeline(d, s, a.lang, a.format)
        for start, end, sc in spans:
            print(f"{sc['id']}  starts {start:6.2f}  length {end - start:5.2f}  clip {sc['shots'][0]['clipDuration']:.2f}")
        print(f"total {spans[-1][1]:.2f}")
        return
    rows = []
    for shot in a.shots:
        sid, _, crop = shot.partition(":")
        clip = d / "clips" / a.format / f"{sid}.mp4"
        if not clip.exists():
            sys.exit(f"missing {clip}")
        if a.cmd == "frames":
            times = [float(x) for x in a.at.split(",")]
            ims = grab(clip, times)
        else:
            times = [round(i * 0.2, 1) for i in range(20)]
            x0, y0, x1, y1 = [float(x) for x in (crop or "0,0,1,1").split(",")]
            ims = [m.crop((int(x0 * m.width), int(y0 * m.height), int(x1 * m.width), int(y1 * m.height)))
                   for m in grab(clip, times, 720)]
        w, h = (100, 120) if a.cmd == "mouths" else (190, round(190 * ims[0].height / ims[0].width))
        rows.append(strip(ims, [f"{sid} {t}" for t in times], (w, h), len(ims)))
    sheet = Image.new("RGB", (max(r.width for r in rows), sum(r.height for r in rows)))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    out = Path(a.out) if a.out else d / "build" / f"{a.cmd}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(out)


if __name__ == "__main__":
    main()
