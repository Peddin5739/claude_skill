#!/usr/bin/env python3
"""Check voices and finished videos by ear (Gemini transcription, well under a cent) and by eye (frame sheets).

  check.py voice STORY [--lang te] [--only s03,s05]   transcribe every recorded line and compare with story.json
  check.py video STORY [--lang te] [--at 2,6,10,...]  frame sheet + transcript + "is any line hard to hear?"
  check.py frames STORY [--lang te]                   free: the finished video every 0.5 s, next to the script lines
  check.py board STORY [--chapter c1]                 free: every picture as the video will cut it, next to the script lines;
                                                      look at it before paying for clips
  check.py lips STORY s03:.4,.1,.8,.6 ... [--lang te] free: mouths every 0.16 s; green bar = the voice is speaking

--format: portrait when the story has it, otherwise the story's own format.
"""
import argparse
import difflib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

from PIL import Image, ImageDraw

from common import FORMATS, LANGS, die, load_story, pick_ids, scene_shots, shot_animated, story_dir, story_formats
from sync import ff, grab, speech_spans, strip

NAMES = {"en": "English", "hi": "Hindi (Devanagari)", "te": "Telugu", "ta": "Tamil"}
MODEL = "gemini-3.8-flash"


def listen(data: bytes, mime: str, prompt: str) -> str:
    from google import genai
    from google.genai import types
    for attempt in range(3):
        client = genai.Client()
        try:
            text = client.models.generate_content(
                model=MODEL, contents=[types.Part.from_bytes(data=data, mime_type=mime), prompt]).text
            if text:
                return text.strip()
        except Exception as e:  # network hiccups are common
            if attempt == 2:
                return f"ERROR {str(e)[:200]}"
        time.sleep(3)
    return "ERROR empty answer"


def plain(t: str) -> str:
    return re.sub(r"[^\w\u0900-\u0d7f]", "", re.sub(r"\[.*?\]", "", t)).lower()


def voice(d: Path, lang: str, only: list[str]) -> None:
    ids = [s["id"] for s in load_story(d)["scenes"]
           if (not only or s["id"] in only) and ((s.get("narration") or {}).get(lang) or "").strip()]

    def one(i):
        base = d / "audio" / lang / i
        if not base.with_suffix(".json").exists():
            return i, None, "", "not recorded"
        said = json.loads(base.with_suffix(".json").read_text(encoding="utf-8"))["text"]
        heard = listen(base.with_suffix(".mp3").read_bytes(), "audio/mpeg",
                       f"Transcribe exactly what is spoken in {NAMES[lang]} script, including anything repeated "
                       "or any stage directions read aloud. Output only the transcript.").replace("\n", " ")
        return i, difflib.SequenceMatcher(None, plain(said), plain(heard)).ratio(), said, heard

    with ThreadPoolExecutor(8) as ex:
        for i, score, said, heard in ex.map(one, ids):
            ok = score is not None and score > 0.9
            print(f"{lang}/{i} {'-' if score is None else f'{score:.2f}'}" + ("" if ok else f"\n  script {said}\n  heard  {heard}"))


def video(d: Path, lang: str, fmt: str, at: list[float], chapter: str | None) -> None:
    f, _ = video_file(d, lang, fmt, chapter)
    if not f.exists():
        die(f"missing {f} - run render.py")
    from mutagen.mp4 import MP4
    total = MP4(f).info.length
    at = at or [round(total * (i + 0.5) / 21, 1) for i in range(21)]
    ims = grab(f, at, 230)
    out = d / "build" / f"check_{lang}_{fmt}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    strip(ims, [str(t) for t in at], (230, round(230 * ims[0].height / ims[0].width)), 7).save(out)
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "a.wav"
        ff("-i", f.resolve(), "-vn", "-ac", 1, "-ar", 16000, wav)
        text = listen(wav.read_bytes(), "audio/wav",
                      "Transcribe every spoken line in its original script with start time (mm:ss). Then one line each: "
                      "any line hard to hear over the music or effects; any clicks, distortion or odd sounds.")
    print(f"{f.name}: {total:.1f}s\nframes: {out}\n{text}")


