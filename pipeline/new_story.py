"""Scaffold a new story folder: python pipeline/new_story.py <slug> [--long]"""
import argparse
import re

from common import STORIES_DIR, die, write_json


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("slug", help="kebab-case name, e.g. the-thirsty-crow")
    ap.add_argument("--source", default="", help='e.g. "Panchatantra, Book 1"')
    ap.add_argument("--style", default="storybook-3d")
    ap.add_argument("--tier", default="mixed", choices=["motion-comic", "mixed", "cinematic"])
    ap.add_argument("--long", action="store_true", help="10-25 min landscape story in chapters (references/long-workflow.md)")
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
        "living": True,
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
    if a.long:
        langs = {"te": ""}
        story |= {"languages": ["te"], "formats": ["landscape"], "fps": 24, "voices": {"te": "gemini:Algenib"}, "voiceStyle": "",
                  "batchImages": True, "voiceTake": 300, "budgetUsd": 20, "title": dict(langs), "moral": dict(langs),
                  "chapters": [{"id": "c1", "from": "a01"}, {"id": "c2", "from": "b01"}]}
        for k in ("voiceRate", "voicePitch"):
            story.pop(k)
        story["scenes"] = [{"id": sid, "characters": [], "camera": cam, "effect": "none", "transition": "fade", "animate": moving,
                            "emotion": "", "narration": dict(langs),
                            "shots": [{"visual": "", "motion": ""}, {"of": f"{sid}_1", "view": {"x": 50, "y": 40, "zoom": 1.7}}]}
                           for sid, cam, moving in (("a01", "zoom-in", True), ("a02", "pan-right", False), ("b01", "zoom-out", False))]
    write_json(d / "story.json", story)
    print(f"Created {d / 'story.json'}")


if __name__ == "__main__":
    main()
