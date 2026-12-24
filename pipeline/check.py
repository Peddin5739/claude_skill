#!/usr/bin/env python3
"""Check voices and finished videos by ear (Gemini transcription, well under a cent) and by eye (frame sheet).

  check.py voice STORY [--lang te] [--only s03,s05]   transcribe every recorded line and compare with story.json
  check.py video STORY [--lang te] [--at 2,6,10,...]  frame sheet + transcript + "is any line hard to hear?"
"""
import argparse
import difflib
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import tempfile

from common import LANGS, die, load_story, story_dir
from sync import ff, grab, strip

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
    ids = [s["id"] for s in load_story(d)["scenes"] if not only or s["id"] in only]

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


def video(d: Path, lang: str, fmt: str, at: list[float]) -> None:
    f = d / "out" / f"{d.name}_{lang}_{fmt}.mp4"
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


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=["voice", "video"])
    ap.add_argument("story")
    ap.add_argument("--lang", default="te", choices=LANGS)
    ap.add_argument("--format", default="portrait")
    ap.add_argument("--only", default="")
    ap.add_argument("--at", default="", help="comma-separated seconds")
    a = ap.parse_args()
    d = story_dir(a.story)
    if a.what == "voice":
        voice(d, a.lang, [x for x in a.only.split(",") if x])
    else:
        video(d, a.lang, a.format, [float(x) for x in a.at.split(",") if x])


if __name__ == "__main__":
    main()