def video_file(d: Path, lang: str, fmt: str, chapter: str | None) -> tuple[Path, set[str] | None]:
    """The finished video, or with --chapter c1 the sample of that chapter when it is the newer file."""
    f = d / "out" / f"{d.name}_{lang}_{fmt}.mp4"
    if chapter:
        part = f.with_name(f"{f.stem}_{chapter.replace(',', '-')}.mp4")
        if part.exists() and (not f.exists() or part.stat().st_mtime > f.stat().st_mtime):
            return part, set(chapter.split(","))
    return f, None


def finished(d: Path, lang: str, fmt: str, chapter: str | None = None) -> tuple[Path, list[tuple[float, float, dict]]]:
    """The rendered file and (start, end, scene) of every scene in it."""
    from render import timeline
    f, part = video_file(d, lang, fmt, chapter)
    if not f.exists():
        die(f"missing {f} - run render.py")
    if f.stat().st_mtime < (d / "story.json").stat().st_mtime:
        print("note: story.json is newer than this video - render again, or the scene names below may be off")
    return f, timeline(d, load_story(d), lang, fmt, part)


def frames(d: Path, lang: str, fmt: str, only: set[str] | None, chapter: str | None) -> None:
    f, spans = finished(d, lang, fmt, chapter)
    w, cols, per = (320, 6, 42) if fmt == "landscape" else (190, 10, 40)
    with tempfile.TemporaryDirectory() as tmp:
        ff("-i", f.resolve(), "-r", 2, "-vf", f"scale={w}:-2", f"{tmp}/%04d.png")
        cells, labels = [], []
        for i, png in enumerate(sorted(Path(tmp).glob("*.png"))):
            x = max(0.0, i * 0.5 - 0.75)  # ffmpeg repeats the first frame, then keeps the middle of each half second
            start, _, s = ([q for q in spans if q[0] <= x < q[1]] or [spans[-1]])[-1]
            if only and s["id"] not in only:
                continue
            m = Image.open(png).convert("RGB")
            cell = Image.new("RGB", (m.width, m.height + 18))  # label above the picture, so it hides no title
            cell.paste(m, (0, 18))
            cells.append(cell)
            labels.append(f"{s['id']} +{x - start:.1f} ({int(x // 60)}:{int(x % 60):02})")
    (d / "build").mkdir(exist_ok=True)
    for old in (d / "build").glob(f"frames_{lang}_{fmt}_*.jpg"):
        old.unlink()
    for k in range(0, len(cells), per):
        out = d / "build" / f"frames_{lang}_{fmt}_{k // per + 1}.jpg"
        strip(cells[k:k + per], labels[k:k + per], cells[0].size, cols).save(out, quality=85)
        print(out)
    print("\nEvery picture must show what its line says:")
    story = {s["id"]: s for s in load_story(d)["scenes"]}
    for start, end, s in spans:
        if only and s["id"] not in only:
            continue
        line = ((story.get(s["id"], {}).get("narration") or {}).get(lang) or "").strip()
        print(f"{s['id']:5} {int(start // 60)}:{start % 60:04.1f}-{int(end // 60)}:{end % 60:04.1f}  {line or '(no words)'}")


def board(d: Path, lang: str, fmt: str, only: set[str] | None) -> None:
    from render import view_of
    s = load_story(d)
    w, h = (320, 180) if fmt == "landscape" else (190, 338)
    cols, per = (6, 36) if fmt == "landscape" else (10, 40)
    cells, labels, lines = [], [], []
    for sc in s["scenes"]:
        if only and sc["id"] not in only:
            continue
        for sh in scene_shots(sc):
            pic = d / "images" / fmt / f"{sh['image']}.png"
            cell = Image.new("RGB", (w, h + 18))
            if pic.exists():
                m = Image.open(pic)
                m.draft("RGB", (w * 4, h * 4))
                m = m.convert("RGB")
                v = view_of(sh) or {"x": 50, "y": 50, "zoom": 1}
                cw, ch = m.width / v["zoom"], m.height / v["zoom"]
                x = min(max(m.width * v["x"] / 100 - cw / 2, 0), m.width - cw)
                y = min(max(m.height * v["y"] / 100 - ch / 2, 0), m.height - ch)
                cell.paste(m.resize((w, h), box=(x, y, x + cw, y + ch)), (0, 18))
            cells.append(cell)
            labels.append(sh["id"] + (" CLIP" if shot_animated(s, sc, sh) else f" = {sh['of']}" if sh["of"] else "") + ("" if pic.exists() else " NOT DRAWN"))
        lines.append(f"{sc['id']:5} {((sc.get('narration') or {}).get(lang) or '').strip() or '(no words)'}")
    (d / "build").mkdir(exist_ok=True)
    for old in (d / "build").glob(f"board_{fmt}_*.jpg"):
        old.unlink()
    for k in range(0, len(cells), per):
        out = d / "build" / f"board_{fmt}_{k // per + 1}.jpg"
        strip(cells[k:k + per], labels[k:k + per], cells[0].size, cols).save(out, quality=85)
        print(out)
    print("\nEvery picture must show what its line says:")
    print("\n".join(lines))


