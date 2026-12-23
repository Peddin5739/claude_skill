"""Animate shots with AI video (image-to-video). PAID - billed per generated video.

tier "cinematic": every shot of every scene is animated (full animation).
tier "motion-comic": only scenes with "animate": true.
Run gen_voice.py first: clip lengths are matched to the narration of each scene.

python pipeline/gen_clips.py stories/<slug> [--format portrait,landscape] [--only s03,s05_2] [--force] [--dry-run]

Env: GEMINI_API_KEY
     CLIP_MODEL      default gemini-omni-1.2-flash (Gemini API, 3-15 s clips).
                     Any id starting with "veo" (e.g. veo-3.1-generate-preview) uses Veo instead,
                     which needs a key/project with Veo access (4/6/8 s clips).
     CLIP_RESOLUTION default 720p (360p draft, 720p, 1080p, 4k)
"""
from __future__ import annotations

import argparse
import base64
import json
import math
import os
import time
from pathlib import Path

from common import (FORMATS, NO_TEXT, die, load_story, parse_list, scene_shots, story_dir, story_formats,
                    story_langs, story_tier, style_text)

CLIP_MODEL = os.environ.get("CLIP_MODEL") or os.environ.get("VEO_MODEL") or "gemini-omni-1.2-flash"
CLIP_RESOLUTION = os.environ.get("CLIP_RESOLUTION") or os.environ.get("VEO_RESOLUTION") or "720p"
USE_VEO = CLIP_MODEL.startswith("veo")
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


def clip_seconds(shot_sec: float) -> int:
    if USE_VEO:
        return next((v for v in VEO_DURATIONS if v >= shot_sec), VEO_DURATIONS[-1])
    return max(3, min(15, math.ceil(shot_sec)))


def motion_prompt(style: str, shot: dict, cinematic: bool) -> str:
    if cinematic:
        p = (f"{style}. Fully animated cinematic shot that starts exactly on this frame. "
             f"Action and camera: {shot['motion'] or shot['visual']}. Fluid, expressive, physically believable "
             f"motion with acting in the faces and bodies; hair, fur, cloth, water and particles react naturally. "
             f"Keep every character's design, colours and proportions identical to the frame. One continuous "
             f"shot, no cuts. {NO_TEXT}")
    else:
        p = (f"{style}. Animate this exact image with subtle, smooth, continuous motion: "
             f"{shot['motion'] or shot['visual']}. Keep characters, colours and composition identical. "
             f"Slow gentle camera. {NO_TEXT}")
    if not USE_VEO:  # Omni has no negative_prompt field and adds cuts/dialogue unless told not to
        p = ("Use the provided image as the exact first frame. In a single unbroken continuous shot with no "
             "scene cuts: " + p + " No dialogue, no speaking mouths, no voiceover, no on-screen text.")
    return p


def omni_request(client, prompt: str, img: Path, aspect: str, seconds: int) -> bytes:
    it = client.interactions.create(
        model=CLIP_MODEL,
        input=[
            {"type": "image", "data": base64.b64encode(img.read_bytes()).decode(), "mime_type": "image/png"},
            {"type": "text", "text": prompt},
        ],
        response_format={"type": "video", "aspect_ratio": aspect, "duration": f"{seconds}s",
                         "resolution": CLIP_RESOLUTION, "delivery": "uri"},
        generation_config={"video_config": {"task": "image_to_video"}},
        timeout=900,
    )
    v = it.output_video
    if v is None:
        raise RuntimeError(f"no video returned (status={getattr(it, 'status', '?')})")
    if getattr(v, "uri", None):
        return client.files.download(file=v.uri)
    return base64.b64decode(v.data) if isinstance(v.data, str) else v.data


def request(client, types, prompt: str, img: Path, aspect: str, seconds: int, full: bool):
    cfg = {"aspect_ratio": aspect, "negative_prompt": NEGATIVE}
    if full:
        cfg["duration_seconds"] = seconds
        if CLIP_RESOLUTION:
            cfg["resolution"] = CLIP_RESOLUTION
    op = client.models.generate_videos(
        model=CLIP_MODEL,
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
            sec = clip_seconds(scene_seconds(d, s, sc) / len(shots))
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
    print(f"{len(jobs)} clips, {total}s of video with {CLIP_MODEL} at {CLIP_RESOLUTION}")
    if a.dry_run:
        for fmt, shot, sec in jobs:
            print(f"  {shot['id']} {fmt}: {sec}s")
        return

    if not (os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")):
        die("GEMINI_API_KEY is required for video clips (put it in .env)")
    from google import genai
    from google.genai import types

    client = genai.Client() if USE_VEO else genai.Client(http_options={"api_version": "v1beta"})
    for fmt, shot, sec in jobs:
        img = d / "images" / fmt / f"{shot['id']}.png"
        out = d / "clips" / fmt / f"{shot['id']}.mp4"
        if not img.exists():
            print(f"  skip {shot['id']} {fmt}: run gen_images.py first")
            continue
        prompt = motion_prompt(style, shot, cinematic)
        print(f"  {shot['id']} {fmt}: {sec}s ...", flush=True)
        if not USE_VEO:
            data = None
            for wait in (60, 120, 240, 0):
                try:
                    data = omni_request(client, prompt, img, FORMATS[fmt]["aspect"], sec)
                    break
                except Exception as e:
                    msg = str(e)
                    if "NOT_FOUND" in msg or "404" in msg:
                        die(f"{CLIP_MODEL} is not available for this API key ({msg[:300]})")
                    if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                        if wait:
                            print(f"  rate limited, retrying in {wait}s ({msg[:200]})", flush=True)
                            time.sleep(wait)
                            continue
                        die(f"Quota exhausted - re-run later; finished clips are kept ({msg[:400]})")
                    if "402" in msg or "credits are depleted" in msg:
                        die("Gemini prepaid credits are used up - add funds at https://aistudio.google.com/projects, "
                            "then re-run (finished clips are kept)")
                    if "FAILED_PRECONDITION" in msg:
                        die(f"Video generation needs billing enabled on this API key's project ({msg[:300]})")
                    print(f"  {shot['id']} {fmt}: failed ({msg[:300]}) - renderer will use the still image")
                    break
            if data is None:
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
            print(f"  saved {out}", flush=True)
            continue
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

