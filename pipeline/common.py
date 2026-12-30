"""Shared helpers for the Indian story video pipeline."""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE_DIR = ROOT / "engine"
STORIES_DIR = ROOT / "stories"
SERIES_DIR = ROOT / "series"
# an episode ("series": "<name>" in story.json) takes these from series/<name>/series.json unless it sets its own
SERIES_KEYS = ("style", "tier", "languages", "formats", "fps", "accent", "voiceRate", "voicePitch", "voiceStyle",
               "moralStyle", "musicVolume", "look", "endCard", "budgetUsd", "living", "batchImages", "voiceTake", "titleStyle", "titleFont", "endPad", "endFade")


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
# letters spoken per second, measured on the narration recorded in this repo (Gemini voices): estimates before recording
CHARS_PER_SEC = {"en": 12.0, "hi": 8.5, "te": 10.0, "ta": 12.5}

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


def load_series(name: str) -> tuple[Path, dict]:
    sd = SERIES_DIR / name
    if not (sd / "series.json").exists():
        die(f"series.json not found in {sd} - create it with: python pipeline/series.py new {name}")
    with open(sd / "series.json", encoding="utf-8") as f:
        return sd, json.load(f)


def with_emotion(base, emotion: str):
    """Voice direction = who speaks (never changes) + the emotion of this line. base may be one text per language."""
    if isinstance(base, dict):
        return {lang: with_emotion(t, emotion) for lang, t in base.items()}
    return f"{base}; {emotion}" if base and emotion else base or emotion


def load_story(d: Path) -> dict:
    """story.json as the scripts use it: series defaults and cast filled in, every character with its "sheet"
    file, and "speaker"/"emotion" turned into the scene's voice and voiceStyle. Never written back."""
    with open(d / "story.json", encoding="utf-8") as f:
        s = json.load(f)
    own = s.get("characters") or []
    for c in own:
        c["sheet"] = str(d / "characters" / f"{c.get('id')}.png")
    if s.get("series"):
        sd, series = load_series(s["series"])
        for k in SERIES_KEYS:
            if k in series:
                s.setdefault(k, series[k])
        s["voices"] = {**(series.get("voices") or {}), **(s.get("voices") or {})}
        cast = series.get("characters") or []
        clash = {c.get("id") for c in cast} & {c.get("id") for c in own}
        if clash:
            die(f"{sorted(clash)} belong to the series cast - remove them from this episode's characters "
                f"(change them in {sd / 'series.json'})")
        # one sheet per cast member for the whole series: the same face in every episode, drawn and paid once
        s["characters"] = [{**c, "sheet": str(sd / "characters" / f"{c.get('id')}.png"), "shared": True}
                           for c in cast] + own
    cast = {c.get("id"): c for c in s.get("characters") or []}
    for sc in s.get("scenes") or []:
        who = cast.get(sc.get("speaker")) or {}
        if who.get("voice"):
            sc.setdefault("voice", who["voice"])
        if "voiceStyle" not in sc and (sc.get("speaker") or sc.get("emotion")):
            base = who.get("voiceStyle", "") if sc.get("speaker") else s.get("voiceStyle", "")
            sc["voiceStyle"] = with_emotion(base, sc.get("emotion", ""))
    return s


def fixed_seconds(scene: dict, lang: str | None = None) -> float:
    """A scene's "seconds": one number, or one per language ({"te": 4.2, "hi": 4.6}; without lang: the longest)."""
    v = scene.get("seconds") or 0
    return float(v if not isinstance(v, dict) else v.get(lang, 0) if lang else max(v.values(), default=0))


def speak_seconds(texts: dict, langs: list[str]) -> float:
    """Estimated length of a line before it is recorded: the slowest of the story's languages."""
    return max((len(re.sub(r"\[[\d.]+s\]|\s", "", texts.get(l, ""))) / CHARS_PER_SEC[l]
                + sum(float(x) for x in re.findall(r"\[([\d.]+)s\]", texts.get(l, ""))) for l in langs), default=0.0)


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
    otherwise shot ids are <scene>_1, <scene>_2, ... Shots inherit characters from the scene.
    "image" is the picture a shot shows: its own, or with "of" another shot's picture (nothing to pay), cut by "view"."""
    shots = scene.get("shots") or []
    if not shots:
        return [{"id": scene["id"], "visual": scene.get("visual", ""), "motion": scene.get("motion", ""),
                 "characters": scene.get("characters", []), "like": scene.get("like", []),
                 "of": scene.get("of"), "image": scene.get("of") or scene["id"], "view": scene.get("view"),
                 "camera": None, "size": scene.get("size")}]  # the scene's own camera move
    out = []
    for i, sh in enumerate(shots, 1):
        sid = f"{scene['id']}_{i}"
        out.append({"id": sid, "visual": sh.get("visual", ""), "motion": sh.get("motion", ""),
                    "characters": sh.get("characters", scene.get("characters", [])),
                    "like": sh.get("like", scene.get("like", [])), "clipFrom": sh.get("clipFrom"),
                    "clipSeconds": sh.get("clipSeconds"), "of": sh.get("of"), "image": sh.get("of") or sid,
                    "view": sh.get("view"), "camera": sh.get("camera"), "size": sh.get("size", scene.get("size")),
                    "animate": sh.get("animate")})
    return out


def shot_animated(story: dict, scene: dict, shot: dict) -> bool:
    """Inside an animated scene a view of another picture, or a shot with "animate": false, stays a still."""
    return scene_animated(story, scene) and not shot["of"] and shot.get("animate") is not False


def own_pictures(story: dict) -> dict[str, dict]:
    """Every picture that has to be drawn: shot id -> shot (views of other pictures are left out)."""
    return {sh["id"]: sh for sc in story["scenes"] for sh in scene_shots(sc) if not sh["of"]}


def story_chapters(story: dict) -> list[dict]:
    """"chapters": [{"id": "c1", "from": "s01", ...}] with their scenes filled in; [] for a story without chapters."""
    chapters = story.get("chapters") or []
    ids = [sc["id"] for sc in story["scenes"]]
    for c in chapters:
        if c.get("from") not in ids:
            die(f"chapter {c.get('id')!r}: \"from\" must be the id of its first scene, not {c.get('from')!r}")
    starts = [ids.index(c["from"]) for c in chapters]
    if chapters and (starts[0] != 0 or starts != sorted(set(starts))):
        die("chapters must start at the first scene and follow the order of the scenes")
    return [{**c, "scenes": story["scenes"][a:b]} for c, a, b in zip(chapters, starts, [*starts[1:], len(ids)])]


def pick_ids(story: dict, only: str | None, chapter: str | None) -> set[str] | None:
    """--only and --chapter as one set of scene/shot ids; None = everything."""
    ids = set(only.split(",")) if only else set()
    if chapter:
        have = {c["id"]: c for c in story_chapters(story)}
        for name in chapter.split(","):
            if name not in have:
                die(f"no chapter {name!r}; this story has {list(have) or 'none'}")
            ids |= {sc["id"] for sc in have[name]["scenes"]}
    return ids or None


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
