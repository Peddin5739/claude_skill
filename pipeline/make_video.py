"""One command: story.json -> finished videos (one MP4 per language, its own narration, no on-screen text,
plus <slug>_multi_<format>.mp4 with all languages as switchable audio tracks).

python pipeline/make_video.py stories/<slug> [--format portrait] [--lang en,hi,te,ta] [--allow-stills]

Runs validate -> gen_images -> gen_voice -> gen_clips -> render. Every step skips work that already
exists, so re-running after a failure (e.g. out of credits) resumes where it stopped.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from common import ROOT, story_dir

PIPE = Path(__file__).resolve().parent


def step(name: str, *args: str) -> None:
    print(f"\n=== {name} ===", flush=True)
    r = subprocess.run([sys.executable, "-u", str(PIPE / f"{name}.py"), *args], cwd=ROOT)
    if r.returncode:
        sys.exit(f"\nStopped at {name}. Fix the error above and re-run the same command to resume.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default="portrait", help="portrait, landscape or portrait,landscape")
    ap.add_argument("--lang", default=None, help="default: every story language")
    ap.add_argument("--allow-stills", action="store_true", help="render even if some motion clips failed")
    ap.add_argument("--captions", action="store_true", help="burn in subtitles/title/moral text")
    a = ap.parse_args()

    d = str(story_dir(a.story))
    fmt = ["--format", a.format]
    lang = ["--lang", a.lang] if a.lang else []
    step("validate", d)
    step("gen_images", d, *fmt)
    step("gen_voice", d, *lang)
    step("gen_clips", d, *fmt)
    step("render", d, *fmt, *lang, *(["--allow-stills"] if a.allow_stills else []),
         *(["--captions"] if a.captions else []))
    # one extra file with every language as a switchable audio track (VLC: Audio > Audio Track)
    step("render", d, *fmt, *lang, "--multi-audio", *(["--allow-stills"] if a.allow_stills else []),
         *(["--captions"] if a.captions else []))
    print(f"\nVideos: {Path(d) / 'out'}")


if __name__ == "__main__":
    main()
