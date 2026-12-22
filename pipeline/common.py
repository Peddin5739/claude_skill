"""Shared helpers for the Indian story video pipeline."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT / "engine"
STORIES_DIR = ROOT / "stories"

LANGS = ["en", "hi", "te", "ta"]
FORMATS = {
    "portrait": {"width": 1080, "height": 1920, "aspect": "9:16", "openai_size": "1024x1536"},
    "landscape": {"width": 1920, "height": 1080, "aspect": "16:9", "openai_size": "1536x1024"},
}

DEFAULT_VOICES = {
    "en": "en-IN-NeerjaNeural",
    "hi": "hi-IN-SwaraNeural",
    "te": "te-IN-ShrutiNeural",
    "ta": "ta-IN-PallaviNeural",
}

MORAL_LABELS = {"en": "Moral", "hi": "सीख", "te": "నీతి", "ta": "நீதி"}

STYLES = {
    "storybook-3d": "Soft stylised 3D animated feature film look, expressive characters with large eyes, "
    "warm cinematic rim light, rich saturated colours, gentle depth of field, Indian setting",
    "indian-comic": "Classic Indian comic-book illustration, bold clean ink outlines, flat vibrant colours, "
    "dramatic poses, painted backgrounds, original artwork",
    "miniature": "Mughal and Rajput miniature painting, fine brushwork, jewel tones, gold leaf details, "
    "flat perspective, ornate patterned border",
    "pattachitra": "Odisha Pattachitra painting, bold red, yellow and black palette, ornate floral borders, "
    "stylised elongated eyes, fine line work",
    "madhubani": "Mithila Madhubani folk painting, double-line outlined figures filled with patterns, "
    "fish, peacock and lotus motifs, no empty space, natural pigments",
    "watercolor": "Gentle watercolor illustration, soft washes, visible paper texture, pastel palette, "
    "children's picture book",
    "cinematic": "Photorealistic epic film still, volumetric light, 35mm anamorphic lens, rich colour grade, "
    "highly detailed costumes and architecture of ancient India",
}

NO_TEXT = "No text, no letters, no captions, no watermark, no logo, no frame borders unless part of the style."


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def story_dir(arg: str) -> Path:
    p = Path(arg)
    if not p.exists():
        p = STORIES_DIR / arg
    if not (p / "story.json").exists():
        die(f"story.json not found in {p}")
    return p.resolve()


def load_story(d: Path) -> dict:
    with open(d / "story.json", encoding="utf-8") as f:
        return json.load(f)


def style_text(story: dict) -> str:
    s = story.get("style") or "storybook-3d"
    return STYLES.get(s, s)


def parse_list(value: str | None, allowed: list[str], default: list[str]) -> list[str]:
    if not value or value == "all":
        return default
    items = [v.strip() for v in value.split(",") if v.strip()]
    bad = [i for i in items if i not in allowed]
    if bad:
        die(f"unknown value(s) {bad}; allowed: {allowed}")
    return items


def story_langs(story: dict) -> list[str]:
    return [l for l in story.get("languages", LANGS) if l in LANGS]


def story_formats(story: dict) -> list[str]:
    return [f for f in story.get("formats", list(FORMATS)) if f in FORMATS]


def write_json(path: Path, data) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
