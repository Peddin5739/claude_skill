"""Shared helpers for the Indian story video pipeline."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT / "engine"
STORIES_DIR = ROOT / "stories"


def _load_env_file(path: Path) -> None:
    """Load KEY=VALUE lines from a gitignored .env without overriding the real environment."""
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.removeprefix("export ").strip()
        os.environ.setdefault(key, value.strip().strip("'\""))


_load_env_file(ROOT / ".env")

LANGS = ["en", "hi", "te", "ta"]
FORMATS = {
    "portrait": {"width": 1080, "height": 1920, "aspect": "9:16", "openai_size": "1024x1536"},
    "landscape": {"width": 1920, "height": 1080, "aspect": "16:9", "openai_size": "1536x1024"},
}

# Ava Multilingual is the most natural free Edge voice and speaks all four languages
# (one consistent narrator). Native alternatives: en-IN-NeerjaExpressiveNeural, hi-IN-SwaraNeural,
# te-IN-ShrutiNeural, ta-IN-PallaviNeural.
DEFAULT_VOICES = {
    "en": "en-US-AvaMultilingualNeural",
    "hi": "en-US-AvaMultilingualNeural",
    "te": "en-US-AvaMultilingualNeural",
    "ta": "en-US-AvaMultilingualNeural",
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
    "blockbuster-realistic": "Photorealistic live-action superhero blockbuster film frame, hyper-detailed skin, "
    "hair, fur, armour and fabric textures, dramatic volumetric god rays and rim light, high-contrast "
    "teal-and-orange colour grade, anamorphic lens flares, shallow depth of field, premium VFX quality, "
    "epic scale, ancient India",
    "anime-action": "High-budget theatrical Japanese anime film frame (top-tier studio TV/film production "
    "quality): clean precise line art, cel shading with soft gradient shadows, expressive eyes and faces, "
    "lush hand-painted backgrounds composited with real 3D depth, cinematic lighting, atmosphere and colour "
    "grade, dynamic camera angles, ancient India. Grounded and natural: no magic, no stylised elemental "
    "swirls or fire/water/wind/lightning effects unless the story literally has them",
}

# every keyframe and clip must fill the whole frame (Gemini sometimes returns stacked comic panels)
FULL_FRAME = {
    "portrait": "ONE single continuous full-bleed vertical 9:16 image filling the entire frame edge to edge: "
    "no panels, no split screen, no stacked images, no borders, no letterboxing.",
    "landscape": "ONE single continuous full-bleed wide 16:9 image filling the entire frame edge to edge: "
    "no panels, no split screen, no borders, no letterboxing.",
}

# motion-comic: still images + camera moves (cheap). cinematic: every shot is an AI clip (expensive).
# mixed: the scenes marked "animate": true are full cinematic clips, the rest are stills with camera moves.
TIERS = {"motion-comic", "mixed", "cinematic"}
CLIP_USD = {"360p": 0.023, "720p": 0.07, "1080p": 0.104, "4k": 0.209}  # gemini-omni-1.2-flash per second, Dec 2026

NO_TEXT = "No text, no letters, no captions, no watermark, no logo, no frame borders unless part of the style."


def die(msg: str) -> None:
    print(f"ERROR: {msg}", file=sys.stderr)
    sys.exit(1)


def stop_on_daily_limit() -> None:
    """Gemini's daily limits answer HTTP 429 with an hours-long retry-after, which the SDK silently waits out
    (it looks like a hang). Stop with the real message instead."""
    import httpx
    send = httpx.Client.send

    def checked(self, request, **kw):
        r = send(self, request, **kw)
        if r.status_code == 429 and float(r.headers.get("retry-after") or 0) > 300:
            r.read()
            print(f"ERROR daily limit reached (nothing charged): {r.text[:500]}", file=sys.stderr, flush=True)
            os._exit(4)
        return r

    httpx.Client.send = checked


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


def story_tier(story: dict) -> str:
    return story.get("tier") if story.get("tier") in TIERS else "motion-comic"


def scene_animated(story: dict, scene: dict) -> bool:
    """True when this scene's shots are AI video clips."""
    return story_tier(story) == "cinematic" or bool(scene.get("animate"))


def scene_shots(scene: dict) -> list[dict]:
    """Expand a scene into shots. A scene without "shots" is one shot whose id is the scene id;
    otherwise shot ids are <scene>_1, <scene>_2, ... Shots inherit characters from the scene."""
    shots = scene.get("shots") or []
    if not shots:
        return [{"id": scene["id"], "visual": scene.get("visual", ""), "motion": scene.get("motion", ""),
                 "characters": scene.get("characters", [])}]
    return [{"id": f"{scene['id']}_{i}", "visual": sh.get("visual", ""), "motion": sh.get("motion", ""),
             "characters": sh.get("characters", scene.get("characters", []))}
            for i, sh in enumerate(shots, 1)]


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
