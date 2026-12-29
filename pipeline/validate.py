"""Validate a story.json: python pipeline/validate.py stories/<slug>"""
import argparse
import re

from common import (FORMATS, LANGS, STYLES, TIERS, load_story, own_pictures, scene_animated, scene_shots, shot_animated, story_chapters, story_dir,
                    story_langs, story_tier)

CAMERAS = {"zoom-in", "zoom-out", "pan-left", "pan-right", "pan-up", "pan-down",
           "push-in-left", "push-in-right", "static"}
EFFECTS = {"none", "fireflies", "petals", "dust", "rain", "mist", "diya", "divine", "embers", "water", "smoke", "light"}
TRANSITIONS = {"fade", "slide", "wipe", "flip", "none"}
CAPTION_POS = {"bottom", "middle", "top"}
SCRIPT_RANGES = {"hi": r"[\u0900-\u097F]", "te": r"[\u0C00-\u0C7F]", "ta": r"[\u0B80-\u0BFF]"}
WORDS_PER_SEC_EN = 2.6


def long_story(d, s: dict, chapters: list[dict]) -> list[str]:
    """What keeps people watching a long video made mostly of pictures (references/long-workflow.md)."""
    from gen_clips import scene_seconds
    out, now, last_clip, first30, used = [], 0.0, 0.0, 0.0, {}
    if not s.get("living"):
        out.append('"living": true is missing - the pictures would only zoom, without depth')
    for i, c in enumerate(chapters):
        start, clips = now, 0
        for sc in c["scenes"]:
            shots = scene_shots(sc)
            sec = scene_seconds(d, s, sc)
            sec = max(sec, max(sc["seconds"].values()) if isinstance(sc.get("seconds"), dict) else sc.get("seconds") or 0)
            each = sec / len(shots)
            if each > 6.5 and not all(shot_animated(s, sc, sh) for sh in shots):
                out.append(f"{sc['id']}: one picture stays {each:.0f} s - add a shot with \"of\" and \"view\" (free), at most about 5 s each")
            for sh in shots:
                used[sh["image"]] = used.get(sh["image"], 0) + 1
                if shot_animated(s, sc, sh):
                    clips += 1
                    if now - last_clip > 90:
                        out.append(f"{sh['id']}: {now - last_clip:.0f} s without a moving clip before it - at most about 90")
                    last_clip = now + each
                    first30 += max(0.0, min(30.0, now + each) - now)
                now += each
        length = now - start
        if not clips:
            out.append(f"chapter {c['id']}: no moving clip - animate its turning point")
        if length > 330:
            out.append(f"chapter {c['id']}: {length / 60:.1f} min is long - split it, 2 to 5 min each")
        print(f"Chapter {c['id']}: {int(start // 60)}:{start % 60:02.0f} to {int(now // 60)}:{now % 60:02.0f}, {len(c['scenes'])} scenes, {clips} clips")
    if now - last_clip > 90:
        out.append(f"the last {now - last_clip:.0f} s have no moving clip - animate the ending")
    if first30 < 12:
        out.append(f"only {first30:.0f} s of the first 30 s are moving clips - at least 12, viewers decide there")
    often = sorted((k for k, n in used.items() if n > 3), key=lambda k: -used[k])
    if often:
        out.append(f"shown more than 3 times: {', '.join(f'{k} ({used[k]}x)' for k in often[:8])}")
    return out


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
    if s.get("tier", "motion-comic") not in TIERS:
        errors.append(f"tier must be one of {sorted(TIERS)}")

    def check_text(label: str, texts: dict) -> None:
        for lang in langs:
            t = (texts or {}).get(lang, "").strip()
            if not t:
                errors.append(f"{label}: missing '{lang}' text")
            elif lang in SCRIPT_RANGES and not re.search(SCRIPT_RANGES[lang], t):
                errors.append(f"{label}: '{lang}' text is not in native script")

    check_text("title", s.get("title"))
    if any((s.get("moral") or {}).values()):  # songs and dramas have no closing line
        check_text("moral", s.get("moral"))

    char_ids = set()
    voiced = set()  # characters with a fixed voice: scenes may name them as "speaker"
    for c in s.get("characters", []):
        if not c.get("id") or not c.get("description", "").strip():
            errors.append(f"character {c.get('id')!r}: id and description are required")
        char_ids.add(c.get("id"))
        if c.get("voice"):
            voiced.add(c.get("id"))

    scenes = s.get("scenes", [])
    if not scenes:
        errors.append("no scenes")
    seen, en_words, n_clips = set(), 0, 0
    drawn, shown = own_pictures(s) if scenes else {}, []
    for sc in scenes:
        sid = sc.get("id", "?")
        if sid in seen:
            errors.append(f"duplicate scene id {sid}")
        seen.add(sid)
        if sc.get("speaker") and sc["speaker"] not in voiced:
            errors.append(f"{sid}: speaker {sc['speaker']!r} must be a character with a \"voice\" "
                          f"(have: {sorted(voiced) or 'none'})")
        shots = scene_shots(sc)
        if len(shots) > 4:
            warnings.append(f"{sid}: {len(shots)} shots - more than 4 cuts in one scene feels frantic")
        for sh in shots:
            if sh["of"]:
                if sh["of"] not in drawn:
                    errors.append(f"{sh['id']}: \"of\" must name a shot with its own picture, not {sh['of']!r}")
                elif not sh["view"] and sh["of"] in shown[-3:]:
                    warnings.append(f"{sh['id']}: same picture as just before - give it a \"view\" (another part of it)")
            elif not sh["visual"].strip():
                errors.append(f"{sh['id']}: visual is empty")
            v = sh["view"] or {}
            if v and not (1 <= float(v.get("zoom", 1.5)) <= 4 and all(0 <= float(v.get(k, 50)) <= 100 for k in "xy")):
                errors.append(f"{sh['id']}: view needs x and y in % (0-100) and zoom 1-4")
            elif v and float(v.get("zoom", 1.5)) > (2.9 if str(drawn.get(sh["image"], {}).get("size")).upper() == "4K" else 2.0):
                warnings.append(f"{sh['id']}: zoom {v.get('zoom')} looks soft - at most 2, or \"size\": \"4K\" on {sh['image']} and at most 2.9")
            if sh["camera"] and sh["camera"] not in CAMERAS:
                errors.append(f"{sh['id']}: camera must be one of {sorted(CAMERAS)}")
            shown.append(sh["image"])
            for cid in sh["characters"]:
                if cid not in char_ids:
                    errors.append(f"{sh['id']}: unknown character {cid!r}")
            if shot_animated(s, sc, sh) and not sh["motion"].strip():
                warnings.append(f"{sh['id']}: animated but no motion prompt (action + camera move)")
        if scene_animated(s, sc):
            n_clips += sum(shot_animated(s, sc, sh) for sh in shots)
        if sc.get("camera", "zoom-in") not in CAMERAS:
            errors.append(f"{sid}: camera must be one of {sorted(CAMERAS)}")
        if sc.get("effect", "none") not in EFFECTS:
            errors.append(f"{sid}: effect must be one of {sorted(EFFECTS)}")
        if sc.get("transition", "fade") not in TRANSITIONS:
            errors.append(f"{sid}: transition must be one of {sorted(TRANSITIONS)}")
        if sc.get("captionPosition", "bottom") not in CAPTION_POS:
            errors.append(f"{sid}: captionPosition must be one of {sorted(CAPTION_POS)}")
        if any((sc.get("narration") or {}).values()):
            check_text(f"{sid}.narration", sc.get("narration"))
        elif not sc.get("seconds"):
            errors.append(f"{sid}: no narration - a scene without words needs \"seconds\"")
        en = (sc.get("narration") or {}).get("en", "")
        words = len(en.split())
        en_words += words
        if words > 30:
            warnings.append(f"{sid}: {words} English words (>30) - consider splitting the scene")

    moving = sum(scene_animated(s, sc) for sc in scenes)
    if story_tier(s) == "mixed" and not moving:
        errors.append('tier mixed: mark the key scenes with "animate": true')
    elif story_tier(s) == "mixed" and moving > len(scenes) / 2:
        warnings.append(f"tier mixed: {moving} of {len(scenes)} scenes are animated - over half loses most of the saving")

    if s.get("chapters") and not errors:
        warnings += long_story(d, s, story_chapters(s))

    est = en_words / WORDS_PER_SEC_EN
    if s.get("series"):
        print(f"Series: {s['series']} | episode {s.get('episode', '?')}")
    print(f"Scenes: {len(scenes)} | English words: {en_words} | est. English narration: {est:.0f}s")
    if n_clips:
        print(f"Tier: {story_tier(s)} | AI clips per format: {n_clips} "
              f"(price: python pipeline/cost.py <story>)")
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
