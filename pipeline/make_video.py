"""One command: story.json -> finished videos (one MP4 per language and format, its own narration, no on-screen
text; with more than one language also <slug>_multi_<format>.mp4 with the languages as switchable audio tracks).

python pipeline/make_video.py stories/<slug> [--format portrait,landscape] [--lang en,hi,te,ta] [--chapter c1] [--allow-stills]

Formats come from story.json / series.json ("formats": ["landscape"] = 16:9 only); --format picks some of them.
Every format needs its own pictures and clips, so two formats cost about twice one (cost.py shows it).

--chapter c1 makes that chapter only (a long story's sample): out/<slug>_<lang>_<format>_c1.mp4. The full run uses it again.

Runs validate -> gen_voice -> cost -> gen_images -> depth ("living": true) -> gen_clips -> render. Voices come first (well under a cent
a line) so the price of pictures and clips is exact; with a "budgetUsd" the run stops there, before the
expensive steps, when the episode would cost more. Every step skips work that already
exists, so re-running after a failure (e.g. out of credits) resumes where it stopped.
"""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import voice_lock
from common import ROOT, load_story, parse_list, story_dir, story_langs, LANGS

PIPE = Path(__file__).resolve().parent


def step(name: str, *args: str) -> None:
    print(f"\n=== {name} ===", flush=True)
    r = subprocess.run([sys.executable, "-u", str(PIPE / f"{name}.py"), *args], cwd=ROOT)
    if r.returncode:
        sys.exit(f"\nStopped at {name}. Fix the error above and re-run the same command to resume.")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default=None, help="portrait, landscape or portrait,landscape (default: story formats)")
    ap.add_argument("--lang", default=None, help="default: every story language")
    ap.add_argument("--allow-stills", action="store_true", help="render even if some motion clips failed")
    ap.add_argument("--captions", action="store_true", help="burn in subtitles/title/moral text")
    ap.add_argument("--chapter", default=None, help="only these chapters, e.g. c1")
    a = ap.parse_args()

    d = str(story_dir(a.story))
    fmt = ["--format", a.format] if a.format else []
    lang = ["--lang", a.lang] if a.lang else []
    part = ["--chapter", a.chapter] if a.chapter else []
    story = load_story(Path(d))
    step("validate", d)
    step("gen_voice", d, *lang, *part)
    step("cost", d, *fmt)  # the whole story: a sample of something too expensive helps nobody
    step("gen_images", d, *fmt, *part)
    if story.get("living"):
        step("depth", d, *fmt, *part)
    step("gen_clips", d, *fmt, *part)
    step("render", d, *fmt, *lang, *part, *(["--allow-stills"] if a.allow_stills else []),
         *(["--captions"] if a.captions else []))
    # one extra file with every language as a switchable audio track (VLC: Audio > Audio Track)
    if not story.get("chapters") and len(parse_list(a.lang, LANGS, story_langs(story))) > 1:
        step("render", d, *fmt, *lang, "--multi-audio", *(["--allow-stills"] if a.allow_stills else []),
             *(["--captions"] if a.captions else []))
    if voice_lock.locked(story) and not a.chapter:  # series with fixed rules: the last gate
        step("qa", d, *fmt, *lang)
    print(f"\nVideos: {Path(d) / 'out'}")


if __name__ == "__main__":
    main()
