"""Scaffold a new story folder: python pipeline/new_story.py <slug>"""
import argparse
import re

from common import STORIES_DIR, die, write_json


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("slug", help="kebab-case name, e.g. the-thirsty-crow")
    ap.add_argument("--source", default="", help='e.g. "Panchatantra, Book 1"')
    ap.add_argument("--style", default="storybook-3d")
    ap.add_argument("--tier", default="mixed", choices=["motion-comic", "mixed", "cinematic"])
    a = ap.parse_args()

    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", a.slug):
        die("slug must be kebab-case: lowercase letters, digits and dashes")
    d = STORIES_DIR / a.slug
    if (d / "story.json").exists():
        die(f"{d / 'story.json'} already exists")

    empty = {"en": "", "hi": "", "te": "", "ta": ""}
    story = {
        "slug": a.slug,
        "source": a.source,
        "style": a.style,
        "tier": a.tier,
        "languages": ["en", "hi", "te", "ta"],
        "formats": ["portrait", "landscape"],
        "fps": 30,
        "accent": "#FF9933",
        "voices": {},
        "voiceRate": "+8%",
        "voicePitch": "+0Hz",
        "music": None,
        "musicVolume": 0.12,
        "title": dict(empty),
        "moral": dict(empty),
        "characters": [{"id": "hero", "description": ""}],
        "scenes": [
            {
                "id": f"s{i:02d}",
                "visual": "",
                "characters": [],
                "camera": "zoom-in" if i % 2 else "pan-right",
                "effect": "none",
                "transition": "fade",
                "captionPosition": "bottom",
                "animate": a.tier == "mixed" and i in (1, 4, 7),
                "motion": "",
                "narration": dict(empty),
            }
            for i in range(1, 8)
        ],
    }
    write_json(d / "story.json", story)
    print(f"Created {d / 'story.json'}")


if __name__ == "__main__":
    main()
