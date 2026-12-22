"""Validate a story.json: python pipeline/validate.py stories/<slug>"""
import argparse
import re

from common import FORMATS, LANGS, STYLES, load_story, story_dir, story_langs

CAMERAS = {"zoom-in", "zoom-out", "pan-left", "pan-right", "pan-up", "pan-down",
           "push-in-left", "push-in-right", "static"}
EFFECTS = {"none", "fireflies", "petals", "dust", "rain", "mist", "diya", "divine", "embers", "water"}
TRANSITIONS = {"fade", "slide", "wipe", "flip", "none"}
CAPTION_POS = {"bottom", "middle", "top"}
SCRIPT_RANGES = {"hi": r"[\u0900-\u097F]", "te": r"[\u0C00-\u0C7F]", "ta": r"[\u0B80-\u0BFF]"}
WORDS_PER_SEC_EN = 2.6


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("story")
    a = ap.parse_args()
    d = story_dir(a.story)
    s = load_story(d)
    errors, warnings = [], []

    langs = story_langs(s)
    if not langs:
        errors.append(f"languages must include some of {LANGS}")
    for f in s.get("formats", []):
        if f not in FORMATS:
            errors.append(f"unknown format {f!r}; use {list(FORMATS)}")
    style = s.get("style", "")
    if style not in STYLES and len(style) < 20:
        warnings.append(f"style {style!r} is not a preset; custom styles should be a full sentence")

    def check_text(label: str, texts: dict) -> None:
        for lang in langs:
            t = (texts or {}).get(lang, "").strip()
            if not t:
                errors.append(f"{label}: missing '{lang}' text")
            elif lang in SCRIPT_RANGES and not re.search(SCRIPT_RANGES[lang], t):
                errors.append(f"{label}: '{lang}' text is not in native script")

    check_text("title", s.get("title"))
    check_text("moral", s.get("moral"))

    char_ids = set()
    for c in s.get("characters", []):
        if not c.get("id") or not c.get("description", "").strip():
            errors.append(f"character {c.get('id')!r}: id and description are required")
        char_ids.add(c.get("id"))

    scenes = s.get("scenes", [])
    if not scenes:
        errors.append("no scenes")
    seen, en_words = set(), 0
    for sc in scenes:
        sid = sc.get("id", "?")
        if sid in seen:
            errors.append(f"duplicate scene id {sid}")
        seen.add(sid)
        if not sc.get("visual", "").strip():
            errors.append(f"{sid}: visual is empty")
        for cid in sc.get("characters", []):
            if cid not in char_ids:
                errors.append(f"{sid}: unknown character {cid!r}")
        if sc.get("camera", "zoom-in") not in CAMERAS:
            errors.append(f"{sid}: camera must be one of {sorted(CAMERAS)}")
        if sc.get("effect", "none") not in EFFECTS:
            errors.append(f"{sid}: effect must be one of {sorted(EFFECTS)}")
        if sc.get("transition", "fade") not in TRANSITIONS:
            errors.append(f"{sid}: transition must be one of {sorted(TRANSITIONS)}")
        if sc.get("captionPosition", "bottom") not in CAPTION_POS:
            errors.append(f"{sid}: captionPosition must be one of {sorted(CAPTION_POS)}")
        if sc.get("animate") and not sc.get("motion", "").strip():
            warnings.append(f"{sid}: animate=true but no motion prompt")
        check_text(f"{sid}.narration", sc.get("narration"))
        en = sc.get("narration", {}).get("en", "")
        words = len(en.split())
        en_words += words
        if words > 30:
            warnings.append(f"{sid}: {words} English words (>30) - consider splitting the scene")

    est = en_words / WORDS_PER_SEC_EN
    print(f"Scenes: {len(scenes)} | English words: {en_words} | est. English narration: {est:.0f}s")
    if "portrait" in s.get("formats", []) and est > 45:
        warnings.append("Short likely exceeds 60s once translated - trim narration")

    for w in warnings:
        print(f"WARN  {w}")
    for e in errors:
        print(f"ERROR {e}")
    if errors:
        raise SystemExit(1)
    print("OK")


if __name__ == "__main__":
    main()
