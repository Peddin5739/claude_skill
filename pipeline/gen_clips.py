"""Animate shots with Google Veo (image-to-video). PAID - billed per second of video.

tier "cinematic": every shot of every scene is animated (full animation).
tier "motion-comic": only scenes with "animate": true.
Run gen_voice.py first: clip lengths are matched to the narration of each scene.

python pipeline/gen_clips.py stories/<slug> [--format portrait,landscape] [--only s03,s05_2] [--force] [--dry-run]

Env: GEMINI_API_KEY, VEO_MODEL (default veo-3.1-fast-generate-preview; best quality: veo-3.1-generate-preview),
     VEO_RESOLUTION (default 720p; 1080p needs 8s clips)
"""
from __future__ import annotations

import argparse
import json
import os
import time
from pathlib import Path

from common import (FORMATS, NO_TEXT, die, load_story, parse_list, scene_shots, story_dir, story_formats,
                    story_langs, story_tier, style_text)

VEO_MODEL = os.environ.get("VEO_MODEL", "veo-3.1-fast-generate-preview")
VEO_RESOLUTION = os.environ.get("VEO_RESOLUTION", "720p")
VEO_DURATIONS = (4, 6, 8)
NEGATIVE = ("text, subtitles, captions, watermark, logo, distorted faces, extra limbs, extra fingers, "
            "morphing or melting characters, changing character design, flicker, low quality, scene cut")


def scene_seconds(d: Path, s: dict, sc: dict) -> float:
    """Longest narration across languages (+ breathing room); estimate from word count if voice is missing."""
    durs = []
    for lang in story_langs(s):
        p = d / "audio" / lang / f"{sc['id']}.json"
        if p.exists():
            m = json.loads(p.read_text(encoding="utf-8"))
            durs.append(m.get("speechEnd", m["duration"]))
    if durs:
        return max(durs) + 0.8
    return len(sc.get("narration", {}).get("en", "").split()) / 2.6 * 1.25 + 0.8


def veo_seconds(shot_sec: float) -> int:
    return next((v for v in VEO_DURATIONS if v >= shot_sec), VEO_DURATIONS[-1])


def motion_prompt(style: str, shot: dict, cinematic: bool) -> str:
    if cinematic:
        return (f"{style}. Fully animated cinematic shot that starts exactly on this frame. "
                f"Action and camera: {shot['motion'] or shot['visual']}. Fluid, expressive, physically believable "
                f"motion with acting in the faces and bodies; hair, fur, cloth, water and particles react naturally. "
                f"Keep every character's design, colours and proportions identical to the frame. One continuous "
                f"shot, no cuts. {NO_TEXT}")
    return (f"{style}. Animate this exact image with subtle, smooth, continuous motion: "
            f"{shot['motion'] or shot['visual']}. Keep characters, colours and composition identical. "
            f"Slow gentle camera. {NO_TEXT}")


def request(client, types, prompt: str, img: Path, aspect: str, seconds: int, full: bool):
    cfg = {"aspect_ratio": aspect, "negative_prompt": NEGATIVE}
    if full:
        cfg["duration_seconds"] = seconds
        if VEO_RESOLUTION:
            cfg["resolution"] = VEO_RESOLUTION
    op = client.models.generate_videos(
        model=VEO_MODEL,
        prompt=prompt,
        image=types.Image(image_bytes=img.read_bytes(), mime_type="image/png"),
        config=types.GenerateVideosConfig(**cfg),
    )
    while not op.done:
        time.sleep(10)
        op = client.operations.get(op)
    return op


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--format", default=None)
    ap.add_argument("--only", default=None, help="scene or shot ids")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="list clips and total seconds without calling Veo")
    a = ap.parse_args()

    d = story_dir(a.story)
    s = load_story(d)
    fmts = parse_list(a.format, list(FORMATS), story_formats(s))
    only = set(a.only.split(",")) if a.only else None
    cinematic = story_tier(s) == "cinematic"
    style = style_text(s)

    jobs = []  # (fmt, shot, seconds)
    for fmt in fmts:
        for sc in s["scenes"]:
            if not (cinematic or sc.get("animate")):
                continue
            shots = scene_shots(sc)
            sec = veo_seconds(scene_seconds(d, s, sc) / len(shots))
            for shot in shots:
                if only and sc["id"] not in only and shot["id"] not in only:
                    continue
                if (d / "clips" / fmt / f"{shot['id']}.mp4").exists() and not a.force:
                    continue
                jobs.append((fmt, shot, sec))
    if not jobs:
        print("Nothing to animate (all clips exist, or no scenes selected)")
        return
    total = sum(j[2] for j in jobs)
    print(f"{len(jobs)} clips, {total}s of video with {VEO_MODEL} at {VEO_RESOLUTION}")
    if a.dry_run:
        for fmt, shot, sec in jobs:
            print(f"  {shot['id']} {fmt}: {sec}s")
        return

    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        die("GEMINI_API_KEY is required for Veo (put it in .env)")
    from google import genai
    from google.genai import types

    client = genai.Client()
    for fmt, shot, sec in jobs:
        img = d / "images" / fmt / f"{shot['id']}.png"
        out = d / "clips" / fmt / f"{shot['id']}.mp4"
        if not img.exists():
            print(f"  skip {shot['id']} {fmt}: run gen_images.py first")
            continue
        prompt = motion_prompt(style, shot, cinematic)
        print(f"  {shot['id']} {fmt}: {sec}s ...")
        try:
            op = request(client, types, prompt, img, FORMATS[fmt]["aspect"], sec, full=True)
        except Exception as e:
            msg = str(e)
            if "FAILED_PRECONDITION" in msg or "billing" in msg.lower():
                die("Veo needs billing enabled on the Google project for this API key")
            if "INVALID_ARGUMENT" not in msg and "400" not in msg:
                print(f"  {shot['id']} {fmt}: failed ({msg[:200]}) - renderer will use the still image")
                continue
            print(f"  {shot['id']} {fmt}: {msg[:160]} - retrying with default duration/resolution")
            try:
                op = request(client, types, prompt, img, FORMATS[fmt]["aspect"], sec, full=False)
            except Exception as e2:
                print(f"  {shot['id']} {fmt}: failed ({str(e2)[:200]}) - renderer will use the still image")
                continue
        videos = op.response.generated_videos if op.response else None
        if op.error or not videos:
            reasons = getattr(op.response, "rai_media_filtered_reasons", None) if op.response else None
            print(f"  {shot['id']} {fmt}: failed ({op.error or reasons}) - renderer will use the still image")
            continue
        client.files.download(file=videos[0].video)
        out.parent.mkdir(parents=True, exist_ok=True)
        videos[0].video.save(str(out))
        print(f"  saved {out}")
    print("Done")


if __name__ == "__main__":
    main()

