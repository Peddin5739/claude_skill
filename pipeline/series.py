"""A series: the same cast, look and voices in every episode.

  series.py new NAME [--lang te] [--format portrait|landscape|portrait,landscape] [--budget 2.5]
                                                    create series/NAME/series.json (the series bible)
  series.py episode NAME SLUG [--scenes 10]         create stories/SLUG/story.json as the next episode
  series.py status NAME                             cast (sheet, voice) and episodes

series.json holds what never changes: style, tier, languages, formats, narrator voice and voiceStyle, budgetUsd and
the cast (characters with "description", "voice", "voiceStyle"). An episode's story.json has "series": NAME and
only what is new: title, scenes, guest characters. Cast sheets are drawn once into series/NAME/characters/ and
used by every episode and both formats (gen_images.py --force never redraws them: delete the file to do that).
Formats: portrait = 9:16 Shorts/Reels, landscape = 16:9 YouTube. Each format needs its own pictures and clips, so
both together cost about twice one; an episode can set its own "formats" (e.g. a long 16:9 special).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from common import FORMATS, LANGS, SERIES_DIR, STORIES_DIR, die, load_series, parse_list, write_json

SLUG = r"[a-z0-9]+(-[a-z0-9]+)*"
STYLE = ("Stylized cinematic 3D animation, clearly animated and never photorealistic, expressive stylized characters "
         "with lively faces, rich warm colours, zero text, letters or watermarks")
NARRATOR = ("master Telugu village storyteller, deep warm male voice, intimate and gripping like a viral short reel, "
            "brisk lively pace with short pauses, natural native Telugu, not an announcer")


def episodes(name: str) -> list[tuple[int, Path, dict]]:
    out = []
    for f in STORIES_DIR.glob("*/story.json"):
        s = json.loads(f.read_text(encoding="utf-8"))
        if s.get("series") == name:
            out.append((int(s.get("episode") or 0), f.parent, s))
    return sorted(out, key=lambda e: (e[0], e[1].name))


def new(a) -> None:
    if not re.fullmatch(SLUG, a.name):
        die("series name must be kebab-case: lowercase letters, digits and dashes")
    f = SERIES_DIR / a.name / "series.json"
    if f.exists():
        die(f"{f} already exists")
    langs = parse_list(a.lang, LANGS, ["te"])
    fmts = parse_list(a.format, list(FORMATS), ["portrait"])
    budget = a.budget if a.budget is not None else 2.5 * len(fmts)  # a 60 s episode with 4 clips, per format
    write_json(f, {
        "name": a.name,
        "style": STYLE,
        "tier": "mixed",
        "languages": langs,
        "formats": fmts,
        "fps": 30,
        "accent": "#FF9933",
        "budgetUsd": budget,
        "voices": {l: "gemini:Algenib" for l in langs},
        "voiceStyle": NARRATOR,
        "characters": [{"id": "hero", "description": "", "voice": "", "voiceStyle": ""}],
    })
    print(f"Created {f}: {', '.join(fmts)}, budget ${budget:.2f} per episode (\"budgetUsd\")\n"
          f"Fill in the cast, pick the voices by ear (python pipeline/audition.py --help), "
          f"then: python pipeline/series.py episode {a.name} <slug>")


def episode(a) -> None:
    _, series = load_series(a.name)
    if not re.fullmatch(SLUG, a.slug):
        die("slug must be kebab-case: lowercase letters, digits and dashes")
    f = STORIES_DIR / a.slug / "story.json"
    if f.exists():
        die(f"{f} already exists")
    number = max([n for n, *_ in episodes(a.name)], default=0) + 1
    empty = {l: "" for l in series.get("languages", ["te"])}
    write_json(f, {
        "slug": a.slug,
        "series": a.name,
        "episode": number,
        "source": "Original story",
        "music": None,
        "title": dict(empty),
        "moral": dict(empty),
        "characters": [],
        "scenes": [
            {
                "id": f"s{i:02d}",
                "animate": i % 3 == 1,
                "speaker": "",
                "emotion": "",
                "visual": "",
                "characters": [],
                "camera": "zoom-in" if i % 2 else "pan-right",
                "effect": "none",
                "transition": "none",
                "motion": "",
                "narration": dict(empty),
            }
            for i in range(1, a.scenes + 1)
        ],
    })
    print(f"Created {f} (episode {number} of {a.name}, {a.scenes} scenes)")


def status(a) -> None:
    sd, series = load_series(a.name)
    print(f"{a.name}: {series.get('tier', 'motion-comic')}, {series.get('languages')}, {series.get('formats')}, "
          f"narrator {series.get('voices')}, budget {series.get('budgetUsd') or 'none'} per episode")
    for c in series.get("characters", []):
        sheet = "sheet drawn" if (sd / "characters" / f"{c.get('id')}.png").exists() else "no sheet yet"
        print(f"  cast {c.get('id')}: {c.get('voice') or 'NO VOICE'}, {sheet}")
    for n, d, s in episodes(a.name):
        videos = len(list((d / "out").glob("*.mp4"))) if (d / "out").is_dir() else 0
        title = next(iter((s.get("title") or {}).values()), "")
        print(f"  episode {n}: {d.name} \"{title}\" - {f'{videos} video(s)' if videos else 'not rendered'}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("new")
    p.add_argument("name")
    p.add_argument("--lang", default=None, help="comma-separated (default te)")
    p.add_argument("--format", default=None, help="portrait (9:16, default), landscape (16:9) or portrait,landscape")
    p.add_argument("--budget", type=float, default=None, help="US dollars per episode (default 2.5 per format)")
    p = sub.add_parser("episode")
    p.add_argument("name")
    p.add_argument("slug")
    p.add_argument("--scenes", type=int, default=10, help="10 = a 60 s episode; a long 16:9 episode needs more")
    p = sub.add_parser("status")
    p.add_argument("name")
    a = ap.parse_args()
    {"new": new, "episode": episode, "status": status}[a.cmd](a)


if __name__ == "__main__":
    main()