def lips(d: Path, lang: str, fmt: str, shots: list[str], chapter: str | None) -> None:
    if not shots:
        die("name the talking scenes, e.g. s03 or s03:.4,.1,.8,.6 (crop = x0,y0,x1,y1 as fractions)")
    f, spans = finished(d, lang, fmt, chapter)
    fps = int(load_story(d).get("fps", 30))
    size, cols, rows = (136, 136), 14, []
    for shot in shots:
        sid, _, crop = shot.partition(":")
        found = [q for q in spans if q[2]["id"] == sid]
        if not found:
            die(f"no scene {sid} in {f.name}")
        start, end, s = found[0]
        x0, y0, x1, y1 = [float(x) for x in (crop or "0,0,1,1").split(",")]
        shift = s["audioStartFrame"] / fps
        spoken = [(a + shift, b + shift) for a, b in speech_spans(d / s["audio"])] if s.get("audio") else []
        at = [round(0.06 + i * 0.16, 2) for i in range(int((end - start - 0.1) / 0.16) + 1)]
        ims = grab(f, [round(start + k, 3) for k in at], 960)
        row = Image.new("RGB", (cols * size[0], -(-len(ims) // cols) * (size[1] + 8)))
        for i, (m, k) in enumerate(zip(ims, at)):
            x, y = i % cols * size[0], i // cols * (size[1] + 8)
            row.paste(m.crop((int(x0 * m.width), int(y0 * m.height), int(x1 * m.width), int(y1 * m.height))).resize(size), (x, y))
            g = ImageDraw.Draw(row)
            g.rectangle((x, y + size[1], x + size[0] - 1, y + size[1] + 6),
                        fill="lime" if any(a <= k <= b for a, b in spoken) else "#600")
            g.text((x + 3, y + 3), f"{sid} {k:.2f}", fill="yellow", stroke_width=2, stroke_fill="black")
        rows.append(row)
    sheet = Image.new("RGB", (cols * size[0], sum(r.height for r in rows)))
    y = 0
    for r in rows:
        sheet.paste(r, (0, y))
        y += r.height
    out = d / "build" / f"lips_{lang}_{fmt}.jpg"
    out.parent.mkdir(exist_ok=True)
    sheet.save(out, quality=88)
    print(f"{out}\ngreen bar = the recorded voice is speaking: the mouth must move there and rest elsewhere")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["voice", "video", "frames", "board", "lips"])
    ap.add_argument("story")
    ap.add_argument("shots", nargs="*", help="lips: scene ids, optionally with a crop")
    ap.add_argument("--lang", default="te", choices=LANGS)
    ap.add_argument("--format", choices=list(FORMATS))
    ap.add_argument("--only", default="")
    ap.add_argument("--chapter", default=None, help="only these chapters")
    ap.add_argument("--at", default="", help="comma-separated seconds")
    a = ap.parse_args()
    d = story_dir(a.story)
    have = story_formats(load_story(d))
    fmt = a.format or ("portrait" if "portrait" in have else have[0])
    only = pick_ids(load_story(d), a.only or None, a.chapter)
    if a.what == "frames":
        frames(d, a.lang, fmt, only, a.chapter)
    elif a.what == "board":
        board(d, a.lang, fmt, only)
    elif a.what == "lips":
        lips(d, a.lang, fmt, a.shots, a.chapter)
    elif a.what == "voice":
        voice(d, a.lang, sorted(only or []))
    else:
        video(d, a.lang, fmt, [float(x) for x in a.at.split(",") if x], a.chapter)


if __name__ == "__main__":
    main()
